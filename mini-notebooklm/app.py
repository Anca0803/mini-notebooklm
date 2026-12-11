"""Finance Quiz Creator - a one-source, NotebookLM-style app.

Purpose: turn one finance source (by default OpenStax Principles of Finance 2e, Section 1.7)
into a multiple-choice quiz for beginners. Other .md/.txt/.pdf files or public web pages
work too. Every question is grounded in the source and
shows the exact evidence it came from.

Run:
    python app.py                       # default source and task
    python app.py --task "Write 5 questions about bonds only"
    python app.py --source data/my_file.pdf --provider cohere
    python app.py --dry-run             # build the prompt without calling the LLM
    python app.py --play                # take the saved quiz in the terminal
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from dotenv import load_dotenv

from llm_client import LLMError, generate
from output_writer import (
    OutputFormatError,
    parse_json,
    save_outputs,
    save_raw_failure,
    validate_quiz,
)
from quiz_player import play_quiz
from prompt_builder import AUDIENCE, SYSTEM_PROMPT, build_repair_prompt, build_user_prompt
from source_loader import SourceError, inspect_source, load_source, select_context

APP_TITLE = "Finance Quiz Creator (Mini NotebookLM)"
DEFAULT_SOURCE = "data/openstax_1-7_financial_instruments.md"
DEFAULT_TASK = (
    "Create a multiple-choice quiz that checks whether a beginner understands the "
    "difference between money market and capital market instruments and the main "
    "features of each instrument."
)


def banner(text: str) -> None:
    print("\n" + "=" * 70 + f"\n{text}\n" + "=" * 70)


def ask_task() -> str:
    """Ask for the content task interactively; Enter keeps the default."""
    if not sys.stdin.isatty():
        return DEFAULT_TASK
    print(f"\nDefault task: {DEFAULT_TASK}")
    typed = input("Type your own quiz task, or press Enter to use the default:\n> ").strip()
    return typed or DEFAULT_TASK


def run(args: argparse.Namespace) -> int:
    banner(APP_TITLE)
    print("Turns one finance source into a source-grounded quiz for beginners.")

    # 1. Load the source --------------------------------------------------
    try:
        doc = load_source(args.source)
    except SourceError as exc:
        print(f"\n[ERROR] {exc}")
        return 1

    # 2. Inspect it --------------------------------------------------------
    stats = inspect_source(doc)
    banner("1. Source inspection")
    print(f"Source:     {stats['name']} ({stats['kind']})")
    print(f"Size:       {stats['words']} words, ~{stats['estimated_tokens']} tokens")
    print(f"Chunks:     {stats['sections']} paragraphs")
    for title in stats["section_titles"]:
        print(f"            {title}")

    # 3. Task --------------------------------------------------------------
    task = args.task or ask_task()
    banner("2. Content task")
    print(task)
    print(f"Audience:   {AUDIENCE}")

    # 4. Select context ----------------------------------------------------
    method, context, chosen = select_context(doc, task, method=args.context, max_words=args.max_words)
    banner("3. Context selection")
    print(f"Method:     {method}")
    print(f"Sent:       {chosen[0].section_id}-{chosen[-1].section_id} "
          f"({sum(s.word_count for s in chosen)} of {stats['words']} words)")
    preview = context[:600] + (" ..." if len(context) > 600 else "")
    print(f"\nPreview of the context sent to the LLM:\n{preview}")

    user_prompt = build_user_prompt(task, context, args.num_questions)
    prompt_text = f"[SYSTEM]\n{SYSTEM_PROMPT}\n[USER]\n{user_prompt}"

    if args.dry_run:
        banner("Dry run - no LLM call")
        print(prompt_text)
        return 0

    # 5. Call the LLM and check the format ---------------------------------
    banner("4. Generating the quiz")
    section_ids = {s.section_id for s in chosen}
    try:
        result = generate(SYSTEM_PROMPT, user_prompt, provider=args.provider)
    except LLMError as exc:
        print(f"\n[ERROR] {exc}")
        print("Check your API keys in .env and your internet connection.")
        return 2
    print(f"Answered by {result['provider']} / {result['model']}")

    data, problems = None, ["not parsed yet"]
    for attempt in (1, 2):
        try:
            data = parse_json(result["text"])
            problems = validate_quiz(data, context, section_ids)
        except OutputFormatError as exc:
            problems = [str(exc)]
        if not problems:
            break
        print(f"[WARNING] Output format problems (attempt {attempt}):")
        for p in problems[:8]:
            print(f"  - {p}")
        if attempt == 1:
            print("Asking the model to fix the format once...")
            try:
                result = generate(
                    SYSTEM_PROMPT,
                    user_prompt + "\n\n" + build_repair_prompt(result["text"], problems),
                    provider=result["provider"],
                )
            except LLMError as exc:
                print(f"\n[ERROR] {exc}")
                return 2

    if problems:
        path = save_raw_failure(result["text"])
        print(f"\n[ERROR] The output does not match the quiz format. Raw answer saved to {path}")
        return 3

    # 6. Save and show ------------------------------------------------------
    meta = {
        "app": APP_TITLE,
        "source": doc.name,
        "task": task,
        "audience": AUDIENCE,
        "provider": result["provider"],
        "model": result["model"],
        "context_method": method,
        "sections_sent": [s.section_id for s in chosen],
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    paths = save_outputs(data, meta, context, prompt_text)

    verified = sum(q["evidence_verified"] for q in data["questions"])
    banner("5. Result")
    print(f"Questions:  {len(data['questions'])}")
    print(f"Grounding:  {verified}/{len(data['questions'])} evidence quotes found word-for-word in the source")
    if data.get("not_covered"):
        print(f"Not covered by the source: {', '.join(data['not_covered'])}")
    print()
    for q in data["questions"][:3]:
        print(f"{q['id']}. {q['question']}  -> {q['answer']}  [{q['source_section']}]")
    if len(data["questions"]) > 3:
        print("...")
    print("\nSaved:")
    for p in paths.values():
        print(f"  {p}")
    return 0


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description=APP_TITLE)
    parser.add_argument("--source", default=DEFAULT_SOURCE, help="File path (.md/.txt/.pdf) or public URL")
    parser.add_argument("--task", default=None, help="Quiz task; asked interactively if omitted")
    parser.add_argument("--num-questions", type=int, default=8)
    parser.add_argument("--provider", default="auto", choices=["auto", "openai", "cohere"])
    parser.add_argument("--context", default="direct", choices=["direct", "retrieval"],
                        help="direct = send the whole source (default); retrieval = optional, for long sources")
    parser.add_argument("--max-words", type=int, default=3000, help="Word budget for --context retrieval")
    parser.add_argument("--dry-run", action="store_true", help="Build and print the prompt, no LLM call")
    parser.add_argument("--play", action="store_true", help="Take the saved quiz in the terminal (no LLM call)")
    args = parser.parse_args()
    sys.exit(play_quiz() if args.play else run(args))


if __name__ == "__main__":
    main()
