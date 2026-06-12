"""
Placeholder for local Whisper transcription.

To use faster-whisper locally, install:
  pip install faster-whisper

Then replace this implementation.
"""
from app.transcription.provider import (
    TranscriptionProvider,
    TranscriptionOptions,
    TranscriptResult,
)


class LocalWhisperProvider(TranscriptionProvider):
    async def transcribe(self, audio_path: str, options: TranscriptionOptions) -> TranscriptResult:
        raise NotImplementedError(
            "Local Whisper is not yet configured. "
            "Install faster-whisper and implement this provider."
        )
