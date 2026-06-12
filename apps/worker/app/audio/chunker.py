import asyncio
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import List

from app.audio.normalizer import get_audio_duration

CHUNK_DURATION = 45  # seconds


@dataclass
class AudioChunk:
    index: int
    file_path: str
    start_seconds: float
    end_seconds: float


async def split_into_chunks(audio_path: str, output_dir: str, chunk_duration: int = CHUNK_DURATION) -> List[AudioChunk]:
    """Split a WAV file into fixed-duration chunks."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found in PATH")

    total_duration = await get_audio_duration(audio_path)
    chunks: List[AudioChunk] = []
    start = 0.0
    idx = 0

    os.makedirs(output_dir, exist_ok=True)

    while start < total_duration:
        end = min(start + chunk_duration, total_duration)
        chunk_path = os.path.join(output_dir, f"chunk_{idx:04d}.wav")

        cmd = [
            ffmpeg,
            "-y",
            "-i", audio_path,
            "-ss", str(start),
            "-t", str(end - start),
            "-c", "copy",
            chunk_path,
        ]

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()

        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg chunking failed at chunk {idx}: {stderr.decode()}")

        chunks.append(AudioChunk(index=idx, file_path=chunk_path, start_seconds=start, end_seconds=end))
        start = end
        idx += 1

    return chunks
