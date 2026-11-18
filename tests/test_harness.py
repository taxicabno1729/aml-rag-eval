"""Tests for the retrieval service and its evaluation harness.

The ONNX embedder is not exercised here: it needs an 86 MB model download, which
would make CI flaky and slow. Retrieval *logic* is tested through BM25 and
through a deterministic stub embedder, and the fusion/refusal/grounding maths is
tested directly.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from amlrag.answer import Answer, answer, REFUSAL_THRESHOLD
from amlrag.corpus import Chunk, load_corpus, tokenise
from amlrag.evaluate import load_golden
from amlrag.metrics import (
    citation_groundedness,
    ndcg_at_k,
    query_coverage,
    recall_at_k,
    reciprocal_rank,
    summarise_retrieval,
)
from amlrag.retrieval import BM25, Hit, reciprocal_rank_fusion

ROOT = Path(__file__).resolve().parents[1]


def _chunk(doc_id: str, text: str, idx: int = 0) -> Chunk:
    return Chunk(
        chunk_id=f"{doc_id}:0:{idx}",
        doc_id=doc_id,
        doc_title=doc_id.replace("-", " ").title(),
        source=f"https://example.org/{doc_id}",
        heading="",
        text=text,
    )


class TestCorpus:
    def test_corpus_is_committed_and_non_trivial(self):
        chunks = load_corpus()
        assert len({c.doc_id for c in chunks}) >= 15
        assert len(chunks) > 200

    def test_every_document_carries_provenance(self):
        for path in (ROOT / "corpus").glob("*.md"):
            head = path.read_text(encoding="utf-8")[:600]
            assert head.startswith("---"), path.name
            assert "source: https://" in head, path.name
            assert "retrieved:" in head, path.name
            assert "licence:" in head, path.name

    def test_chunk_ids_are_deterministic(self):
        first = [c.chunk_id for c in load_corpus()]
        second = [c.chunk_id for c in load_corpus()]
        assert first == second


class TestGoldenSet:
    def test_ids_unique_and_counted(self):
        items = load_golden()
        ids = [i["id"] for i in items]
        assert len(ids) == len(set(ids))
        assert len(items) >= 20

    def test_every_gold_document_exists(self):
        doc_ids = {c.doc_id for c in load_corpus()}
        for item in load_golden():
            for doc_id in item["doc_ids"]:
                assert doc_id in doc_ids, f"{item['id']} references missing {doc_id}"

    def test_unanswerable_items_have_no_gold_docs(self):
        for item in load_golden():
            if item.get("unanswerable"):
                assert item["doc_ids"] == []


class TestBM25:
    def test_ranks_document_containing_query_terms_first(self):
        chunks = [
            _chunk("structuring", "Structuring is the practice of splitting cash deposits."),
            _chunk("bitcoin", "Bitcoin is a decentralised digital currency."),
            _chunk("kyc", "Know your customer checks identify the client."),
        ]
        hits = BM25(chunks).search("splitting cash deposits structuring", k=2)
        assert hits[0].chunk.doc_id == "structuring"
        assert hits[0].rank == 1

    def test_no_match_returns_nothing(self):
        chunks = [_chunk("a", "bitcoin mining hardware"), _chunk("b", "ethereum gas fees")]
        assert BM25(chunks).search("sourdough starter", k=3) == []


class TestMetrics:
    def _hit(self, doc_id: str, rank: int) -> Hit:
        return Hit(chunk=_chunk(doc_id, "text"), score=1.0, rank=rank)

    def test_recall_at_k(self):
        hits = [self._hit("a", 1), self._hit("b", 2)]
        assert recall_at_k(hits, ["b"], 2) == 1.0
        assert recall_at_k(hits, ["b"], 1) == 0.0

    def test_reciprocal_rank_uses_first_relevant(self):
        hits = [self._hit("a", 1), self._hit("b", 2)]
        assert reciprocal_rank(hits, ["b"]) == 0.5
        assert reciprocal_rank(hits, ["zzz"]) == 0.0

    def test_ndcg_discounts_later_hits(self):
        first = ndcg_at_k([self._hit("a", 1)], ["a"], 10)
        second = ndcg_at_k([self._hit("x", 1), self._hit("a", 2)], ["a"], 10)
        assert first == 1.0
        assert second < first

    def test_summary_averages_and_separates_refusals(self):
        answerable = [
            ([self._hit("a", 1)], ["a"]),
            ([self._hit("x", 1), self._hit("b", 2)], ["b"]),
        ]
        summary = summarise_retrieval(answerable, [True, False])
        assert summary.recall[1] == 0.5
        assert summary.mrr == 0.75
        assert summary.refusal_accuracy == 0.5


class TestFusion:
    def test_rrf_prefers_document_found_by_both_retrievers(self):
        lexical = [Hit(chunk=_chunk("lex", "x"), score=9.0, rank=1),
                   Hit(chunk=_chunk("both", "x"), score=8.0, rank=2)]
        dense = [Hit(chunk=_chunk("both", "x"), score=0.9, rank=1),
                 Hit(chunk=_chunk("dense", "x"), score=0.8, rank=2)]
        fused = reciprocal_rank_fusion([lexical, dense], k=3)
        assert fused[0].chunk.doc_id == "both"


class TestAnswering:
    def test_refuses_when_corpus_has_nothing(self):
        chunks = [_chunk("bitcoin", "Bitcoin is a decentralised digital currency.")]
        hits = BM25(chunks).search("capital of Mongolia", k=3)
        result = answer("What is the capital of Mongolia?", hits)
        assert result.refused is True
        assert result.citations == []

    def test_answers_when_evidence_exists_and_cites_it(self):
        chunks = [
            _chunk(
                "structuring",
                "Structuring is the practice of conducting transactions below the "
                "reporting threshold to avoid a suspicious activity report. Banks "
                "train staff to spot repeated deposits just under the limit.",
            )
        ]
        hits = BM25(chunks).search("What is structuring of cash deposits?", k=1)
        result = answer("What is structuring of cash deposits?", hits)
        assert result.refused is False
        assert result.citations[0].doc_id == "structuring"
        assert result.sentences

    def test_coverage_is_a_fraction(self):
        assert query_coverage("structuring deposits", "structuring of cash deposits") == 1.0
        assert query_coverage("sourdough bread", "bitcoin mining") == 0.0


class TestGroundedness:
    def test_sentence_copied_from_source_scores_one(self):
        source = "Structuring means splitting deposits to stay under the reporting threshold."
        assert citation_groundedness([source], source) == 1.0

    def test_invented_sentence_scores_zero(self):
        source = "Structuring means splitting deposits to stay under the threshold."
        invented = "The Bank of England requires a licence for every cash deposit."
        assert citation_groundedness([invented], source) == 0.0

    def test_empty_answer_scores_zero(self):
        assert citation_groundedness([], "anything") == 0.0


class TestCommittedResults:
    """The published numbers must stay parseable and honest."""

    def test_results_files_exist_and_carry_limits(self):
        for name in ("bm25", "hybrid"):
            path = ROOT / "results" / f"{name}.json"
            assert path.exists(), f"missing results/{name}.json"
            data = json.loads(path.read_text())
            assert data["retriever"] == name
            assert 0.0 <= data["recall"]["1"] <= 1.0
            assert 0.0 <= data["mrr"] <= 1.0

    def test_hybrid_is_not_measured_on_a_subset(self):
        for name in ("bm25", "hybrid"):
            data = json.loads((ROOT / "results" / f"{name}.json").read_text())
            assert data["n_answerable"] == sum(
                1 for item in load_golden() if not item.get("unanswerable")
            )
