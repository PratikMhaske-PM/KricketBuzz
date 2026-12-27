import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import Depends, FastAPI, Query, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1 import admin, ask, auth, chat, leaderboard, matches, predictions
from app.core.config import settings
from app.core.database import AsyncSessionLocal, get_db
from app.core.redis import redis_manager
from app.services.auth_service import ensure_seed_admin
from app.services.match_service import ensure_seed_matches
from app.websocket.manager import ws_manager
from app.websocket.replay import handle_match_websocket
from app.workers.commentary_worker import run_commentary_worker
from app.workers.simulator import DemoSimulator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Starting %s (%s)...", settings.APP_NAME, settings.ENVIRONMENT)

    is_vercel = bool(os.getenv("VERCEL"))
    is_render = bool(os.getenv("RENDER"))

    # Connect Redis & start WebSocket Pub/Sub fan-out listener (skip long-lived listener on Vercel serverless)
    try:
        await redis_manager.connect()
    except Exception as exc:
        logger.warning("Initial Redis connect failed: %s", exc)
    if not is_vercel:
        await ws_manager.start()

    # Seed initial admin user & matches idempotently
    try:
        async with AsyncSessionLocal() as db:
            await ensure_seed_admin(db)
            await ensure_seed_matches(db)
    except Exception as exc:
        logger.warning("Startup seed skipped (run migrations first?): %s", exc)

    # Embedded simulator + commentary worker:
    # - NEVER run inside ephemeral Vercel serverless functions.
    # - Run when EMBEDDED_SIMULATOR=true, or automatically on single-service Render deploys
    #   (safe with multiple instances/workers thanks to the Redis distributed leader lock).
    stop_event = asyncio.Event()
    bg_tasks: list[asyncio.Task[None]] = []
    if is_vercel:
        logger.info("Vercel serverless detected -> skipping background simulator and Pub/Sub listener.")
    elif settings.EMBEDDED_SIMULATOR or is_render:
        logger.info("Launching leader-elected simulator & commentary worker (interval=%.2fs).", settings.SIMULATOR_INTERVAL_SECONDS)
        simulator = DemoSimulator()
        bg_tasks.append(asyncio.create_task(simulator.run(stop_event)))
        bg_tasks.append(asyncio.create_task(run_commentary_worker(stop_event)))

    try:
        yield
    finally:
        stop_event.set()
        for task in bg_tasks:
            task.cancel()
        if bg_tasks:
            await asyncio.gather(*bg_tasks, return_exceptions=True)
        await ws_manager.stop()
        await redis_manager.close()
        logger.info("Shutdown complete.")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Real-time cricket platform with FastAPI WebSockets, Redis Pub/Sub, predictions, moderated fan chat, and Google Gemini AI.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"^https://.*\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["Health"])
async def health_check(db: AsyncSession = Depends(get_db)) -> dict:
    db_ok = False
    try:
        await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        logger.warning("Database healthcheck failed: %s", exc)

    redis_ok = await redis_manager.ping()
    status_str = "ok" if (db_ok and redis_ok) else "degraded"
    return {
        "status": status_str,
        "service": "krikbuzz-live-backend",
        "database": "up" if db_ok else "down",
        "redis": "up" if redis_ok else "down",
        "ws_connections": ws_manager.connection_count(),
    }


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    matchId: str = Query(default="demo", min_length=1, max_length=64),
    since: int = Query(default=0, ge=0),
) -> None:
    await handle_match_websocket(websocket, match_id=matchId, since=since)


# Register versioned API routers matching the exact required API contract
app.include_router(auth.router)
app.include_router(matches.router)
app.include_router(predictions.router)
app.include_router(leaderboard.router)
app.include_router(chat.router)
app.include_router(ask.router)
app.include_router(admin.router)
