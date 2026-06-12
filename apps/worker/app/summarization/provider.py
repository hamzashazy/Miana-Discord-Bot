from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ActionItemNote:
    task: str
    owner: Optional[str] = None
    deadline: Optional[str] = None
    context: Optional[str] = None


@dataclass
class MeetingNotes:
    summary: str
    key_decisions: List[str] = field(default_factory=list)
    action_items: List[ActionItemNote] = field(default_factory=list)
    discussion_points: List[str] = field(default_factory=list)
    risks_blockers: List[str] = field(default_factory=list)
    clean_transcript: str = ""


class SummarizationProvider(ABC):
    @abstractmethod
    async def summarize(
        self,
        transcript: str,
        summary_style: str,
        language_hint: str,
    ) -> MeetingNotes:
        """Produce structured meeting notes from a transcript."""
        ...
