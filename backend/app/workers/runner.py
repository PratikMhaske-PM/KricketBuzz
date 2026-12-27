"""Unified background worker running both the demo cricket simulator and async AI commentary worker."""

import asyncio
import logging
import signal

from app.core.redis import redis_manager
from app.workers.commentary_worker import run_commentary_worker
from app.workers.simulator import DemoSimulator

logger = logging.getLogger(__name__)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    stop_event = asyncio.Event()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            # Windows fallback
            pass

    await redis_manager.connect()
    simulator = DemoSimulator()

    logger.info("Krikbuzz Live background worker starting (simulator + commentary_worker)...")
    try:
        await asyncio.gather(
            simulator.run(stop_event),
            run_commentary_worker(stop_event),
        )
    except asyncio.CancelledError:
        pass
    finally:
        stop_event.set()
        await redis_manager.close()
        logger.info("Krikbuzz Live background worker stopped.")


if __name__ == "__main__":
    asyncio.run(main())
