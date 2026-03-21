"""WebSocket endpoint for real-time price updates and analysis subscriptions."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()
logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manage active WebSocket connections and their subscriptions."""

    def __init__(self) -> None:
        # ws → set of subscribed symbols
        self._connections: dict[WebSocket, set[str]] = {}
        # ws → set of analysis IDs subscribed to
        self._analysis_subs: dict[WebSocket, set[str]] = {}

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[websocket] = set()
        self._analysis_subs[websocket] = set()
        logger.info("WebSocket client connected (%d total)", len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.pop(websocket, None)
        self._analysis_subs.pop(websocket, None)
        logger.info("WebSocket client disconnected (%d remaining)", len(self._connections))

    def subscribe_symbol(self, websocket: WebSocket, symbol: str) -> None:
        if websocket in self._connections:
            self._connections[websocket].add(symbol.upper())

    def unsubscribe_symbol(self, websocket: WebSocket, symbol: str) -> None:
        if websocket in self._connections:
            self._connections[websocket].discard(symbol.upper())

    def subscribe_analysis(self, websocket: WebSocket, analysis_id: str) -> None:
        if websocket in self._analysis_subs:
            self._analysis_subs[websocket].add(analysis_id)

    def unsubscribe_analysis(self, websocket: WebSocket, analysis_id: str) -> None:
        if websocket in self._analysis_subs:
            self._analysis_subs[websocket].discard(analysis_id)

    async def broadcast_price_update(self, symbol: str, data: dict[str, Any]) -> None:
        """Send price update to all clients subscribed to this symbol."""
        symbol = symbol.upper()
        dead: list[WebSocket] = []
        for ws, symbols in self._connections.items():
            if symbol in symbols:
                try:
                    await ws.send_json({"type": "price_update", "symbol": symbol, "data": data})
                except Exception:
                    dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def broadcast_analysis_event(self, analysis_id: str, event: dict[str, Any]) -> None:
        """Send analysis event to all clients subscribed to this analysis."""
        dead: list[WebSocket] = []
        for ws, ids in self._analysis_subs.items():
            if analysis_id in ids:
                try:
                    await ws.send_json({"type": "analysis_event", "analysis_id": analysis_id, "data": event})
                except Exception:
                    dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def send_personal(self, websocket: WebSocket, message: dict[str, Any]) -> None:
        try:
            await websocket.send_json(message)
        except Exception:
            self.disconnect(websocket)


# Module-level singleton
manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """WebSocket handler for real-time subscriptions.

    Client messages (JSON):
        {"action": "subscribe", "symbols": ["AAPL", "MSFT"]}
        {"action": "unsubscribe", "symbols": ["AAPL"]}
        {"action": "subscribe_analysis", "analysis_id": "..."}
        {"action": "unsubscribe_analysis", "analysis_id": "..."}
        {"action": "ping"}
    """
    await manager.connect(websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await manager.send_personal(websocket, {"type": "error", "message": "Invalid JSON"})
                continue

            action = msg.get("action")

            if action == "subscribe":
                symbols = msg.get("symbols", [])
                for s in symbols:
                    manager.subscribe_symbol(websocket, s)
                await manager.send_personal(websocket, {
                    "type": "subscribed",
                    "symbols": [s.upper() for s in symbols],
                })

            elif action == "unsubscribe":
                symbols = msg.get("symbols", [])
                for s in symbols:
                    manager.unsubscribe_symbol(websocket, s)
                await manager.send_personal(websocket, {
                    "type": "unsubscribed",
                    "symbols": [s.upper() for s in symbols],
                })

            elif action == "subscribe_analysis":
                aid = msg.get("analysis_id")
                if aid:
                    manager.subscribe_analysis(websocket, aid)
                    await manager.send_personal(websocket, {
                        "type": "analysis_subscribed",
                        "analysis_id": aid,
                    })

            elif action == "unsubscribe_analysis":
                aid = msg.get("analysis_id")
                if aid:
                    manager.unsubscribe_analysis(websocket, aid)
                    await manager.send_personal(websocket, {
                        "type": "analysis_unsubscribed",
                        "analysis_id": aid,
                    })

            elif action == "ping":
                await manager.send_personal(websocket, {"type": "pong"})

            else:
                await manager.send_personal(websocket, {
                    "type": "error",
                    "message": f"Unknown action: {action}",
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        logger.exception("WebSocket error")
        manager.disconnect(websocket)
