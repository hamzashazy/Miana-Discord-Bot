"""
Audio file retention cleanup.
Deletes raw audio files older than AUDIO_RETENTION_HOURS.
Run periodically (e.g., as a cron or at worker startup).
"""
import asyncio
import logging
import os
import shutil
import time

from app.config import settings

logger = logging.getLogger("cleanup")


async def cleanup_old_audio() -> int:
    """Delete session audio directories older than the retention period. Returns count deleted."""
    storage_path = settings.audio_storage_path
    retention_seconds = settings.audio_retention_hours * 3600
    now = time.time()
    deleted = 0

    if not os.path.exists(storage_path):
        return 0

    for entry in os.scandir(storage_path):
        if not entry.is_dir():
            continue
        # Skip directories modified recently
        mtime = entry.stat().st_mtime
        age = now - mtime
        if age > retention_seconds:
            # Only delete raw .wav files and chunk dirs, preserve .md/.txt/.json outputs
            session_dir = entry.path
            for item in os.scandir(session_dir):
                if item.is_file() and item.name.endswith(".wav"):
                    os.remove(item.path)
                    logger.info(f"Deleted audio: {item.path}")
                    deleted += 1
                elif item.is_dir() and item.name == "chunks":
                    shutil.rmtree(item.path)
                    logger.info(f"Deleted chunks dir: {item.path}")
                    deleted += 1

    return deleted


async def run_cleanup_loop(interval_hours: float = 1.0) -> None:
    """Run cleanup in an infinite loop every interval_hours hours."""
    while True:
        try:
            count = await cleanup_old_audio()
            if count > 0:
                logger.info(f"Cleanup: removed {count} audio items")
        except Exception as exc:
            logger.error(f"Cleanup error: {exc}")
        await asyncio.sleep(interval_hours * 3600)
