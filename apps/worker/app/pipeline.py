"""
Main transcription + summarization pipeline.

Flow:
  1. For each per-user audio file:
     a. Normalize with FFmpeg (16kHz mono WAV)
     b. Split into chunks
     c. Transcribe each chunk via OpenAI Whisper
     d. Merge chunk transcripts, offset timestamps
  2. Merge all speaker transcripts, sort by timestamp
  3. Build labeled transcript text
  4. Summarize with GPT-4o-mini
  5. Save .md, .txt, .json outputs
  6. Persist to PostgreSQL
  7. Enqueue result back to Discord bot
"""

import asyncio
import os
import shutil
from datetime import datetime, timezone
from typing import List

from bullmq import Queue
from sqlalchemy.ext.asyncio import AsyncSession

from app.audio.chunker import split_into_chunks
from app.audio.normalizer import normalize_audio
from app.config import settings
from app.db.database import AsyncSessionLocal
from app.db.models import (
    ActionItem,
    RecordingParticipant,
    RecordingSession,
    TranscriptSegment,
)
from app.output.formatter import save_outputs
from app.summarization.openai_gpt import OpenAIGPTProvider
from app.transcription.openai_whisper import OpenAIWhisperProvider
from app.transcription.provider import TranscriptionOptions


def _naive_utc(dt: datetime) -> datetime:
    """Convert a datetime to naive UTC (the DB columns are TIMESTAMP WITHOUT TIME ZONE)."""
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def run_pipeline(job_data: dict) -> None:
    session_id: str = job_data["session_id"]
    audio_files: list = job_data["audio_files"]
    language_mode: str = job_data.get("language_mode", "auto")
    summary_style: str = job_data.get("summary_style", "detailed")
    text_channel_id: str = job_data["text_channel_id"]

    transcription_provider = OpenAIWhisperProvider(api_key=settings.openai_api_key)
    summarization_provider = OpenAIGPTProvider(api_key=settings.openai_api_key)

    session_dir = os.path.join(settings.audio_storage_path, session_id)
    chunks_dir = os.path.join(session_dir, "chunks")

    # All timestamped transcript lines across all speakers
    all_transcript_lines: List[dict] = []
    participants: List[str] = []

    async with AsyncSessionLocal() as db:
        # Make re-processing idempotent: remove any prior run for this session id
        # (cascades to participants, segments, and action items).
        existing = await db.get(RecordingSession, session_id)
        if existing is not None:
            await db.delete(existing)
            await db.commit()

        # Create DB session record
        db_session = RecordingSession(
            id=session_id,
            guild_id=job_data["guild_id"],
            voice_channel_id=job_data.get("voice_channel_id", "unknown"),
            text_channel_id=text_channel_id,
            started_by_user_id=job_data.get("started_by_user_id", "unknown"),
            status="processing",
            language_mode=language_mode,
            summary_style=summary_style,
            started_at=_naive_utc(datetime.fromisoformat(job_data["started_at"])) if "started_at" in job_data else _now_utc(),
            audio_path=session_dir,
        )
        db.add(db_session)
        await db.commit()

        try:
            for audio_file in audio_files:
                user_id: str = audio_file["user_id"]
                display_name: str = audio_file["display_name"]
                raw_path: str = audio_file["file_path"]

                if not os.path.exists(raw_path):
                    print(f"[pipeline] Warning: audio file not found for {display_name}: {raw_path}")
                    continue

                participants.append(display_name)

                # Persist participant
                db.add(RecordingParticipant(
                    session_id=session_id,
                    discord_user_id=user_id,
                    display_name=display_name,
                    joined_at=db_session.started_at,
                ))

                # Normalize
                norm_path = raw_path.replace(".wav", "_norm.wav")
                await normalize_audio(raw_path, norm_path)

                # Chunk
                user_chunks_dir = os.path.join(chunks_dir, user_id)
                chunks = await split_into_chunks(norm_path, user_chunks_dir)

                options = TranscriptionOptions(language_hint=language_mode)

                for chunk in chunks:
                    result = await transcription_provider.transcribe(chunk.file_path, options)

                    for seg in result.segments:
                        # Offset chunk start time
                        abs_start = chunk.start_seconds + seg.start
                        abs_end = chunk.start_seconds + seg.end

                        all_transcript_lines.append({
                            "speaker": display_name,
                            "speaker_user_id": user_id,
                            "start_seconds": abs_start,
                            "end_seconds": abs_end,
                            "text": seg.text,
                            "language": result.detected_language,
                            "confidence": seg.confidence,
                        })

                        db.add(TranscriptSegment(
                            session_id=session_id,
                            speaker_user_id=user_id,
                            speaker_name=display_name,
                            start_seconds=abs_start,
                            end_seconds=abs_end,
                            language=result.detected_language,
                            raw_text=seg.text,
                            confidence=seg.confidence,
                        ))

                await db.commit()

            # Sort all segments by start time
            all_transcript_lines.sort(key=lambda x: x["start_seconds"])

            # Build flat transcript string for GPT
            transcript_text = "\n".join(
                f"[{_fmt_ts(line['start_seconds'])}] {line['speaker']}: {line['text']}"
                for line in all_transcript_lines
            )

            # Summarize
            notes = await summarization_provider.summarize(
                transcript=transcript_text,
                summary_style=summary_style,
                language_hint=language_mode,
            )

            # Persist action items
            for item in notes.action_items:
                db.add(ActionItem(
                    session_id=session_id,
                    task=item.task,
                    owner=item.owner,
                    deadline=item.deadline,
                    context=item.context,
                ))

            # Save output files
            started_at_str = db_session.started_at.strftime("%Y-%m-%d %H:%M UTC") if db_session.started_at else "Unknown"
            outputs = await save_outputs(
                session_dir=session_dir,
                session_id=session_id,
                notes=notes,
                transcript_lines=all_transcript_lines,
                started_at=started_at_str,
                participants=participants,
            )

            # Update DB session to completed
            db_session.status = "completed"
            db_session.ended_at = _now_utc()
            db_session.transcript_path = outputs["md"]
            db_session.summary_path = outputs["md"]
            await db.commit()

            # Enqueue result for the Discord bot to post
            results_queue = Queue("transcription-results", {"connection": settings.redis_url})
            await results_queue.add(
                "result",
                {
                    "session_id": session_id,
                    "text_channel_id": text_channel_id,
                    "notes_markdown": outputs["markdown"],
                    "attachment_paths": {
                        "md": outputs["md"],
                        "txt": outputs["txt"],
                        "json": outputs["json"],
                    },
                    "error": None,
                },
            )

        except Exception as exc:
            db_session.status = "failed"
            await db.commit()

            # Notify Discord of failure
            results_queue = Queue("transcription-results", {"connection": settings.redis_url})
            await results_queue.add(
                "result",
                {
                    "session_id": session_id,
                    "text_channel_id": text_channel_id,
                    "notes_markdown": "",
                    "attachment_paths": {},
                    "error": str(exc),
                },
            )
            raise


def _fmt_ts(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"
