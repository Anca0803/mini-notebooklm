"""Check that the LLM output matches the quiz format and save the results."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

OUTPUT_DIR = Path("output")


class OutputFormatError(Exception):
    """The LLM answer could not be turned into a valid quiz."""


def _normalise(text: str) -> str:
    """Lower-case, drop punctuation and collapse spaces, for quote matching."""
    text = text.lower().replace("’", "'").replace("‘", "'")
    return " ".join(re.sub(r"[^a-z0-9$%' ]+", " ", text).split())


def parse_json(raw: str) -> dict:
    """Parse the model's text as JSON, tolerating ```json fences."""
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise OutputFormatError(f"Output is not valid JSON ({exc.msg} at char {exc.pos}).") from exc
    if not isinstance(data, dict):
        raise OutputFormatError("Output JSON must be an object, not a list or value.")
    return data


def validate_quiz(data: dict, source_text: str, section_ids: set[str]) -> list[str]:
    """Return a list of format problems (empty list = valid).

    Also marks each question with "evidence_verified": True/False, by checking that
    the evidence quote really appears in the source (this is the grounding check).
    """
    problems = []
    questions = data.get("questions")
    if not isinstance(questions, list) or not questions:
        return ["'questions' must be a non-empty list."]
    if "not_covered" not in data:
        data["not_covered"] = []

    norm_source = _normalise(source_text)

    for i, q in enumerate(questions, start=1):
        tag = f"Question {i}"
        if not isinstance(q, dict):
            problems.append(f"{tag}: must be a JSON object.")
            continue
        for key in ("question", "options", "answer", "explanation", "source_section", "evidence_quote"):
            if key not in q or q[key] in ("", None):
                problems.append(f"{tag}: missing '{key}'.")
        opts = q.get("options")
        if not isinstance(opts, dict) or sorted(opts) != ["A", "B", "C", "D"]:
            problems.append(f"{tag}: 'options' must have exactly the keys A, B, C, D.")
        if q.get("answer") not in ("A", "B", "C", "D"):
            problems.append(f"{tag}: 'answer' must be one of A, B, C, D.")
        if q.get("source_section") and q["source_section"] not in section_ids:
            problems.append(f"{tag}: unknown source_section '{q['source_section']}'.")

        quote = _normalise(str(q.get("evidence_quote", "")))
        q["evidence_verified"] = bool(quote) and quote in norm_source
        q["id"] = i
    return problems


def to_markdown(data: dict, meta: dict) -> str:
    """Student quiz first, answer key with source evidence after it."""
    lines = [f"# {data.get('title', 'Quiz')}", ""]
    lines += [
        f"*Audience:* {data.get('audience', meta.get('audience', ''))}  ",
        f"*Source:* {meta['source']}  ",
        f"*Generated:* {meta['generated_at']} with {meta['provider']} / {meta['model']}",
        "",
        "## Questions",
        "",
    ]
    for q in data["questions"]:
        lines.append(f"**{q['id']}. {q['question']}**")
        lines.append("")
        for letter in "ABCD":
            lines.append(f"- {letter}) {q['options'][letter]}")
        lines.append("")

    lines += ["---", "", "## Answer key with source evidence", ""]
    for q in data["questions"]:
        check = "verified in source" if q.get("evidence_verified") else "NOT found word-for-word - check manually"
        lines.append(f"**{q['id']}. {q['answer']}** - {q['explanation']}  ")
        lines.append(f"> Evidence [{q['source_section']}]: \"{q['evidence_quote']}\" ({check})")
        lines.append("")

    if data.get("not_covered"):
        lines += ["## Not covered by the source", ""]
        lines += [f"- {t}" for t in data["not_covered"]]
        lines.append("")
    return "\n".join(lines)


def save_outputs(data: dict, meta: dict, context: str, prompt_text: str) -> dict[str, Path]:
    OUTPUT_DIR.mkdir(exist_ok=True)
    paths = {
        "quiz_md": OUTPUT_DIR / "quiz.md",
        "quiz_json": OUTPUT_DIR / "quiz.json",
        "context": OUTPUT_DIR / "context_sent.md",
    }
    paths["quiz_md"].write_text(to_markdown(data, meta), encoding="utf-8")
    paths["quiz_json"].write_text(json.dumps({"meta": meta, **data}, indent=2, ensure_ascii=False), encoding="utf-8")
    paths["context"].write_text(
        f"# Context sent to the LLM\n\nSource: {meta['source']}  \n"
        f"Context method: {meta['context_method']}  \n"
        f"Sections sent: {', '.join(meta['sections_sent'])}\n\n"
        f"## Full prompt (system + user)\n\n```text\n{prompt_text}\n```\n",
        encoding="utf-8",
    )
    return paths


def save_raw_failure(raw: str) -> Path:
    """Keep the unusable model answer so the failure can be inspected."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"failed_output_{datetime.now():%Y%m%d_%H%M%S}.txt"
    path.write_text(raw, encoding="utf-8")
    return path
