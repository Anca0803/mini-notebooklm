"""Build the source-grounded prompt: role, task, audience and output format."""

from __future__ import annotations

AUDIENCE = (
    "Adult beginners taking an introductory finance course "
    "(no prior finance knowledge, English as a working language)"
)

OUTPUT_SCHEMA = """{
  "title": "string - short quiz title",
  "audience": "string",
  "questions": [
    {
      "id": 1,
      "question": "string",
      "options": {"A": "string", "B": "string", "C": "string", "D": "string"},
      "answer": "A | B | C | D",
      "explanation": "string - 1-2 sentences, why the answer is correct",
      "source_section": "string - section id such as S3",
      "evidence_quote": "string - an EXACT sentence or phrase copied from that section (max 25 words)"
    }
  ],
  "not_covered": ["string - topics asked for in the task that the source does not cover"]
}"""

SYSTEM_PROMPT = f"""You are a careful finance teacher who writes quizzes from course material.

RULES
1. Use ONLY facts that appear in the SOURCE CONTEXT. Do not add outside knowledge.
2. Every question must be answerable from one section of the source. Put that section id in
   "source_section" and copy the supporting words exactly into "evidence_quote".
3. Exactly one option is correct. Wrong options must be plausible but clearly wrong
   according to the source.
4. Write in plain English for this audience: {AUDIENCE}.
5. If the source does not contain enough information for the requested number of
   questions, or the task asks about something the source does not cover, write fewer
   questions and list the missing topics in "not_covered". Never invent facts.
6. Reply with ONE valid JSON object that follows this schema and nothing else
   (no markdown fences, no commentary):
{OUTPUT_SCHEMA}
"""


def build_user_prompt(task: str, context: str, num_questions: int) -> str:
    return f"""TASK
{task}
Target number of questions: {num_questions}.

SOURCE CONTEXT (sections are labelled [S1], [S2], ...)
<<<
{context}
>>>

Return the JSON object now."""


def build_repair_prompt(bad_output: str, problems: list[str]) -> str:
    """Second attempt when the first answer did not match the required format."""
    issues = "\n".join(f"- {p}" for p in problems)
    return f"""Your previous answer did not match the required format:
{issues}

Previous answer:
<<<
{bad_output[:6000]}
>>>

Fix these problems and return ONLY the corrected JSON object."""
