"""
BullMQ worker: consumes transcription jobs from Redis and runs the pipeline.
"""
import asyncio
import logging
import signal
import sys

from bullmq import Worker

from app.cleanup import run_cleanup_loop
from app.config import settings
from app.db.database import init_db
from app.pipeline import run_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("worker")

JOB_QUEUE_NAME = "transcription-jobs"


async def process_job(job, job_token):
    logger.info(f"Processing job {job.id} for session {job.data.get('session_id')}")
    await run_pipeline(job.data)
    logger.info(f"Completed job {job.id}")


async def amain() -> None:
    logger.info("Initializing database schema...")
    await init_db()

    logger.info(f"Starting worker, listening on queue: {JOB_QUEUE_NAME}")

    # Run audio cleanup in background
    asyncio.create_task(run_cleanup_loop(interval_hours=1.0))

    worker = Worker(
        JOB_QUEUE_NAME,
        process_job,
        {
            "connection": settings.redis_url,
            "concurrency": 2,
        },
    )

    stop_event = asyncio.Event()

    def handle_signal(sig, frame):
        logger.info(f"Received signal {sig}, shutting down gracefully...")
        stop_event.set()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    await stop_event.wait()
    await worker.close()
    logger.info("Worker stopped.")


def main() -> None:
    asyncio.run(amain())


if __name__ == "__main__":
    main()
