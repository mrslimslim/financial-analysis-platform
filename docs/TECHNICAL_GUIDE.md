# Financial Analysis Platform — 系统改造技术文档

## 目录

1. [改造概述](#改造概述)
2. [架构说明](#架构说明)
3. [环境配置](#环境配置)
4. [接口调用示例](#接口调用示例)
5. [数据流说明](#数据流说明)
6. [部署指南](#部署指南)
7. [故障排除方案](#故障排除方案)

---

## 改造概述

本次系统改造涉及三大核心变更：

| 模块 | 改造前 | 改造后 |
|------|--------|--------|
| 大模型 | Anthropic Claude | DeepSeek（OpenAI 兼容模式） |
| 金融数据源 | Alpha Vantage + Yahoo Finance | Tushare Pro |
| 新闻数据源 | NewsAPI | 自研爬虫（华尔街见闻 + 金十数据 + 财联社） |

### 改造文件清单

```
backend/
├── app/
│   ├── config.py                          # ✅ 配置替换（DeepSeek + Tushare）
│   ├── agents/
│   │   ├── base.py                        # ✅ 核心重写（Anthropic → OpenAI 兼容）
│   │   ├── coordinator.py                 # ✅ 协调器适配
│   │   ├── experts/
│   │   │   ├── stock_expert.py            # ✅ 接口适配
│   │   │   ├── bond_expert.py             # ✅ 接口适配
│   │   │   ├── commodity_expert.py        # ✅ 接口适配
│   │   │   ├── crypto_expert.py           # ✅ 接口适配
│   │   │   └── currency_expert.py         # ✅ 接口适配
│   │   └── functional/
│   │       ├── macro_analysis.py          # ✅ 接口适配
│   │       ├── micro_analysis.py          # ✅ 接口适配
│   │       ├── risk_assessment.py         # ✅ 接口适配
│   │       └── report_generation.py       # ✅ 接口适配
│   ├── api/v1/
│   │   ├── analysis.py                    # ✅ LLM 客户端替换
│   │   └── market_data.py                 # ✅ 数据源替换 + 新增新闻端点
│   └── data/
│       ├── aggregator.py                  # ✅ 全面重写
│       └── providers/
│           ├── __init__.py                # ✅ 导入更新
│           ├── tushare_provider.py        # 🆕 新增 Tushare 数据提供者
│           ├── news_crawler.py            # 🆕 新增新闻爬虫
│           └── fred.py                    # 保留（作为美国宏观数据补充）
├── .env.example                           # ✅ 配置模板更新
└── pyproject.toml                         # ✅ 依赖更新
```

---

## 架构说明

### 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (React)                       │
│              Vite + Tailwind + ECharts                     │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP / WebSocket / SSE
┌─────────────────────▼───────────────────────────────────┐
│                  FastAPI Backend                          │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │  API v1     │  │  WebSocket   │  │     SSE        │  │
│  │  Endpoints  │  │  Handler     │  │   Streaming    │  │
│  └──────┬──────┘  └──────┬───────┘  └───────┬────────┘  │
│         │                │                   │           │
│  ┌──────▼────────────────▼───────────────────▼────────┐  │
│  │            Coordinator Agent (协调器)                │  │
│  │  ┌──────────────────────────────────────────────┐   │  │
│  │  │  DeepSeek LLM (OpenAI 兼容模式)              │   │  │
│  │  │  base_url: https://api.deepseek.com          │   │  │
│  │  │  model: deepseek-chat                        │   │  │
│  │  └──────────────────────────────────────────────┘   │  │
│  │                                                      │  │
│  │  ┌─ Phase 1 (并行) ──────────────────────────────┐  │  │
│  │  │  MacroAgent │ MicroAgent │ Expert Agents      │  │  │
│  │  └───────────────────────────────────────────────┘  │  │
│  │  ┌─ Phase 2 ────┐  ┌─ Phase 3 ──────────────────┐  │  │
│  │  │ RiskAgent    │  │ Graph Transmission Engine  │  │  │
│  │  └──────────────┘  └────────────────────────────┘  │  │
│  │  ┌─ Phase 4 ────────────────────────────────────┐  │  │
│  │  │ ReportGenerationAgent                        │  │  │
│  │  └──────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─ Data Layer ────────────────────────────────────────┐  │
│  │  ┌──────────────┐  ┌─────────────┐  ┌────────────┐ │  │
│  │  │  Tushare Pro │  │ News Crawler│  │    FRED    │ │  │
│  │  │  (金融数据)   │  │ (新闻爬虫)  │  │ (美国宏观) │ │  │
│  │  └──────────────┘  └─────────────┘  └────────────┘ │  │
│  │                                                     │  │
│  │  ┌──────────────┐  ┌─────────────────────────────┐ │  │
│  │  │  Redis Cache │  │  PostgreSQL (持久化存储)     │ │  │
│  │  └──────────────┘  └─────────────────────────────┘ │  │
│  └─────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────┘
```

### DeepSeek 模型集成

DeepSeek 通过 OpenAI 兼容模式接入，使用 `openai` Python SDK：

```python
from openai import AsyncOpenAI

client = AsyncOpenAI(
    api_key="your_deepseek_api_key",
    base_url="https://api.deepseek.com",
)

response = await client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "user", "content": "..."}],
    tools=[...],  # Function Calling 支持
)
```

**关键适配点：**

1. **消息格式**：Claude 的 `system` 参数 → OpenAI 的 `system` role message
2. **Tool 格式**：Claude `input_schema` → OpenAI `parameters`（在 `BaseAgent._convert_tools_to_openai_format` 中自动转换）
3. **响应解析**：Claude `response.content[].text` → OpenAI `response.choices[0].message.content`
4. **Tool 结果**：Claude `tool_result` → OpenAI `tool` role message

### Tushare 数据接口

Tushare Pro 使用统一的 HTTP POST 接口：

```python
POST http://api.tushare.pro
{
    "api_name": "daily",
    "token": "your_token",
    "params": {"ts_code": "000001.SZ", "start_date": "20240101"},
    "fields": "ts_code,trade_date,open,high,low,close,vol"
}
```

**支持的数据类型：**
- 股票行情（日线、周线、月线）
- 指数行情（上证、深证、沪深300 等）
- 宏观经济数据（GDP、CPI、PPI、M2）
- 利率数据（SHIBOR）
- 外汇数据

### 新闻爬虫系统

```
┌─ News Crawler ────────────────────────────────────────────────┐
│                                                                │
│  ┌─────────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │  华尔街见闻       │  │  金十数据     │  │   财联社         │  │
│  │  wallstcn API   │  │  jin10 API   │  │   cls API        │  │
│  └────────┬────────┘  └──────┬───────┘  └────────┬─────────┘  │
│           │                  │                    │            │
│  ┌────────▼──────────────────▼────────────────────▼─────────┐  │
│  │              反爬虫 & 频率控制层                            │  │
│  │  • 随机 User-Agent 轮换                                   │  │
│  │  • 请求频率限制（每源独立）                                 │  │
│  │  • 指数退避重试（最多 3 次）                                │  │
│  │  • 403/429 检测与长延迟处理                                │  │
│  └───────────────────────┬──────────────────────────────────┘  │
│                          │                                     │
│  ┌───────────────────────▼──────────────────────────────────┐  │
│  │              结果聚合层                                    │  │
│  │  • 多源并行抓取                                           │  │
│  │  • 标题 hash 去重                                         │  │
│  │  • 时间排序                                               │  │
│  │  • Redis 缓存（15 分钟 TTL）                              │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────┘
```

---

## 环境配置

### 1. 系统要求

- Python 3.11+
- PostgreSQL 16+
- Redis 7+
- Node.js 18+（前端）

### 2. API Key 获取

| 服务 | 获取地址 | 说明 |
|------|---------|------|
| DeepSeek API | https://platform.deepseek.com/ | 注册后获取 API Key |
| Tushare Pro | https://tushare.pro/register | 注册后在个人中心获取 Token |
| FRED（可选） | https://fred.stlouisfed.org/docs/api/api_key.html | 美国宏观数据补充 |

### 3. 配置文件

复制 `.env.example` 为 `.env` 并填写真实值：

```bash
cd backend
cp .env.example .env
```

**必填配置项：**

```env
# DeepSeek 大模型（必须）
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# Tushare 金融数据（必须）
TUSHARE_API_TOKEN=your_tushare_token_here

# FRED 宏观数据（可选，提供美国宏观数据）
FRED_API_KEY=your_fred_api_key_here
```

**新闻爬虫配置（可选调优）：**

```env
NEWS_CRAWL_TIMEOUT=15        # 单个请求超时（秒）
NEWS_CRAWL_MAX_RETRIES=3     # 最大重试次数
NEWS_CRAWL_INTERVAL=60       # 最小请求间隔（秒）
```

### 4. 安装依赖

```bash
cd backend
pip install -e ".[dev]"
```

### 5. 启动服务

```bash
# 启动 PostgreSQL 和 Redis（Docker）
docker-compose up -d postgres redis

# 启动后端
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 启动前端（另一个终端）
cd frontend
npm install
npm run dev
```

---

## 接口调用示例

### DeepSeek 模型调用

```python
from app.agents.base import create_llm_client

# 创建客户端
client = create_llm_client()

# 基本对话
response = await client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是一个金融分析专家。"},
        {"role": "user", "content": "分析央行最新降息对 A 股的影响"},
    ],
    max_tokens=4096,
)
print(response.choices[0].message.content)
```

### Tushare 数据获取

```python
from app.data.providers.tushare_provider import get_quote, get_ohlcv, get_macro_indicator

# 获取股票行情
quote = await get_quote("000001.SZ")  # 平安银行
print(f"价格: {quote['price']}, 涨跌幅: {quote['change_pct']}%")

# 获取 K 线数据
ohlcv = await get_ohlcv("600000.SH", period="3mo")
print(f"共 {len(ohlcv)} 条数据")

# 获取宏观数据
gdp = await get_macro_indicator("cn_gdp")
print(f"最新 GDP: {gdp['latest']}")

cpi = await get_macro_indicator("cn_cpi")
print(f"最新 CPI: {cpi['latest']}")
```

### 新闻爬虫

```python
from app.data.providers.news_crawler import search_news, get_headlines

# 搜索新闻
news = await search_news("央行降息", page_size=10)
for article in news["articles"]:
    print(f"[{article['source']}] {article['title']}")

# 获取最新快讯
headlines = await get_headlines(page_size=20)
for article in headlines["articles"]:
    print(f"[{article['source']}] {article['title']} - {article['published_at']}")
```

### HTTP API 端点

```bash
# 获取股票行情
GET /api/v1/market/quote/000001.SZ

# 获取 K 线数据
GET /api/v1/market/history/600000.SH?period=3m

# 获取行业热力图
GET /api/v1/market/heatmap

# 获取金融新闻
GET /api/v1/market/news?query=降息&page_size=10

# 创建分析任务
POST /api/v1/analysis
{
    "event_text": "央行宣布降准 50 个基点",
    "language": "zh"
}

# 获取分析结果
GET /api/v1/analysis/{analysis_id}

# SSE 实时流
GET /api/v1/analysis/{analysis_id}/stream
```

---

## 数据流说明

### 分析任务数据流

```
用户输入事件 → POST /api/v1/analysis
    │
    ▼
[1] Coordinator 接收请求
    │
    ▼
[2] DeepSeek 事件分类
    │ system: "classify into: monetary_policy, geopolitical, ..."
    │ user: "央行宣布降准 50 个基点"
    │ response: "monetary_policy"
    │
    ▼
[3] 生成分析计划
    │ required_agents: [macro, micro, bond, currency, stock]
    │
    ▼
[4] Phase 1: 并行执行
    │
    ├── MacroAgent → DeepSeek（含 tool calls）
    │   └── Tools: fetch_macro_indicators, shibor, cn_cpi
    │   └── Data: Tushare GDP/CPI/PPI/M2/SHIBOR
    │
    ├── MicroAgent → DeepSeek（含 tool calls）
    │   └── Tools: fetch_quote, fetch_ohlcv, sector_performance
    │   └── Data: Tushare 个股行情 + 行业数据
    │
    ├── BondExpert → DeepSeek
    ├── CurrencyExpert → DeepSeek
    └── StockExpert → DeepSeek
    │
    ▼
[5] Phase 2: 风险评估
    │ 输入: Phase 1 所有结果
    │ RiskAgent → DeepSeek（VaR, 历史类比, 情景分析）
    │
    ▼
[6] Phase 3: 传导图计算
    │ Coordinator → DeepSeek（graph tools）
    │ NetworkX 图引擎计算传导链
    │
    ▼
[7] Phase 4: 报告生成
    │ ReportAgent → DeepSeek
    │ 输入: 全部 Phase 1-3 结果
    │ 输出: 中英文双语结构化报告
    │
    ▼
[8] 结果持久化 → PostgreSQL
    │
    ▼
[9] SSE 推送 → 前端实时展示
```

### 新闻数据流

```
用户请求新闻 → GET /api/v1/market/news?query=xxx
    │
    ▼
[1] 检查 Redis 缓存（TTL: 15 分钟）
    │
    ├── 缓存命中 → 直接返回
    │
    └── 缓存未命中
        │
        ▼
[2] 并行发起三个来源的请求
    │
    ├── 华尔街见闻 API (wallstcn)
    │   └── GET https://api-one.wallstcn.com/apiv1/...
    │
    ├── 金十数据 API (jin10)
    │   └── GET https://flash-api.jin10.com/get_flash_list
    │
    └── 财联社 API (cls)
        └── GET https://www.cls.cn/nodeapi/updateTelegraph
    │
    ▼
[3] 聚合处理
    │ • HTML 标签清理
    │ • 标题 hash 去重
    │ • 按时间排序
    │
    ▼
[4] 写入 Redis 缓存
    │
    ▼
[5] 返回结果
```

---

## 部署指南

### Docker 部署（推荐）

```bash
# 1. 配置环境变量
cp backend/.env.example backend/.env
# 编辑 .env 填写真实的 API Key

# 2. 一键启动所有服务
docker-compose up -d

# 3. 查看日志
docker-compose logs -f backend
```

### 手动部署

```bash
# 1. 启动 PostgreSQL
docker run -d --name fap-postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=finance_platform \
  -p 5432:5432 \
  postgres:16-alpine

# 2. 启动 Redis
docker run -d --name fap-redis \
  -p 6379:6379 \
  redis:7-alpine

# 3. 安装 Python 依赖
cd backend
pip install -e ".[dev]"

# 4. 启动后端
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 5. 启动前端
cd frontend
npm install
npm run dev
```

### 生产环境建议

1. **反向代理**：使用 Nginx 作为反向代理，处理 SSL 和负载均衡
2. **进程管理**：使用 Gunicorn + Uvicorn workers
3. **监控**：配置 Prometheus + Grafana 监控 API 响应时间和错误率
4. **日志**：使用结构化日志（JSON 格式），对接 ELK 或 Loki
5. **缓存**：Redis 使用持久化模式（AOF），防止重启丢失
6. **爬虫**：考虑部署代理池以降低被封风险

```bash
# 生产环境启动命令
gunicorn app.main:app \
  --worker-class uvicorn.workers.UvicornWorker \
  --workers 4 \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --access-logfile - \
  --error-logfile -
```

---

## 故障排除方案

### DeepSeek 相关

| 问题 | 可能原因 | 解决方案 |
|------|---------|---------|
| `401 Unauthorized` | API Key 无效或过期 | 检查 `DEEPSEEK_API_KEY` 配置，前往 platform.deepseek.com 确认 |
| `429 Too Many Requests` | 超出速率限制 | 系统已内置重试机制（指数退避），也可降低并发 agent 数量 |
| `Timeout` | 网络问题或模型响应慢 | 检查网络连接，调整 `DEFAULT_TIMEOUT`（默认 120s） |
| `Function calling 不工作` | 模型不支持 | 确认使用 `deepseek-chat` 模型，该模型支持 Function Calling |
| `JSON 解析失败` | 模型输出格式不规范 | 系统已处理此情况（fallback 到 raw text），可优化 system prompt |

### Tushare 相关

| 问题 | 可能原因 | 解决方案 |
|------|---------|---------|
| `Tushare API token not configured` | 未设置 Token | 检查 `.env` 中的 `TUSHARE_API_TOKEN` |
| `API 返回空数据` | 权限不足 | 部分接口需要 Tushare 积分 ≥ 120，升级账号等级 |
| `HTTP 错误` | 服务端异常 | 稍后重试，Tushare 偶尔维护 |
| `股票代码无法识别` | 格式不正确 | 使用标准格式如 `000001.SZ`、`600000.SH`；6 位纯数字也可自动识别 |
| `指数数据为空` | 使用了错误的接口 | 指数需要用 `index_daily` 而非 `daily`，代码已自动判断 |

### 新闻爬虫相关

| 问题 | 可能原因 | 解决方案 |
|------|---------|---------|
| `403 Forbidden` | 被反爬虫拦截 | 系统已内置 UA 轮换和频率控制；若持续 403，增加 `NEWS_CRAWL_INTERVAL` |
| `所有来源都失败` | 网络问题 | 检查服务器到目标网站的连通性 |
| `数据延迟` | Redis 缓存 | 缓存 TTL 为 15 分钟，可通过 API 清除缓存或调整 `CACHE_TTL_NEWS` |
| `搜索结果不准确` | 关键词不匹配 | 金十数据仅支持客户端过滤，改用更精确的关键词 |
| `部分来源返回空` | API 变更 | 检查对应来源的 API 是否更新，更新解析逻辑 |

### 通用问题

| 问题 | 可能原因 | 解决方案 |
|------|---------|---------|
| `Redis 连接失败` | Redis 未启动 | 启动 Redis：`docker-compose up -d redis` |
| `数据库连接失败` | PostgreSQL 未启动 | 启动 PG：`docker-compose up -d postgres` |
| `ImportError: openai` | 依赖未安装 | 运行 `pip install -e ".[dev]"` |
| `SSE 断连` | 超时或网络不稳定 | 前端已有重连机制，后端 keepalive 间隔 60s |

### 调试技巧

```bash
# 开启详细日志
LOG_LEVEL=DEBUG uvicorn app.main:app --reload

# 测试 DeepSeek 连接
python -c "
import asyncio
from app.agents.base import create_llm_client
async def test():
    client = create_llm_client()
    resp = await client.chat.completions.create(
        model='deepseek-chat',
        messages=[{'role': 'user', 'content': 'hello'}],
        max_tokens=100,
    )
    print(resp.choices[0].message.content)
asyncio.run(test())
"

# 测试 Tushare 连接
python -c "
import asyncio
from app.data.providers.tushare_provider import get_quote
async def test():
    result = await get_quote('000001.SZ')
    print(result)
asyncio.run(test())
"

# 测试新闻爬虫
python -c "
import asyncio
from app.data.providers.news_crawler import get_headlines
async def test():
    result = await get_headlines(page_size=5)
    for a in result['articles']:
        print(f'[{a[\"source\"]}] {a[\"title\"]}')
asyncio.run(test())
"
```
