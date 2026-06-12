from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.models import RecordingSession, TranscriptSegment
from app.routes.sessions import verify_secret

router = APIRouter(prefix="/transcripts")


@router.get("/{session_id}/segments")
async def get_transcript_segments(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_secret),
):
    result = await db.execute(
        select(TranscriptSegment)
        .where(TranscriptSegment.session_id == session_id)
        .order_by(TranscriptSegment.start_seconds)
    )
    segments = result.scalars().all()

    return [
        {
            "id": s.id,
            "speaker_name": s.speaker_name,
            "speaker_user_id": s.speaker_user_id,
            "start_seconds": float(s.start_seconds),
            "end_seconds": float(s.end_seconds),
            "raw_text": s.raw_text,
            "clean_text": s.clean_text,
            "language": s.language,
            "confidence": float(s.confidence) if s.confidence else None,
        }
        for s in segments
    ]


@router.get("/{session_id}/download/{format}")
async def download_transcript(
    session_id: str,
    format: str,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_secret),
):
    if format not in ("md", "txt", "json"):
        raise HTTPException(status_code=400, detail="Format must be md, txt, or json")

    result = await db.execute(select(RecordingSession).where(RecordingSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session or not session.transcript_path:
        raise HTTPException(status_code=404, detail="Transcript not found")

    import os
    session_dir = os.path.dirname(session.transcript_path)
    file_path = os.path.join(session_dir, f"meeting_notes.{format}")

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"File {format} not found")

    media_types = {"md": "text/markdown", "txt": "text/plain", "json": "application/json"}
    return FileResponse(file_path, media_type=media_types[format], filename=f"meeting_{session_id}.{format}")
