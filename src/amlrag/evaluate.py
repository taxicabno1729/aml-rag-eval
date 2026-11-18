"""
Evaluation runner.

Produces the numbers in the README. Two retrievers are measured against the same
golden set so the before/after is a real comparison rather than a claim:

    bm25    lexical only
    hybrid  BM25 + MiniLM embeddings, fused with reciprocal rank
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .answer import answer
from .corpus import load_corpus
from .metrics import citation_groundedness, query_coverage, summarise_retrieval
from .retrieval import Hit, build_retriever

ROOT = Path(__file__).resolve().parents[2]
GOLDEN_PATH = ROOT / "data" / "golden_set.json"
ANSWER_THRESHOLD = 0.5


@dataclass
class ItemReport:
    item_id: str
    question: str
    gold_doc_ids: list[str]
    retrieved_doc_ids: list[str]
    rank_of_first_hit: int | None
    refused: bool
    groundedness: float | None
    answer: str


def load_golden(path: Path | None = None) -> list[dict]:
    return json.loads((path or GOLDEN_PATH).read_text())["items"]


def evaluate(retriever_kind: str = "hybrid", k: int = 10, verbose: bool = True) -> dict:
    chunks = load_corpus()
    golden = load_golden()

    started = time.perf_counter()
    retriever = build_retriever(retriever_kind, chunks)
    index_seconds = round(time.perf_counter() - started, 2)

    answerable: list[tuple[list[Hit], list[str]]] = []
    refusals: list[bool] = []
    items: list[ItemReport] = []

    for entry in golden:
        hits = retriever.search(entry["question"], k=k)
        result = answer(entry["question"], hits, threshold=ANSWER_THRESHOLD)

        if entry.get("unanswerable"):
            # Correct behaviour is refusal; a confident answer is the failure.
            refusals.append(result.refused)
            grounded = None
            rank = None
        else:
            answerable.append((hits, entry["doc_ids"]))
            first = next(
                (h.rank for h in hits if h.chunk.doc_id in entry["doc_ids"]), None
            )
            rank = first
            if result.refused:
                grounded = None
            elif result.sentences and hits:
                grounded = citation_groundedness(result.sentences, hits[0].chunk.text)
            else:
                grounded = 0.0

        items.append(
            ItemReport(
                item_id=entry["id"],
                question=entry["question"],
                gold_doc_ids=entry["doc_ids"],
                retrieved_doc_ids=[h.chunk.doc_id for h in hits[:k]],
                rank_of_first_hit=rank,
                refused=result.refused,
                groundedness=grounded,
                answer=result.text,
            )
        )
        if verbose:
            mark = "REFUSE" if result.refused else (f"r@{rank}" if rank else "MISS")
            print(f"  {entry['id']} {mark}")

    summary = summarise_retrieval(answerable, refusals, ks=(1, 3, 5, 10))

    # False refusals: answerable questions the system declined to answer.
    false_refusals = [
        i for i in items
        if not any(e["id"] == i.item_id and e.get("unanswerable") for e in golden)
        and i.refused
    ]

    grounded_values = [i.groundedness for i in items if i.groundedness is not None]

    return {
        "retriever": retriever_kind,
        "k": k,
        "index_seconds": index_seconds,
        "n_chunks": len(chunks),
        "n_docs": len({c.doc_id for c in chunks}),
        "recall": {str(key): round(value, 4) for key, value in summary.recall.items()},
        "ndcg": {str(key): round(value, 4) for key, value in summary.ndcg.items()},
        "mrr": round(summary.mrr, 4),
        "refusal_accuracy": round(summary.refusal_accuracy, 4),
        "n_answerable": summary.n_answerable,
        "n_unanswerable": summary.n_unanswerable,
        "false_refusals": [i.item_id for i in false_refusals],
        "mean_groundedness": round(sum(grounded_values) / len(grounded_values), 4)
        if grounded_values else None,
        "items": [asdict(i) for i in items],
    }
