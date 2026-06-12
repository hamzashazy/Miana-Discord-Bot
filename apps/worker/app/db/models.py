import uuid
from datetime import datetime

from sqlalchemy import Column, ForeignKey, Numeric, String, Text, TIMESTAMP, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


def new_uuid() -> str:
    return str(uuid.uuid4())


class RecordingSession(Base):
    __tablename__ = "recording_sessions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=new_uuid)
    guild_id = Column(String, nullable=False)
    voice_channel_id = Column(String, nullable=False)
    text_channel_id = Column(String, nullable=False)
    started_by_user_id = Column(String, nullable=False)
    status = Column(String, nullable=False, default="recording")
    language_mode = Column(String, default="auto")
    summary_style = Column(String, default="detailed")
    started_at = Column(TIMESTAMP, nullable=True)
    ended_at = Column(TIMESTAMP, nullable=True)
    audio_path = Column(Text, nullable=True)
    transcript_path = Column(Text, nullable=True)
    summary_path = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now())

    participants = relationship("RecordingParticipant", back_populates="session", cascade="all, delete-orphan")
    segments = relationship("TranscriptSegment", back_populates="session", cascade="all, delete-orphan")
    action_items = relationship("ActionItem", back_populates="session", cascade="all, delete-orphan")


class RecordingParticipant(Base):
    __tablename__ = "recording_participants"

    id = Column(UUID(as_uuid=False), primary_key=True, default=new_uuid)
    session_id = Column(UUID(as_uuid=False), ForeignKey("recording_sessions.id"), nullable=False)
    discord_user_id = Column(String, nullable=False)
    display_name = Column(String, nullable=False)
    joined_at = Column(TIMESTAMP, nullable=True)
    left_at = Column(TIMESTAMP, nullable=True)

    session = relationship("RecordingSession", back_populates="participants")


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"

    id = Column(UUID(as_uuid=False), primary_key=True, default=new_uuid)
    session_id = Column(UUID(as_uuid=False), ForeignKey("recording_sessions.id"), nullable=False)
    speaker_user_id = Column(String, nullable=True)
    speaker_name = Column(String, nullable=False)
    start_seconds = Column(Numeric, nullable=False)
    end_seconds = Column(Numeric, nullable=False)
    language = Column(String, nullable=True)
    raw_text = Column(Text, nullable=False)
    clean_text = Column(Text, nullable=True)
    confidence = Column(Numeric, nullable=True)

    session = relationship("RecordingSession", back_populates="segments")


class ActionItem(Base):
    __tablename__ = "action_items"

    id = Column(UUID(as_uuid=False), primary_key=True, default=new_uuid)
    session_id = Column(UUID(as_uuid=False), ForeignKey("recording_sessions.id"), nullable=False)
    task = Column(Text, nullable=False)
    owner = Column(String, nullable=True)
    deadline = Column(String, nullable=True)
    context = Column(Text, nullable=True)
    status = Column(String, default="open")

    session = relationship("RecordingSession", back_populates="action_items")
