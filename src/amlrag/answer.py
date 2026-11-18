"""
Extractive answering with citations.

No LLM is required to run this, which is deliberate: the harness must be able to
measure grounding without a model in the loop. Every answer sentence is lifted
from the cited chunk, so groundedness is a property of the construction rather
than a claim about a model.

An LLM answer mode can be layered on top (see ``answer_with_llm``), but its
output is scored with the same lexical check — and the README states plainly
that this check cannot verify truth, only provenance.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from .corpus import tokenise
from .metrics import _content_tokens, query_coverage
from .retrieval import Hit

REFUSAL_THRESHOLD = 0.5
MAX_SENTENCES = 3


@dataclass
class Citation:
    chunk_id: str
    doc_id: str
    doc_title: str
    source: str
    heading: str


@dataclass
class Answer:
    query: str
    refused: bool
    text: str
    sentences: list[str] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    coverage: float = 0.0


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    return [p.strip() for p in parts if len(p.strip()) > 40]


def answer(query: str, hits: list[Hit], threshold: float = REFUSAL_THRESHOLD) -> Answer:
    """
    Answer from retrieved chunks, or refuse.

    Refusal is a first-class outcome: an AML assistant that invents an answer for
    "what is the capital of Mongolia" is worse than one that says it has no
    supporting document.
    """
    if not hits:
        return Answer(query=query, refused=True, text="No supporting document found.")

    best = hits[0]
    coverage = query_coverage(query, f"{best.chunk.heading} {best.chunk.text}")
    if coverage < threshold:
        return Answer(
            query=query,
            refused=True,
            text=(
                "Insufficient evidence in the corpus to answer this. "
                f"Best candidate matched {coverage:.0%} of the question's terms."
            ),
            coverage=coverage,
        )

    query_terms = set(_content_tokens(query))
    candidates = _sentences(best.chunk.text)
    ranked = sorted(
        candidates,
        key=lambda s: (
            -len(query_terms & set(tokenise(s))),
            candidates.index(s),
        ),
    )
    chosen = ranked[:MAX_SENTENCES]
    # Keep source order so the answer reads like the document, not a keyword dump.
    chosen = [s for s in candidates if s in chosen]

    citation = Citation(
        chunk_id=best.chunk.chunk_id,
        doc_id=best.chunk.doc_id,
        doc_title=best.chunk.doc_title,
        source=best.chunk.source,
        heading=best.chunk.heading,
    )
    return Answer(
        query=query,
        refused=False,
        text=" ".join(chosen),
        sentences=chosen,
        citations=[citation],
        coverage=coverage,
    )


def answer_with_llm(query: str, hits: list[Hit]) -> Answer:
    """
    Optional grounded-generation path.

    The prompt forbids outside knowledge and requires the citation. It is off by
    default and never used by CI, so an API outage cannot change the committed
    numbers.
    """
    key = os.getenv("EVAL_LLM_API_KEY")
    if not key:
        raise SystemExit("EVAL_LLM_API_KEY not set; use the extractive answerer instead.")

    import json
    import urllib.request

    context = "\n\n".join(
        f"[{hit.chunk.chunk_id}] ({hit.chunk.doc_title}) {hit.chunk.text}"
        for hit in hits[:3]
    )
    prompt = (
        "Answer using ONLY the context below. If the context does not answer the "
        "question, reply exactly: INSUFFICIENT. Append the chunk id you used in "
        f"square brackets.\n\nContext:\n{context}\n\nQuestion: {query}"
    )
    body = json.dumps(
        {
            "model": os.getenv("EVAL_LLM_MODEL", "anthropic/claude-sonnet-4.5"),
            "temperature": 0,
            "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode()

    req = urllib.request.Request(
        os.getenv("EVAL_LLM_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
        + "/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read())

    text = payload["choices"][0]["message"]["content"].strip()
    if text.upper().startswith("INSUFFICIENT"):
        return Answer(query=query, refused=True, text="Insufficient evidence in the corpus.")

    cited = re.findall(r"\[([^\]]+)\]", text)
    citation_map = {hit.chunk.chunk_id: hit for hit in hits}
    citations = [
        Citation(
            chunk_id=cid,
            doc_id=citation_map[cid].chunk.doc_id,
            doc_title=citation_map[cid].chunk.doc_title,
            source=citation_map[cid].chunk.source,
            heading=citation_map[cid].chunk.heading,
        )
        for cid in cited
        if cid in citation_map
    ]
    sentences = _sentences(re.sub(r"\[[^\]]+\]", "", text))
    return Answer(
        query=query,
        refused=False,
        text=text,
        sentences=sentences,
        citations=citations,
        coverage=query_coverage(query, hits[0].chunk.text) if hits else 0.0,
    )
