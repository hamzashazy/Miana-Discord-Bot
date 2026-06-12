import os
from openai import AsyncOpenAI

from app.transcription.provider import (
    TranscriptionProvider,
    TranscriptionOptions,
    TranscriptResult,
    TranscriptSegment,
    TranscriptWord,
)

# Map language hint values to Whisper language codes
LANGUAGE_MAP = {
    "auto": None,
    "english": "en",
    "urdu": "ur",
    "mixed": None,  # Let Whisper auto-detect for mixed
}

# Prompt to improve Urdu/English mixed transcription accuracy
MIXED_LANGUAGE_PROMPT = (
    "This meeting may contain Urdu, English, or a mix of both languages. "
    "Please transcribe accurately, preserving the original language of each speaker. "
    "Common terms: bhai, yaar, theek hai, karo, woh, hai, nahi, haan."
)


class OpenAIWhisperProvider(TranscriptionProvider):
    def __init__(self, api_key: str):
        # Pin to the real OpenAI API. We must pass base_url explicitly to override any
        # OPENAI_BASE_URL set in the environment (e.g. pointing at a local LLM gateway),
        # otherwise audio transcription requests go to a provider that doesn't support Whisper.
        self.client = AsyncOpenAI(api_key=api_key, base_url="https://api.openai.com/v1")

    async def transcribe(self, audio_path: str, options: TranscriptionOptions) -> TranscriptResult:
        language_code = None
        if options.language_hint and options.language_hint in LANGUAGE_MAP:
            language_code = LANGUAGE_MAP[options.language_hint]

        prompt = options.prompt or MIXED_LANGUAGE_PROMPT

        with open(audio_path, "rb") as audio_file:
            kwargs: dict = {
                "model": "whisper-1",
                "file": audio_file,
                "response_format": "verbose_json",
                "timestamp_granularities": ["segment", "word"],
                "prompt": prompt,
            }
            if language_code:
                kwargs["language"] = language_code

            response = await self.client.audio.transcriptions.create(**kwargs)

        segments: list[TranscriptSegment] = []

        # In verbose_json, word-level timestamps are returned at the top level
        # (response.words), not nested per-segment. Map words into the segment
        # whose [start, end] window they fall in.
        all_words = getattr(response, "words", None) or []

        for seg in (response.segments or []):
            words = [
                TranscriptWord(word=w.word.strip(), start=w.start, end=w.end)
                for w in all_words
                if getattr(w, "start", None) is not None
                and seg.start <= w.start < seg.end
            ]
            segments.append(
                TranscriptSegment(
                    start=seg.start,
                    end=seg.end,
                    text=seg.text.strip(),
                    language=response.language or "unknown",
                    words=words,
                    confidence=getattr(seg, "avg_logprob", 0.0),
                )
            )

        return TranscriptResult(
            segments=segments,
            detected_language=response.language or "unknown",
            raw_text=response.text or "",
        )
