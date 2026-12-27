import asyncio
import json
import logging

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.redis import redis_manager
from app.models.commentary import Commentary
from app.services.ai_service import ai_service

logger = logging.getLogger(__name__)


async def process_commentary_job(job: dict) -> None:
    """
    Generate one line of AI commentary (with fallback) strictly from delivery data,
    persist it to PostgreSQL, and publish a `type=commentary` update via Redis Pub/Sub.
    """
    ball_id = int(job["ball_id"])
    match_id = str(job["match_id"])
    seq = int(job["seq"])

    text, source = await ai_service.generate_ball_commentary(job)

    async with AsyncSessionLocal() as db:
        existing = (
            await db.execute(select(Commentary).where(Commentary.ball_id == ball_id))
        ).scalar_one_or_none()
        if existing is not None:
            return

        commentary = Commentary(
            ball_id=ball_id,
            match_id=match_id,
            seq=seq,
            text=text,
            source=source,
        )
        db.add(commentary)
        await db.commit()

    await redis_manager.publish_event(
        match_id,
        {
            "type": "commentary",
            "match_id": match_id,
            "ball_id": ball_id,
            "seq": seq,
            "text": text,
            "source": source,
        },
    )
    logger.debug("Commentary published for %s seq=%s (%s)", match_id, seq, source)


async def run_commentary_worker(stop_event: asyncio.Event | None = None) -> None:
    logger.info("Starting CommentaryWorker on queue '%s'", settings.REDIS_COMMENTARY_QUEUE)
    while stop_event is None or not stop_event.is_set():
        try:
            client = await redis_manager.connect()
            item = await client.blpop(settings.REDIS_COMMENTARY_QUEUE, timeout=2)
            if item is None:
                continue
            _, raw_payload = item
            job = json.loads(raw_payload)
            await process_commentary_job(job)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("CommentaryWorker error: %s", exc)
            await asyncio.sleep(1.0)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    await redis_manager.connect()
    try:
        await run_commentary_worker()
    finally:
        await redis_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
