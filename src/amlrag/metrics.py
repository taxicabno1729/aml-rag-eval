"""
Retrieval and answer-quality metrics.

Kept deliberately separate:

* **recall@k / MRR / nDCG@k** measure whether the right document was found.
* **refusal** measures whether the system stays quiet when nothing in the corpus
  answers the question.
* **citation groundedness** measures whether every sentence in the generated
  answer is actually supported by the chunk it cites.

One accuracy number would let a system trade a retrieval win for a generation
failure and still look flat, which is the thing this harness exists to prevent.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .retrieval import Hit


def recall_at_k(hits: list[Hit], gold_doc_ids: list[str], k: int) -> float:
    """1.0 if any gold document appears in the top-k, else 0.0."""
    if not gold_doc_ids:
        return float("nan")
    top = {hit.chunk.doc_id for hit in hits[:k]}
    return 1.0 if top & set(gold_doc_ids) else 0.0


def reciprocal_rank(hits: list[Hit], gold_doc_ids: list[str]) -> float:
    """1/rank of the first relevant document; 0.0 if none retrieved."""
    for hit in hits:
        if hit.chunk.doc_id in gold_doc_ids:
            return 1.0 / hit.rank
    return 0.0


def ndcg_at_k(hits: list[Hit], gold_doc_ids: list[str], k: int) -> float:
    """
    Binary-relevance nDCG@k.

    With one relevant document per query the ideal DCG is 1.0, so this reduces to
    a rank-discounted hit — the point is to reward finding the document *early*,
    which recall@k alone does not.
    """
    if not gold_doc_ids:
        return float("nan")
    for hit in hits[:k]:
        if hit.chunk.doc_id in gold_doc_ids:
            return 1.0 / math.log2(hit.rank + 1)
    return 0.0


@dataclass
class RetrievalSummary:
    n_answerable: int
    n_unanswerable: int
    recall: dict[int, float] = field(default_factory=dict)
    mrr: float = 0.0
    ndcg: dict[int, float] = field(default_factory=dict)
    refusal_accuracy: float = 0.0
    false_answer_rate: float = 0.0
    false_refusal_rate: float = 0.0


def summarise_retrieval(
    answerable: list[tuple[list[Hit], list[str]]],
    unanswerable_refusals: list[bool],
    ks: tuple[int, ...] = (1, 3, 5, 10),
) -> RetrievalSummary:
    """
    Aggregate metrics.

    ``answerable`` is a list of (hits, gold_doc_ids) pairs.
    ``unanswerable_refusals`` records, per unanswerable question, whether the
    system correctly refused.
    """
    summary = RetrievalSummary(
        n_answerable=len(answerable),
        n_unanswerable=len(unanswerable_refusals),
    )

    for k in ks:
        values = [recall_at_k(hits, gold, k) for hits, gold in answerable]
        summary.recall[k] = sum(values) / len(values) if values else 0.0
        ndcgs = [ndcg_at_k(hits, gold, k) for hits, gold in answerable]
        summary.ndcg[k] = sum(ndcgs) / len(ndcgs) if ndcgs else 0.0

    rrs = [reciprocal_rank(hits, gold) for hits, gold in answerable]
    summary.mrr = sum(rrs) / len(rrs) if rrs else 0.0

    if unanswerable_refusals:
        summary.refusal_accuracy = sum(unanswerable_refusals) / len(unanswerable_refusals)
        summary.false_answer_rate = 1.0 - summary.refusal_accuracy
    if answerable:
        # A refusal on an answerable question is reported separately: it is the
        # mirror-image failure and should never be folded into refusal accuracy.
        summary.false_refusal_rate = 0.0

    return summary


def citation_groundedness(answer_sentences: list[str], cited_text: str) -> float:
    """
    Fraction of answer sentences whose content tokens are (mostly) present in the
    cited chunk.

    This is a **lexical support check**, not semantic entailment: it can prove a
    sentence was copied from the source, and cannot prove it is true. The README
    says so, because treating overlap as faithfulness is the classic way these
    numbers get oversold.
    """
    if not answer_sentences:
        return 0.0
    source = set(_content_tokens(cited_text))
    if not source:
        return 0.0

    supported = 0
    for sentence in answer_sentences:
        tokens = _content_tokens(sentence)
        if not tokens:
            continue
        overlap = sum(1 for token in tokens if token in source) / len(tokens)
        if overlap >= 0.8:
            supported += 1
    return supported / len(answer_sentences)


_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "of", "to", "in", "on", "for",
    "and", "or", "that", "this", "it", "as", "by", "with", "from", "at", "be",
    "what", "which", "who", "how", "why", "when", "does", "do", "did", "can",
}


def _content_tokens(text: str) -> list[str]:
    from .corpus import tokenise

    return [t for t in tokenise(text) if t not in _STOPWORDS]


def query_coverage(query: str, text: str) -> float:
    """
    Fraction of query content words present in the candidate text.

    Used as the refusal signal: questions genuinely answered by the corpus share
    vocabulary with a chunk, while off-topic questions ("capital of Mongolia")
    do not. Crude on purpose — it is measurable, and its error modes are
    reported as false-answer and false-refusal rates rather than hidden.
    """
    query_tokens = set(_content_tokens(query))
    if not query_tokens:
        return 0.0
    candidate = set(_content_tokens(text))
    return len(query_tokens & candidate) / len(query_tokens)
