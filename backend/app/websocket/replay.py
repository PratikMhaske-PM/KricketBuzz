import asyncio
import logging

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal
from app.models.ball import Ball
from app.models.match import Match
from app.services.match_service import _serialize_ball
from app.websocket.events import (
    make_error_event,
    make_heartbeat_event,
    make_replay_complete_event,
)
from app.websocket.manager import ws_manager

logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL_SECONDS = 20.0


async def handle_match_websocket(
    websocket: WebSocket,
    match_id: str,
    since: int = 0,
) -> None:
    """
    Native FastAPI WebSocket handler with RACE-FREE replay-to-live synchronization:

    1. Accept connection.
    2. Subscribe and start buffering live Redis Pub/Sub events BEFORE reading DB.
    3. Query PostgreSQL for all balls where match_id == match_id and seq > since ORDER BY seq ASC.
    4. Stream historical balls in ascending sequence order, updating `last_sent_seq`.
    5. Flush buffered live events (deduplicating any seq <= last_sent_seq) and atomically switch to live.
    6. Send heartbeat pings and listen for client pongs until disconnect.
    """
    await websocket.accept()
    safe_since = max(0, since)

    # Step 2: Subscribe and buffer live events FIRST (eliminates gap between DB read and subscribe!)
    conn = ws_manager.subscribe_buffered(match_id, websocket, safe_since)

    try:
        # Step 3: Query historical events from PostgreSQL
        async with AsyncSessionLocal() as db:
            match_exists = (
                await db.execute(select(Match.id).where(Match.id == match_id))
            ).scalar_one_or_none()
            if match_exists is None:
                await websocket.send_json(make_error_event(f"Match '{match_id}' not found."))
                await websocket.close(code=4404)
                return

            stmt = (
                select(Ball)
                .options(selectinload(Ball.commentary))
                .where(Ball.match_id == match_id, Ball.seq > safe_since)
                .order_by(Ball.seq.asc())
            )
            historical_balls = list((await db.execute(stmt)).scalars().all())

        # Step 4: Replay historical balls strictly in ascending seq order
        replayed_count = 0
        for ball in historical_balls:
            payload = _serialize_ball(ball, ball.commentary).model_dump(mode="json")
            ok = await ws_manager.send_event_dedup(conn, payload)
            if not ok:
                return
            replayed_count += 1

        # Step 5: Atomically flush buffer & go live (deduplicating any overlap with DB replay)
        flushed_count = await ws_manager.flush_buffer_and_go_live(conn)

        await ws_manager.send_event_dedup(
            conn,
            make_replay_complete_event(
                match_id=match_id,
                last_seq=conn.last_sent_seq,
                replayed_count=replayed_count + flushed_count,
            ),
        )

        # Step 6: Keep connection alive with heartbeats and handle client messages
        while not conn.closed:
            try:
                raw_msg = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=HEARTBEAT_INTERVAL_SECONDS,
                )
                if raw_msg.strip().lower() == "ping":
                    await ws_manager.send_event_dedup(conn, {"type": "pong"})
            except asyncio.TimeoutError:
                ok = await ws_manager.send_event_dedup(conn, make_heartbeat_event())
                if not ok:
                    break
            except WebSocketDisconnect:
                break
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.warning("WebSocket error on match=%s: %s", match_id, exc)
    finally:
        ws_manager.unsubscribe(conn)
