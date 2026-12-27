import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket
import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass(eq=False)
class BufferedConnection:
    websocket: WebSocket
    match_id: str
    last_sent_seq: int = 0
    is_buffering: bool = True
    buffer: asyncio.Queue[dict[str, Any]] = field(default_factory=asyncio.Queue)
    send_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    closed: bool = False


class ConnectionManager:
    """
    Manages WebSocket connections per match with Redis Pub/Sub fan-out across
    multiple FastAPI instances and race-free replay-to-live buffering.
    """

    def __init__(self) -> None:
        self._connections: dict[str, set[BufferedConnection]] = {}
        self._pubsub_redis: aioredis.Redis | None = None
        self._pubsub: aioredis.client.PubSub | None = None
        self._listener_task: asyncio.Task[None] | None = None
        self._subscribed_channels: set[str] = set()
        self._running: bool = False

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        try:
            self._pubsub_redis = aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                health_check_interval=30,
            )
            self._pubsub = self._pubsub_redis.pubsub(ignore_subscribe_messages=True)
            # Subscribe to pattern so every match channel across instances is received immediately
            pattern = f"{settings.REDIS_MATCH_CHANNEL_PREFIX}*"
            await self._pubsub.psubscribe(pattern)
            self._subscribed_channels.add(pattern)
            self._listener_task = asyncio.create_task(self._redis_listener_loop())
            logger.info("WebSocket ConnectionManager subscribed to Redis pattern %s", pattern)
        except Exception as exc:
            logger.warning("Redis Pub/Sub listener failed to start (local mode fallback): %s", exc)
            self._listener_task = None

    async def stop(self) -> None:
        self._running = False
        if self._listener_task is not None:
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass
            self._listener_task = None

        if self._pubsub is not None:
            try:
                await self._pubsub.aclose()
            except Exception:
                pass
            self._pubsub = None

        if self._pubsub_redis is not None:
            try:
                await self._pubsub_redis.aclose()
            except Exception:
                pass
            self._pubsub_redis = None

        self._subscribed_channels.clear()

    async def _redis_listener_loop(self) -> None:
        prefix = settings.REDIS_MATCH_CHANNEL_PREFIX
        while self._running and self._pubsub is not None:
            try:
                message = await self._pubsub.get_message(timeout=1.0)
                if message is None:
                    continue
                if message.get("type") not in ("message", "pmessage"):
                    continue

                channel = str(message.get("channel") or "")
                if not channel.startswith(prefix):
                    continue
                match_id = channel[len(prefix) :]
                raw_data = message.get("data")
                if not isinstance(raw_data, str):
                    continue

                event = json.loads(raw_data)
                await self.broadcast_local(match_id, event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("Redis Pub/Sub listener error: %s", exc)
                await asyncio.sleep(0.5)

    def subscribe_buffered(self, match_id: str, websocket: WebSocket, since: int) -> BufferedConnection:
        """
        Register connection in BUFFERING mode BEFORE querying PostgreSQL history.
        All live events arriving during DB replay are appended to `conn.buffer`.
        """
        conn = BufferedConnection(
            websocket=websocket,
            match_id=match_id,
            last_sent_seq=max(0, since),
            is_buffering=True,
        )
        self._connections.setdefault(match_id, set()).add(conn)
        return conn

    def unsubscribe(self, conn: BufferedConnection) -> None:
        conn.closed = True
        group = self._connections.get(conn.match_id)
        if group is not None:
            group.discard(conn)
            if not group:
                self._connections.pop(conn.match_id, None)

    async def send_event_dedup(self, conn: BufferedConnection, event: dict[str, Any]) -> bool:
        """
        Send event while strictly enforcing ascending seq numbers for `type == 'ball'`.
        Returns False if the connection dropped.
        """
        if conn.closed:
            return False

        if event.get("type") == "ball":
            seq = int(event.get("seq", 0))
            if seq <= conn.last_sent_seq:
                return True  # Deduplicate already-sent sequence number
            conn.last_sent_seq = seq

        async with conn.send_lock:
            if conn.closed:
                return False
            try:
                await conn.websocket.send_json(event)
                return True
            except Exception:
                conn.closed = True
                return False

    async def flush_buffer_and_go_live(self, conn: BufferedConnection) -> int:
        """
        Drain all buffered live events in arrival order and switch atomically to live mode.
        Because asyncio is cooperative and we flip `is_buffering = False` without awaiting
        after the final empty check, zero events can slip between drain and live transition.
        """
        flushed = 0
        while not conn.closed:
            if conn.buffer.empty():
                conn.is_buffering = False
                break
            event = conn.buffer.get_nowait()
            ok = await self.send_event_dedup(conn, event)
            if not ok:
                self.unsubscribe(conn)
                break
            if event.get("type") == "ball":
                flushed += 1
        return flushed

    async def broadcast_local(self, match_id: str, event: dict[str, Any]) -> None:
        """Deliver an event to all locally connected sockets for `match_id`."""
        group = list(self._connections.get(match_id, ()))
        if not group:
            return

        dead: list[BufferedConnection] = []
        for conn in group:
            if conn.closed:
                dead.append(conn)
                continue
            if conn.is_buffering:
                # Never skip or reorder live events arriving during DB replay!
                conn.buffer.put_nowait(event)
            else:
                ok = await self.send_event_dedup(conn, event)
                if not ok:
                    dead.append(conn)

        for conn in dead:
            self.unsubscribe(conn)

    def connection_count(self, match_id: str | None = None) -> int:
        if match_id is not None:
            return len(self._connections.get(match_id, ()))
        return sum(len(v) for v in self._connections.values())


ws_manager = ConnectionManager()
