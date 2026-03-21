"""Base agent abstract class for the multi-agent system (DeepSeek / OpenAI compatible)."""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any

from openai import AsyncOpenAI

from app.agents.protocol import AgentResult, AgentRole, AgentThought
from app.config import get_settings

logger = logging.getLogger(__name__)

# Defaults – 从配置中读取
_settings = get_settings()
DEFAULT_MODEL = _settings.deepseek_model
DEFAULT_MAX_TOKENS = _settings.deepseek_max_tokens
DEFAULT_TIMEOUT = 120  # seconds
DEFAULT_MAX_RETRIES = 2


def create_llm_client() -> AsyncOpenAI:
    """创建 DeepSeek OpenAI 兼容客户端的工厂函数。"""
    settings = get_settings()
    return AsyncOpenAI(
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
    )


class BaseAgent(ABC):
    """Abstract base class for all analysis agents.

    Subclasses must implement ``analyze`` and should set
    ``system_prompt`` and ``tools`` in their ``__init__``.

    使用 DeepSeek 模型，通过 OpenAI 兼容模式调用。
    """

    def __init__(
        self,
        role: AgentRole,
        name: str,
        llm_client: AsyncOpenAI,
        tools: list[dict[str, Any]] | None = None,
        event_bus: Any | None = None,
        model: str = DEFAULT_MODEL,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> None:
        self.role = role
        self.name = name
        self.client = llm_client
        self.tools = tools or []
        self.event_bus = event_bus
        self.model = model
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.max_retries = max_retries
        self.system_prompt: str = ""

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        """Run the agent's analysis and return structured findings."""
        ...

    # ------------------------------------------------------------------
    # DeepSeek / OpenAI API helpers
    # ------------------------------------------------------------------

    def _convert_tools_to_openai_format(
        self, tools: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """将 Claude tool 格式转换为 OpenAI function calling 格式。

        Claude 格式: {"name": ..., "description": ..., "input_schema": {...}}
        OpenAI 格式: {"type": "function", "function": {"name": ..., "description": ..., "parameters": {...}}}
        """
        openai_tools = []
        for tool in tools:
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool.get("input_schema", {}),
                },
            })
        return openai_tools

    async def _call_llm(
        self,
        system_prompt: str | None = None,
        messages: list[dict[str, Any]] | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> Any:
        """Call the DeepSeek API (OpenAI compatible) with retry and timeout.

        Returns the full OpenAI ChatCompletion object.
        """
        system = system_prompt or self.system_prompt
        tool_defs = tools if tools is not None else self.tools

        # 构建消息列表，系统提示作为 system role
        full_messages: list[dict[str, Any]] = []
        if system:
            full_messages.append({"role": "system", "content": system})
        if messages:
            full_messages.extend(messages)

        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": full_messages,
        }

        # 转换 tools 为 OpenAI 格式
        if tool_defs:
            kwargs["tools"] = self._convert_tools_to_openai_format(tool_defs)
            kwargs["tool_choice"] = "auto"

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 2):
            try:
                response = await asyncio.wait_for(
                    self.client.chat.completions.create(**kwargs),
                    timeout=self.timeout,
                )
                return response
            except asyncio.TimeoutError:
                last_error = TimeoutError(
                    f"{self.name}: LLM call timed out after {self.timeout}s (attempt {attempt})"
                )
                logger.warning(str(last_error))
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "%s: LLM call failed (attempt %d): %s", self.name, attempt, exc
                )
                if attempt <= self.max_retries:
                    await asyncio.sleep(min(2**attempt, 8))

        raise RuntimeError(
            f"{self.name}: all {self.max_retries + 1} attempts failed"
        ) from last_error

    # 兼容旧代码的别名
    async def _call_claude(
        self,
        system_prompt: str | None = None,
        messages: list[dict[str, Any]] | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> Any:
        """兼容旧代码的别名，内部调用 _call_llm。"""
        return await self._call_llm(
            system_prompt=system_prompt,
            messages=messages,
            tools=tools,
        )

    # ------------------------------------------------------------------
    # Streaming thoughts
    # ------------------------------------------------------------------

    async def _emit_thought(
        self,
        content: str,
        tool_call: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Push an ``AgentThought`` to the SSE event bus."""
        thought = AgentThought(
            agent_role=self.role,
            content=content,
            tool_calls=[tool_call] if tool_call else None,
            metadata=metadata,
        )
        if self.event_bus is not None:
            try:
                await self.event_bus.publish("agent_thought", thought.to_dict())
            except Exception:
                logger.debug("%s: failed to emit thought",
                             self.name, exc_info=True)

    # ------------------------------------------------------------------
    # Utility helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_text(response: Any) -> str:
        """从 OpenAI ChatCompletion 响应中提取文本内容。"""
        if hasattr(response, "choices") and response.choices:
            message = response.choices[0].message
            return message.content or ""
        return ""

    @staticmethod
    def _extract_tool_use(response: Any) -> list[dict[str, Any]]:
        """从 OpenAI ChatCompletion 响应中提取 tool calls。"""
        tool_uses: list[dict[str, Any]] = []
        if not hasattr(response, "choices") or not response.choices:
            return tool_uses

        message = response.choices[0].message
        if message.tool_calls:
            import json
            for tc in message.tool_calls:
                try:
                    arguments = json.loads(tc.function.arguments)
                except (json.JSONDecodeError, TypeError):
                    arguments = {}
                tool_uses.append({
                    "id": tc.id,
                    "name": tc.function.name,
                    "input": arguments,
                })
        return tool_uses

    @staticmethod
    def _build_tool_result_messages(
        response: Any,
        tool_results: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """构建 OpenAI 格式的 tool 结果消息。

        返回 [assistant_message, tool_message_1, tool_message_2, ...]
        """
        messages: list[dict[str, Any]] = []
        # 首先添加 assistant 的 tool_calls 消息
        if hasattr(response, "choices") and response.choices:
            msg = response.choices[0].message
            assistant_msg: dict[str, Any] = {
                "role": "assistant", "content": msg.content or ""}
            if msg.tool_calls:
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]
            messages.append(assistant_msg)

        # 然后添加每个 tool result
        for tr in tool_results:
            messages.append({
                "role": "tool",
                "tool_call_id": tr["tool_use_id"],
                "content": tr["content"],
            })

        return messages
