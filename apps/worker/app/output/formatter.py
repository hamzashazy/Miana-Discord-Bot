import json
import os
from dataclasses import asdict
from datetime import datetime
from typing import List

from app.summarization.provider import MeetingNotes


def format_timestamp(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def build_markdown(
    session_id: str,
    notes: MeetingNotes,
    transcript_lines: List[dict],
    started_at: str,
    participants: List[str],
) -> str:
    lines = []
    lines.append(f"# Meeting Notes")
    lines.append(f"")
    lines.append(f"**Session ID:** `{session_id}`  ")
    lines.append(f"**Date:** {started_at}  ")
    lines.append(f"**Participants:** {', '.join(participants)}  ")
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")

    lines.append(f"## Summary")
    lines.append(f"")
    lines.append(notes.summary)
    lines.append(f"")

    if notes.key_decisions:
        lines.append(f"## Key Decisions")
        lines.append(f"")
        for d in notes.key_decisions:
            lines.append(f"- {d}")
        lines.append(f"")

    if notes.action_items:
        lines.append(f"## Action Items")
        lines.append(f"")
        lines.append(f"| Task | Owner | Deadline | Context |")
        lines.append(f"|------|-------|----------|---------|")
        for item in notes.action_items:
            task = item.task.replace("|", "\\|")
            owner = (item.owner or "—").replace("|", "\\|")
            deadline = (item.deadline or "—").replace("|", "\\|")
            context = (item.context or "—").replace("|", "\\|")
            lines.append(f"| {task} | {owner} | {deadline} | {context} |")
        lines.append(f"")

    if notes.discussion_points:
        lines.append(f"## Important Discussion Points")
        lines.append(f"")
        for p in notes.discussion_points:
            lines.append(f"- {p}")
        lines.append(f"")

    if notes.risks_blockers:
        lines.append(f"## Risks / Blockers")
        lines.append(f"")
        for r in notes.risks_blockers:
            lines.append(f"- {r}")
        lines.append(f"")

    lines.append(f"## Full Transcript")
    lines.append(f"")
    for line in transcript_lines:
        speaker = line.get("speaker", "Unknown")
        ts = format_timestamp(line.get("start_seconds", 0))
        text = line.get("text", "")
        lines.append(f"**[{ts}] {speaker}:** {text}")
    lines.append(f"")

    return "\n".join(lines)


def build_plain_text(
    session_id: str,
    notes: MeetingNotes,
    transcript_lines: List[dict],
    started_at: str,
    participants: List[str],
) -> str:
    lines = []
    lines.append("MEETING NOTES")
    lines.append("=" * 60)
    lines.append(f"Session ID: {session_id}")
    lines.append(f"Date: {started_at}")
    lines.append(f"Participants: {', '.join(participants)}")
    lines.append("")
    lines.append("SUMMARY")
    lines.append("-" * 40)
    lines.append(notes.summary)
    lines.append("")

    if notes.key_decisions:
        lines.append("KEY DECISIONS")
        lines.append("-" * 40)
        for d in notes.key_decisions:
            lines.append(f"  * {d}")
        lines.append("")

    if notes.action_items:
        lines.append("ACTION ITEMS")
        lines.append("-" * 40)
        for item in notes.action_items:
            lines.append(f"  Task:     {item.task}")
            lines.append(f"  Owner:    {item.owner or 'N/A'}")
            lines.append(f"  Deadline: {item.deadline or 'N/A'}")
            lines.append(f"  Context:  {item.context or 'N/A'}")
            lines.append("")

    if notes.risks_blockers:
        lines.append("RISKS / BLOCKERS")
        lines.append("-" * 40)
        for r in notes.risks_blockers:
            lines.append(f"  * {r}")
        lines.append("")

    lines.append("FULL TRANSCRIPT")
    lines.append("-" * 40)
    for line in transcript_lines:
        speaker = line.get("speaker", "Unknown")
        ts = format_timestamp(line.get("start_seconds", 0))
        text = line.get("text", "")
        lines.append(f"[{ts}] {speaker}: {text}")

    return "\n".join(lines)


def build_json(
    session_id: str,
    notes: MeetingNotes,
    transcript_lines: List[dict],
    started_at: str,
    participants: List[str],
) -> str:
    data = {
        "session_id": session_id,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "started_at": started_at,
        "participants": participants,
        "summary": notes.summary,
        "key_decisions": notes.key_decisions,
        "action_items": [
            {
                "task": item.task,
                "owner": item.owner,
                "deadline": item.deadline,
                "context": item.context,
            }
            for item in notes.action_items
        ],
        "discussion_points": notes.discussion_points,
        "risks_blockers": notes.risks_blockers,
        "clean_transcript": notes.clean_transcript,
        "full_transcript": transcript_lines,
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


async def save_outputs(
    session_dir: str,
    session_id: str,
    notes: MeetingNotes,
    transcript_lines: List[dict],
    started_at: str,
    participants: List[str],
) -> dict:
    os.makedirs(session_dir, exist_ok=True)

    md_content = build_markdown(session_id, notes, transcript_lines, started_at, participants)
    txt_content = build_plain_text(session_id, notes, transcript_lines, started_at, participants)
    json_content = build_json(session_id, notes, transcript_lines, started_at, participants)

    md_path = os.path.join(session_dir, "meeting_notes.md")
    txt_path = os.path.join(session_dir, "meeting_notes.txt")
    json_path = os.path.join(session_dir, "meeting_notes.json")

    for path, content in [(md_path, md_content), (txt_path, txt_content), (json_path, json_content)]:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    return {"md": md_path, "txt": txt_path, "json": json_path, "markdown": md_content}
