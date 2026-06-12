import os
import shutil
from typing import List

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.database import get_db
from app.db.models import RecordingSession, ActionItem, TranscriptSegment, RecordingParticipant

router = APIRouter(prefix="/sessions")


def verify_secret(x_internal_secret: str = Header(...)):
    if x_internal_secret != settings.internal_api_secret:
        raise HTTPException(status_code=403, detail="Forbidden")


class SessionSummaryResponse(BaseModel):
    id: str
    status: str
    guild_id: str
    started_at: str | None
    ended_at: str | None
    language_mode: str
    summary_style: str
    participant_count: int
    transcript_path: str | None
    summary_path: str | None


@router.get("/{session_id}/summary", response_model=SessionSummaryResponse)
async def get_session_summary(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_secret),
):
    result = await db.execute(select(RecordingSession).where(RecordingSession.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    participants_result = await db.execute(
        select(RecordingParticipant).where(RecordingParticipant.session_id == session_id)
    )
    participants = participants_result.scalars().all()

    return SessionSummaryResponse(
        id=session.id,
        status=session.status,
        guild_id=session.guild_id,
        started_at=session.started_at.isoformat() if session.started_at else None,
        ended_at=session.ended_at.isoformat() if session.ended_at else None,
        language_mode=session.language_mode,
        summary_style=session.summary_style,
        participant_count=len(participants),
        transcript_path=session.transcript_path,
        summary_path=session.summary_path,
    )


@router.delete("/{session_id}")
async def delete_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_secret),
):
    result = await db.execute(select(RecordingSession).where(RecordingSession.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Delete audio/output files from disk
    session_dir = os.path.join(settings.audio_storage_path, session_id)
    if os.path.exists(session_dir):
        shutil.rmtree(session_dir)

    # Cascade delete from DB
    await db.execute(delete(ActionItem).where(ActionItem.session_id == session_id))
    await db.execute(delete(TranscriptSegment).where(TranscriptSegment.session_id == session_id))
    await db.execute(delete(RecordingParticipant).where(RecordingParticipant.session_id == session_id))
    await db.execute(delete(RecordingSession).where(RecordingSession.id == session_id))
    await db.commit()

    return {"deleted": True, "session_id": session_id}


@router.get("/")
async def list_sessions(
    guild_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_secret),
):
    query = select(RecordingSession).order_by(RecordingSession.created_at.desc()).limit(50)
    if guild_id:
        query = query.where(RecordingSession.guild_id == guild_id)

    result = await db.execute(query)
    sessions = result.scalars().all()

    return [
        {
            "id": s.id,
            "status": s.status,
            "guild_id": s.guild_id,
            "started_at": s.started_at.isoformat() if s.started_at else None,
            "language_mode": s.language_mode,
        }
        for s in sessions
    ]
