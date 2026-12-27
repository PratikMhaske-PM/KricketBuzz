# Krikbuzz Live

Production-style full-stack real-time cricket platform built with **FastAPI**, **React + Vite + TypeScript**, **PostgreSQL**, **Redis**, **Native WebSockets**, and **Google Gemini AI**.

## Architecture

Three deployable applications orchestrated with Docker Compose:

1. **Frontend (`frontend/`)** — React 18, Vite, TypeScript, Tailwind CSS, React Router, TanStack Query, Zustand, Axios, Native WebSocket client, Lucide React, Recharts.
2. **Backend (`backend/app/main.py`)** — Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0 async, AsyncPG, Alembic, PyJWT, `pwdlib[argon2]`, Native FastAPI WebSockets + Redis Pub/Sub.
3. **Background Worker (`backend/app/workers/runner.py`)** — Leader-elected continuous `demo` cricket simulator (Redis distributed lock) + asynchronous Google Gemini commentary worker consuming a Redis queue.

```text
React Frontend  <-- HTTP /api & WS /ws -->  FastAPI Backend(s)  <-- Pub/Sub -->  Redis
                                                   |                               ^
                                                   v                               |
                                              PostgreSQL  <--- Background Worker --+
                                                               (Simulator + AI Commentary)
```

## Key Features

- **Race-Free WebSocket Replay (`/ws?matchId=demo&since=0`)**: Subscribes and buffers live Redis Pub/Sub events *before* querying PostgreSQL history, replays missed deliveries in strictly ascending `seq` order, then atomically flushes the buffer while deduplicating overlaps (`seq <= last_sent_seq`).
- **Leader-Elected Demo Simulator**: Uses a Redis compare-and-extend distributed lock (`krikbuzz:lock:simulator:demo`) plus PostgreSQL `SELECT ... FOR UPDATE` row locking so multiple backend/worker replicas can never generate duplicate deliveries.
- **Official Cricket Scoring Engine**: Legal vs. illegal deliveries (`WIDE`, `NO_BALL`, `BYE`, `LEG_BYE`), strike rotation, bowler rotation (no consecutive overs), run-out bowler credit rule, innings transitions, and target chases.
- **Over Predictions & Live Leaderboard**: One prediction per user per innings and over (`0-5`, `6-10`, `11+`), locked when the relevant over begins. Settled atomically on the 6th legal ball (`exact = 10 pts`, `adjacent = 3 pts`, `else = 0 pts`).
- **Moderated Fan Chat**: Redis Lua atomic sliding-window rate limit (max **5 messages / 10 seconds / user**, HTTP `429`) + Gemini moderation with local fallback (HTTP `422` for blocked content).
- **Async AI Commentary**: One punchy line per delivery generated strictly from delivery data in the background worker so live scores are never delayed; graceful fallback commentary when `GEMINI_API_KEY` is empty or unavailable.
- **Ask the Match (`/api/matches/{id}/ask`)**: Computes factual answers (`top scorer`, `highest wicket taker`, `total runs`, `wickets`, `current run rate`, `current batter`, `current bowler`, `partnerships`) directly from PostgreSQL SQL and refuses unsupported questions.
- **Strict RBAC Authentication**: Argon2id password hashing + JWT. `POST /api/auth/signup` always forces `role=FAN` server-side. `POST /api/matches/{id}/simulate` requires verified `ADMIN` role (`401`/`403` otherwise).

## Quick Start (Docker Compose)

```bash
cp .env.example .env
# Optionally set GEMINI_API_KEY in .env
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API & Docs: `http://localhost:8000/docs`
- WebSocket stream: `ws://localhost:8000/ws?matchId=demo&since=0`
- Default seeded Admin: `admin@krikbuzz.live` / `AdminPass123!` (configurable via `.env`)

## Local Development

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

In a second terminal (background simulator + async AI commentary worker):
```bash
cd backend
python -m app.workers.runner
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## API Contract

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | DB, Redis & WS health status |
| `GET` | `/api/matches` | Public | List matches with live summaries |
| `GET` | `/api/matches/{id}` | Public | Full scoreboard, cards, overs, partnerships, worm |
| `GET` | `/api/matches/{id}/balls?since={seq}` | Public | Ascending deliveries after `seq` |
| `GET` | `/api/matches/{id}/leaderboard` | Public | Ranked fan prediction leaderboard |
| `GET` | `/api/matches/{id}/chat` | Public | Recent persisted fan chat messages |
| `POST` | `/api/auth/signup` | Public | Register `FAN` account (returns JWT) |
| `POST` | `/api/auth/login` | Public | Login with Argon2id check (returns JWT) |
| `GET` | `/api/auth/me` | User | Profile & prediction analytics |
| `POST` | `/api/matches/{id}/predictions` | User | Submit over prediction (`0-5`, `6-10`, `11+`) |
| `GET` | `/api/matches/{id}/predictions/me` | User | Current user's predictions for match |
| `POST` | `/api/matches/{id}/chat` | User | Rate-limited, AI-moderated chat message |
| `POST` | `/api/matches/{id}/ask` | Public | SQL-backed match Q&A (`{"answer":"..."}`) |
| `POST` | `/api/matches/{id}/simulate` | ADMIN | Trigger ball, burst, auto-toggle, or reset cycle |
| `GET` | `/api/admin/status` | ADMIN | System metrics and connection counts |
| `WS` | `/ws?matchId=demo&since=0` | Public | Race-free replay-to-live event stream |

## Running Tests & Load Testing

```bash
cd backend
pytest -v
```

Load testing with Locust:
```bash
locust -f loadtest/locustfile.py --host http://localhost:8000
```
