import asyncio
import logging
import uuid

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.redis import redis_manager
from app.models.match import Match, MatchStatus
from app.services.match_service import ensure_seed_matches, reset_match_cycle, simulate_single_ball

logger = logging.getLogger(__name__)

LOCK_TTL_SECONDS = 25

# Atomic compare-and-extend and compare-and-delete Lua scripts
EXTEND_LOCK_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('EXPIRE', KEYS[1], tonumber(ARGV[2]))
end
return 0
"""

RELEASE_LOCK_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"""


class DemoSimulator:
    """
    Continuous, leader-elected cricket match simulator for matchId='demo'.
    Uses a Redis distributed lock so multiple FastAPI or worker instances
    cannot independently generate duplicate demo deliveries.
    """

    def __init__(self, match_id: str | None = None, interval_seconds: float | None = None) -> None:
        self.match_id = match_id or settings.DEMO_MATCH_ID
        self.interval_seconds = interval_seconds or settings.SIMULATOR_INTERVAL_SECONDS
        self.lock_key = settings.simulator_lock_key(self.match_id)
        self.token = uuid.uuid4().hex
        self._has_lock = False

    async def _acquire_or_renew_lock(self) -> bool:
        client = await redis_manager.connect()
        if not self._has_lock:
            acquired = await client.set(self.lock_key, self.token, nx=True, ex=LOCK_TTL_SECONDS)
            self._has_lock = bool(acquired)
            if self._has_lock:
                logger.info("Acquired simulator leader lock for match '%s'", self.match_id)
            return self._has_lock

        renewed = await client.eval(EXTEND_LOCK_LUA, 1, self.lock_key, self.token, str(LOCK_TTL_SECONDS))
        if int(renewed or 0) == 1:
            return True

        self._has_lock = False
        logger.warning("Lost simulator leader lock for match '%s'", self.match_id)
        return False

    async def _release_lock(self) -> None:
        if not self._has_lock:
            return
        try:
            client = await redis_manager.connect()
            await client.eval(RELEASE_LOCK_LUA, 1, self.lock_key, self.token)
        except Exception:
            pass
        finally:
            self._has_lock = False

    async def _sleep_with_lock_renewal(
        self,
        total_seconds: float,
        stop_event: asyncio.Event | None = None,
    ) -> None:
        """Sleep across a restart pause in small steps while keeping the leader lock alive."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + max(0.0, total_seconds)
        while stop_event is None or not stop_event.is_set():
            remaining = deadline - loop.time()
            if remaining <= 0:
                return
            await asyncio.sleep(min(2.0, remaining))
            if not await self._acquire_or_renew_lock():
                return

    async def run(self, stop_event: asyncio.Event | None = None) -> None:
        logger.info(
            "Starting DemoSimulator for match='%s' interval=%.2fs (fixed monotonic cadence)",
            self.match_id,
            self.interval_seconds,
        )
        # Ensure seed data exists before simulation begins
        async with AsyncSessionLocal() as db:
            await ensure_seed_matches(db)

        loop = asyncio.get_running_loop()
        next_tick = loop.time()
        last_ball_ts: float | None = None

        try:
            while stop_event is None or not stop_event.is_set():
                try:
                    is_leader = await self._acquire_or_renew_lock()
                    if not is_leader:
                        await asyncio.sleep(1.0)
                        next_tick = loop.time()
                        continue

                    async with AsyncSessionLocal() as db:
                        match = (
                            await db.execute(select(Match).where(Match.id == self.match_id))
                        ).scalar_one_or_none()
                        if match is None:
                            await ensure_seed_matches(db)
                            await asyncio.sleep(1.0)
                            next_tick = loop.time()
                            continue

                        if not match.is_auto_simulated:
                            await asyncio.sleep(1.0)
                            next_tick = loop.time()
                            continue

                        if match.status == MatchStatus.COMPLETED:
                            logger.info(
                                "Match '%s' completed (%s). Restarting fresh cycle in %.0fs...",
                                self.match_id,
                                match.result_text,
                                settings.DEMO_AUTO_RESTART_SECONDS,
                            )
                            await self._sleep_with_lock_renewal(
                                settings.DEMO_AUTO_RESTART_SECONDS,
                                stop_event,
                            )
                            if (stop_event is None or not stop_event.is_set()) and await self._acquire_or_renew_lock():
                                await reset_match_cycle(db, self.match_id, publish=True)
                            next_tick = loop.time() + self.interval_seconds
                            last_ball_ts = None
                            continue

                        ball = await simulate_single_ball(
                            db,
                            self.match_id,
                            publish=True,
                            enqueue_commentary=True,
                        )
                        now = loop.time()
                        dt = now - last_ball_ts if last_ball_ts is not None else 0.0
                        last_ball_ts = now
                        logger.info(
                            "Ball emitted %s seq=%s over=%s %s (%s/%s) dt=%.2fs",
                            self.match_id,
                            ball.seq,
                            ball.over_label,
                            ball.short_label,
                            ball.team_runs_after,
                            ball.team_wickets_after,
                            dt,
                        )
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.exception("Simulator tick error: %s", exc)
                    await asyncio.sleep(1.0)
                    next_tick = loop.time() + self.interval_seconds
                    continue

                # Drift-free fixed-rate schedule: subtract DB/Redis execution time
                next_tick += self.interval_seconds
                sleep_for = next_tick - loop.time()
                if sleep_for < -self.interval_seconds:
                    # Resync cleanly if process stalled (avoid rapid catch-up bursts)
                    next_tick = loop.time() + self.interval_seconds
                    sleep_for = self.interval_seconds
                if sleep_for > 0:
                    await asyncio.sleep(sleep_for)
        finally:
            await self._release_lock()
            logger.info("DemoSimulator stopped for match '%s'", self.match_id)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    await redis_manager.connect()
    simulator = DemoSimulator()
    try:
        await simulator.run()
    finally:
        await redis_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
