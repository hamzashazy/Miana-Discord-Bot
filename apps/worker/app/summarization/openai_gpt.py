import json
from openai import AsyncOpenAI

from app.summarization.provider import SummarizationProvider, MeetingNotes, ActionItemNote

SYSTEM_PROMPT = """You are a professional meeting assistant specialized in Urdu-English bilingual meetings.
Your job is to produce clean, structured meeting notes from transcripts that may contain Urdu, English, or a mix of both.

Rules:
- Preserve original language in quotes and speaker attributions
- Do NOT translate Urdu to English unless making a summary
- Preserve names, deadlines, and specific task descriptions exactly
- Remove filler words (um, uh, like, you know, acha, woh matlab)
- Fix obvious repetitions
- Do not over-polish or change meaning
- Generate the English summary even if transcript is Urdu/mixed
- Extract concrete action items with owner names when mentioned

Respond ONLY with valid JSON matching the schema provided. No markdown, no extra text."""

SUMMARY_STYLE_INSTRUCTIONS = {
    "short": "Keep the summary to 2-3 sentences maximum. Focus only on the key outcome.",
    "detailed": "Provide a comprehensive paragraph summary covering all major topics discussed.",
    "executive": "Write a crisp executive summary: key decisions, outcomes, and next steps in 3-5 bullet points.",
}

OUTPUT_SCHEMA = {
    "summary": "string — meeting summary in English",
    "key_decisions": ["array of strings"],
    "action_items": [
        {
            "task": "string",
            "owner": "string or null",
            "deadline": "string or null",
            "context": "string or null",
        }
    ],
    "discussion_points": ["array of strings"],
    "risks_blockers": ["array of strings"],
    "clean_transcript": "string — full transcript with filler words removed",
}


class OpenAIGPTProvider(SummarizationProvider):
    def __init__(self, api_key: str):
        # Pin to the real OpenAI API, overriding any OPENAI_BASE_URL in the environment.
        self.client = AsyncOpenAI(api_key=api_key, base_url="https://api.openai.com/v1")

    async def summarize(
        self,
        transcript: str,
        summary_style: str,
        language_hint: str,
    ) -> MeetingNotes:
        style_instruction = SUMMARY_STYLE_INSTRUCTIONS.get(summary_style, SUMMARY_STYLE_INSTRUCTIONS["detailed"])

        user_prompt = f"""Here is the meeting transcript:

---
{transcript}
---

{style_instruction}

Language context: {language_hint}

Respond with a JSON object matching this schema:
{json.dumps(OUTPUT_SCHEMA, indent=2)}"""

        response = await self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=4096,
        )

        raw = response.choices[0].message.content or "{}"
        data = json.loads(raw)

        action_items = [
            ActionItemNote(
                task=item.get("task", ""),
                owner=item.get("owner"),
                deadline=item.get("deadline"),
                context=item.get("context"),
            )
            for item in data.get("action_items", [])
        ]

        return MeetingNotes(
            summary=data.get("summary", ""),
            key_decisions=data.get("key_decisions", []),
            action_items=action_items,
            discussion_points=data.get("discussion_points", []),
            risks_blockers=data.get("risks_blockers", []),
            clean_transcript=data.get("clean_transcript", transcript),
        )
