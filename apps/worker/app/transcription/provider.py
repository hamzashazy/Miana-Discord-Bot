from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class TranscriptionOptions:
    language_hint: Optional[str] = None  # None = auto-detect
    prompt: Optional[str] = None         # Context hint for better accuracy


@dataclass
class TranscriptWord:
    word: str
    start: float
    end: float


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str
    language: str
    words: List[TranscriptWord] = field(default_factory=list)
    confidence: float = 1.0


@dataclass
class TranscriptResult:
    segments: List[TranscriptSegment]
    detected_language: str
    raw_text: str


class TranscriptionProvider(ABC):
    @abstractmethod
    async def transcribe(self, audio_path: str, options: TranscriptionOptions) -> TranscriptResult:
        """Transcribe an audio file and return timestamped segments."""
        ...
