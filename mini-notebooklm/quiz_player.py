"""Play the saved quiz in the terminal so learners can test themselves.

Reads output/quiz.json (made by app.py), asks each question, checks the answer,
shows the explanation and the source evidence, and prints a score at the end.
No LLM call is made, so playing costs nothing.
"""

from __future__ import annotations

import json
from pathlib import Path

QUIZ_FILE = Path("output/quiz.json")


def _ask(prompt: str) -> str:
    """Return A, B, C, D or Q (quit). Keeps asking until the input is valid."""
    while True:
        try:
            choice = input(prompt).strip().upper()
        except (EOFError, KeyboardInterrupt):
            return "Q"
        if choice in ("A", "B", "C", "D", "Q"):
            return choice
        print("  Please type A, B, C or D (or Q to quit).")


def play_quiz(path: Path = QUIZ_FILE) -> int:
    if not path.exists():
        print(f"[ERROR] No quiz found at {path}. Run 'python app.py' first to generate one.")
        return 1
    try:
        quiz = json.loads(path.read_text(encoding="utf-8"))
        questions = quiz["questions"]
    except (json.JSONDecodeError, KeyError) as exc:
        print(f"[ERROR] {path} is not a valid quiz file ({exc}). Run 'python app.py' again.")
        return 1

    print("\n" + "=" * 70)
    print(quiz.get("title", "Quiz"))
    print("=" * 70)
    print(f"{len(questions)} questions. Type A, B, C or D and press Enter. Q quits.\n")

    score, answered, missed = 0, 0, []
    for q in questions:
        print(f"Question {q['id']} of {len(questions)}: {q['question']}")
        for letter in "ABCD":
            print(f"  {letter}) {q['options'][letter]}")
        choice = _ask("Your answer: ")
        if choice == "Q":
            print("\nQuiz stopped.")
            break

        answered += 1
        if choice == q["answer"]:
            score += 1
            print("  Correct!")
        else:
            missed.append(q["id"])
            print(f"  Not quite. The answer is {q['answer']}) {q['options'][q['answer']]}")
        print(f"  Why: {q['explanation']}")
        print(f"  Source [{q['source_section']}]: \"{q['evidence_quote']}\"\n")

    if answered:
        pct = round(100 * score / answered)
        print("=" * 70)
        print(f"Score: {score}/{answered} ({pct}%)")
        if missed:
            print(f"Review questions: {', '.join(map(str, missed))} (see the source sections above)")
        else:
            print("Perfect score!")
    return 0
