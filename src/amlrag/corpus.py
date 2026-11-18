"""
Corpus loading and chunking.

Documents are markdown files with a provenance header. Chunking is heading-aware
and deterministic: the same corpus always produces the same chunk ids, which is
what makes the committed evaluation numbers reproducible.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

CORPUS_DIR = Path(__file__).resolve().parents[2] / "corpus"

MAX_CHARS = 900
OVERLAP_CHARS = 150


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    doc_title: str
    source: str
    heading: str
    text: str


def _parse(path: Path) -> tuple[dict[str, str], str]:
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        return {}, raw
    _, header, body = raw.split("---\n", 2)
    meta = {}
    for line in header.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta, body


def _sections(body: str) -> list[tuple[str, str]]:
    """Split on markdown headings, keeping the heading with its text."""
    sections: list[tuple[str, str]] = []
    heading = ""
    buffer: list[str] = []
    for line in body.splitlines():
        if line.startswith("#"):
            if buffer:
                sections.append((heading, "\n".join(buffer).strip()))
            heading = line.lstrip("#").strip()
            buffer = []
        else:
            buffer.append(line)
    if buffer:
        sections.append((heading, "\n".join(buffer).strip()))
    return [(h, t) for h, t in sections if t]


def _windows(text: str) -> list[str]:
    """Split long text into overlapping windows on paragraph boundaries."""
    if len(text) <= MAX_CHARS:
        return [text]
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    windows: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if len(current) + len(paragraph) + 1 <= MAX_CHARS:
            current = f"{current}\n{paragraph}".strip()
            continue
        if current:
            windows.append(current)
            tail = current[-OVERLAP_CHARS:]
            current = f"{tail}\n{paragraph}".strip()
        else:
            windows.append(paragraph[:MAX_CHARS])
            current = paragraph[MAX_CHARS - OVERLAP_CHARS:]
    if current:
        windows.append(current)
    return windows


def load_corpus(corpus_dir: Path | None = None) -> list[Chunk]:
    directory = corpus_dir or CORPUS_DIR
    chunks: list[Chunk] = []

    for path in sorted(directory.glob("*.md")):
        meta, body = _parse(path)
        doc_id = path.stem
        title = meta.get("title", doc_id.replace("-", " ").title())
        source = meta.get("source", "")

        for section_index, (heading, text) in enumerate(_sections(body)):
            for window_index, window in enumerate(_windows(text)):
                digest = hashlib.sha1(window.encode()).hexdigest()[:10]
                chunks.append(
                    Chunk(
                        chunk_id=f"{doc_id}:{section_index}:{window_index}:{digest}",
                        doc_id=doc_id,
                        doc_title=title,
                        source=source,
                        heading=heading,
                        text=window,
                    )
                )
    return chunks


def tokenise(text: str) -> list[str]:
    """Lowercase word tokens; keeps digits so '2024' and '40' remain searchable."""
    return re.findall(r"[a-z0-9]+", text.lower())
