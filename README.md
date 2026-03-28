# Financial Analysis Platform

一个基于 `FastAPI` + `React` + `Vite` 的金融分析平台，用于整合行情数据、关系图谱与 AI 分析能力，提供统一的分析与可视化入口。

当前仓库包含：

- `frontend/`：前端应用，负责页面展示与交互
- `backend/`：后端 API 与分析服务
- `docs/TECHNICAL_GUIDE.md`：系统改造与技术实现说明
- `scripts/run_dev.sh`：本地同时启动前后端的便捷脚本

## 项目简介

当前版本主要围绕以下能力构建：

- 基于 `FastAPI` 提供金融分析、市场数据、图谱与 WebSocket 接口
- 基于 `React` + `Vite` 提供前端分析页面与可视化体验
- 接入 `DeepSeek`（OpenAI 兼容模式）与 `Tushare Pro` 作为核心能力来源
- 使用 `PostgreSQL` 与 `Redis` 支撑数据存储、缓存与开发环境依赖

如未配置真实 API Key，服务通常仍可启动，但部分 AI 分析和实时数据能力不可用。

## 本地启动

### 1. 环境要求

- `Python 3.11+`
- `Node.js 18+`
- `Docker` / `Docker Compose`

### 2. 启动基础依赖

项目开发依赖 `PostgreSQL` 和 `Redis`，可先通过 Docker 启动：

```bash
docker compose up -d postgres redis
```

### 3. 配置后端环境变量

```bash
cp backend/.env.example backend/.env
```

至少建议检查以下配置：

- `DATABASE_URL`
- `REDIS_URL`
- `DEEPSEEK_API_KEY`
- `TUSHARE_API_TOKEN`

### 4. 启动后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端默认地址：`http://localhost:8000`  
接口文档：`http://localhost:8000/docs`

### 5. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端默认地址：`http://localhost:5173`

### 6. 可选：一键启动前后端

在前后端依赖安装完成后，也可以直接执行：

```bash
bash scripts/run_dev.sh
```

该脚本会同时启动后端 `uvicorn` 和前端 `vite` 开发服务。

## 补充说明

- 更完整的系统改造背景与技术细节见 `docs/TECHNICAL_GUIDE.md`
- `docker-compose.yml` 当前主要用于本地依赖服务编排
