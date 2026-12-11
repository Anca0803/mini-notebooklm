"""Load, inspect and clean one source, then select the context for the LLM.

Supported sources: .md / .txt files, .pdf files (needs pypdf) and public web pages
(needs requests + beautifulsoup4).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


class SourceError(Exception):
    """Base error for source problems."""


class SourceNotFoundError(SourceError):
    """The source file or URL could not be found or read."""


class EmptySourceError(SourceError):
    """The source was loaded but contains no usable text."""


MIN_USABLE_WORDS = 50  # below this, the source is too thin to build a quiz from


@dataclass
class Section:
    section_id: str  # e.g. "S3", used by the LLM to cite evidence
    title: str
    text: str

    @property
    def word_count(self) -> int:
        return len(self.text.split())


@dataclass
class SourceDoc:
    name: str
    kind: str  # "markdown", "text", "pdf" or "url"
    text: str
    sections: list[Section] = field(default_factory=list)


# ---------------------------------------------------------------- loading

def load_source(location: str) -> SourceDoc:
    """Load a file path or an http(s) URL and return a cleaned SourceDoc."""
    if not location or not location.strip():
        raise SourceNotFoundError("No source was given. Pass --source <file or URL>.")

    location = location.strip()
    if location.startswith(("http://", "https://")):
        raw, kind = _load_url(location), "url"
    else:
        path = Path(location)
        if not path.exists():
            raise SourceNotFoundError(
                f"Source file not found: '{path}'. Check the path or put the file in data/."
            )
        if path.suffix.lower() == ".pdf":
            raw, kind = _load_pdf(path), "pdf"
        else:
            raw = path.read_text(encoding="utf-8", errors="replace")
            kind = "markdown" if path.suffix.lower() == ".md" else "text"

    text = clean_text(raw)
    if len(text.split()) < MIN_USABLE_WORDS:
        raise EmptySourceError(
            f"The source '{location}' contains no usable text "
            f"(fewer than {MIN_USABLE_WORDS} words after cleaning)."
        )

    return SourceDoc(name=location, kind=kind, text=text, sections=split_sections(text))


def _load_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise SourceError("Reading PDFs needs pypdf: pip install pypdf") from exc
    try:
        reader = PdfReader(str(path))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as exc:  # corrupted or encrypted PDF
        raise SourceNotFoundError(f"Could not read PDF '{path}': {exc}") from exc


def _load_url(url: str) -> str:
    try:
        import requests
        from bs4 import BeautifulSoup
    except ImportError as exc:
        raise SourceError("Loading URLs needs: pip install requests beautifulsoup4") from exc
    try:
        resp = requests.get(url, timeout=20, headers={"User-Agent": "mini-notebooklm/1.0"})
        resp.raise_for_status()
    except Exception as exc:
        raise SourceNotFoundError(f"Could not download '{url}': {exc}") from exc

    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
        tag.decompose()
    main = soup.find("main") or soup.body or soup
    lines = []
    for el in main.find_all(["h1", "h2", "h3", "h4", "p", "li", "td"]):
        txt = el.get_text(" ", strip=True)
        if not txt:
            continue
        if el.name in ("h1", "h2", "h3", "h4"):
            lines.append("\n## " + txt)
        else:
            lines.append(txt)
    return "\n".join(lines)


# ---------------------------------------------------------------- cleaning

def clean_text(raw: str) -> str:
    """Normalise whitespace and remove characters that only add noise."""
    text = raw.replace("\r\n", "\n").replace("\u00a0", " ")
    text = re.sub(r"\[(\d+)\]\(https?://[^)]*\)", "", text)  # footnote markers like [9](https://...)
    text = re.sub(r"[ \t]+", " ", text)             # collapse spaces
    text = re.sub(r"\n{3,}", "\n\n", text)          # at most one blank line
    text = "\n".join(line.strip() for line in text.split("\n"))
    return text.strip()


def split_sections(text: str) -> list[Section]:
    """Split the text into numbered chunks: one chunk per paragraph, labelled with its heading.

    Paragraph-level chunks (S1, S2, ...) let every quiz question point to the exact
    paragraph its evidence comes from.
    """
    chunks: list[Section] = []
    heading = "Introduction"
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block:
            continue
        m = re.match(r"^#{1,3}\s+(.*)", block)
        if m:
            heading = m.group(1).split("\n")[0].strip()
            block = block[m.end():].strip()  # text right under a heading, if any
            if not block:
                continue
        chunks.append(Section(section_id=f"S{len(chunks) + 1}", title=heading, text=block))
    return chunks


# ---------------------------------------------------------------- inspection

def _group_titles(sections: list[Section]) -> list[str]:
    """Show consecutive chunks under one heading as a range, e.g. 'S4-S11: Money Markets'."""
    groups: list[list] = []
    for s in sections:
        if groups and groups[-1][2] == s.title:
            groups[-1][1] = s.section_id
        else:
            groups.append([s.section_id, s.section_id, s.title])
    return [f"{a}: {t}" if a == b else f"{a}-{b}: {t}" for a, b, t in groups]


def inspect_source(doc: SourceDoc) -> dict:
    """Return simple statistics used to choose the context method."""
    words = len(doc.text.split())
    return {
        "name": doc.name,
        "kind": doc.kind,
        "characters": len(doc.text),
        "words": words,
        "estimated_tokens": round(words * 1.35),  # rough rule of thumb for English
        "sections": len(doc.sections),
        "section_titles": _group_titles(doc.sections),
    }


# ---------------------------------------------------------------- context selection

SKIP_HEADINGS = {"about this source", "footnotes", "references"}  # metadata and citations, not teaching content


def select_context(doc: SourceDoc, task: str, method: str = "direct", max_words: int = 3000) -> tuple[str, str, list[Section]]:
    """Choose which source text goes to the LLM.

    Returns (method_label, context_text, selected_sections).
    - "direct" (default): direct injection - every content chunk is sent in its
      original order. Footnotes are left out.
    - "retrieval": optional keyword retrieval for long sources - chunks are ranked by
      how many words they share with the task and added until max_words is reached.
    """
    sections = [s for s in doc.sections if s.title.lower() not in SKIP_HEADINGS]

    if method == "direct":
        label, chosen = "direct injection", sections
    else:
        label = "keyword retrieval"
        task_words = set(re.findall(r"[a-z]{4,}", task.lower()))
        scored = sorted(
            sections,
            key=lambda s: len(task_words & set(re.findall(r"[a-z]{4,}", s.text.lower()))),
            reverse=True,
        )
        chosen, used = [], 0
        for s in scored:
            if used + s.word_count > max_words:
                continue
            chosen.append(s)
            used += s.word_count
        chosen.sort(key=lambda s: int(s.section_id[1:]))  # keep original order

    context = "\n\n".join(f"[{s.section_id}] ({s.title})\n{s.text}" for s in chosen)
    return label, context, chosen
