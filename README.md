# Financial Analysis Platform

Financial Analysis Platform is a full-stack application for event-driven market analysis. It combines a React frontend, a FastAPI backend, a financial knowledge graph, and multi-agent analysis workflows to turn a market event into a structured report with graph-based transmission context.

## Stack

- Frontend: React 19, TypeScript, Vite, Tailwind CSS, Zustand, ECharts
- Backend: FastAPI, SQLAlchemy async, PostgreSQL, Redis
- Analysis layer: multi-agent orchestration with DeepSeek-compatible OpenAI APIs
- Data layer: Tushare, FRED, internal news crawler, graph seed data in YAML

## Repository Layout

```text
.
├── backend/                # FastAPI app, agents, graph engine, tests
├── frontend/               # Vite + React application
├── docs/                   # Additional technical notes
├── scripts/                # Local development helpers
└── docker-compose.yml      # Service wiring for local infra
```

## Current Product Areas

The frontend routes currently expose four main experiences:

- `/dashboard` — market overview, ticker bar, heatmap, recent analyses
- `/analysis` — submit and monitor event analysis runs
- `/graph` — explore the financial relationship graph
- `/history` — browse previous analysis runs

The backend exposes a health endpoint at `/health` and versioned APIs under `/api/v1` for:

- analysis creation, history, detail, and SSE streaming
- market quote, history, heatmap, and news
- graph data and transmission calculations
- agent status

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 16+
- Redis 7+

## Local Development

### 1. Start infrastructure

Run PostgreSQL and Redis locally however you prefer, or use the services in `docker-compose.yml`.

### 2. Configure the backend

```bash
cd backend
cp .env.example .env
```

Important variables in `backend/.env`:

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/finance_platform
REDIS_URL=redis://localhost:6379/0
TUSHARE_API_TOKEN=your_tushare_token_here
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

`FRED_API_KEY` is optional.

### 3. Install dependencies

Backend:

```bash
cd backend
pip install -e ".[dev]"
```

Frontend:

```bash
cd frontend
npm install
```

### 4. Run the app

Start both apps together:

```bash
./scripts/run_dev.sh
```

Or run them separately:

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

```bash
cd frontend
npm run dev -- --host 0.0.0.0 --port 5173
```

Default local URLs:

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`

The Vite dev server proxies `/api` and `/ws` requests to the backend.

## Validation

Backend tests:

```bash
cd backend
pytest
```

Frontend production build:

```bash
cd frontend
npm run build
```

Graph seed validation:

```bash
python scripts/seed_graph.py
```

## Notes

- `docs/TECHNICAL_GUIDE.md` contains more detailed migration and architecture notes.
- `docker-compose.yml` references frontend and backend Dockerfiles that are not present in this branch, so the local commands above are the reliable setup path today.
- The backend loads environment variables from `backend/.env` via `pydantic-settings`.

