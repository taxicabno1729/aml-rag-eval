"""
Retrievers.

Two are implemented because the evaluation compares them:

``bm25``   pure-Python lexical retrieval (Okapi BM25)
``hybrid`` BM25 *and* dense embeddings over ChromaDB, fused by reciprocal rank

The hybrid retriever uses ChromaDB's default embedding function (ONNX MiniLM)
on purpose: sentence-transformers would pull in torch for a ~2 GB dependency
that buys nothing on a 17-document corpus.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from .corpus import Chunk, tokenise

K1 = 1.5
B = 0.75


@dataclass
class Hit:
    chunk: Chunk
    score: float
    rank: int


class BM25:
    """Okapi BM25 over chunk text. Deterministic, no dependencies."""

    def __init__(self, chunks: list[Chunk]) -> None:
        self.chunks = chunks
        self.tokens = [tokenise(c.text + " " + c.heading) for c in chunks]
        self.lengths = [len(t) for t in self.tokens]
        self.avg_length = sum(self.lengths) / len(self.lengths) if self.lengths else 0.0
        self.tf = [Counter(t) for t in self.tokens]
        self.doc_freq: Counter[str] = Counter()
        for token_counter in self.tf:
            self.doc_freq.update(token_counter.keys())
        self.n = len(chunks)

    def _idf(self, term: str) -> float:
        df = self.doc_freq.get(term, 0)
        return math.log(1 + (self.n - df + 0.5) / (df + 0.5))

    def search(self, query: str, k: int = 10) -> list[Hit]:
        terms = tokenise(query)
        scored: list[tuple[float, int]] = []
        for index, tf in enumerate(self.tf):
            score = 0.0
            length = self.lengths[index] or 1
            for term in terms:
                freq = tf.get(term, 0)
                if not freq:
                    continue
                idf = self._idf(term)
                score += idf * (freq * (K1 + 1)) / (
                    freq + K1 * (1 - B + B * length / (self.avg_length or 1))
                )
            if score > 0:
                scored.append((score, index))
        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        return [
            Hit(chunk=self.chunks[index], score=score, rank=rank)
            for rank, (score, index) in enumerate(scored[:k], start=1)
        ]


class Dense:
    """ChromaDB-backed dense retrieval using the default ONNX MiniLM embedder."""

    def __init__(self, chunks: list[Chunk], collection_name: str = "aml-corpus") -> None:
        import chromadb

        self.chunks = chunks
        self.client = chromadb.EphemeralClient()
        try:
            self.client.delete_collection(collection_name)
        except Exception:
            pass
        self.collection = self.client.create_collection(
            name=collection_name, metadata={"hnsw:space": "cosine"}
        )
        self.collection.add(
            ids=[c.chunk_id for c in chunks],
            documents=[f"{c.heading}\n{c.text}" for c in chunks],
            metadatas=[{"doc_id": c.doc_id} for c in chunks],
        )
        self._by_id = {c.chunk_id: c for c in chunks}

    def search(self, query: str, k: int = 10) -> list[Hit]:
        result = self.collection.query(query_texts=[query], n_results=k)
        hits: list[Hit] = []
        for rank, (chunk_id, distance) in enumerate(
            zip(result["ids"][0], result["distances"][0]), start=1
        ):
            hits.append(
                Hit(chunk=self._by_id[chunk_id], score=1.0 - float(distance), rank=rank)
            )
        return hits


def reciprocal_rank_fusion(
    ranked_lists: list[list[Hit]], k: int = 10, rrf_k: int = 60
) -> list[Hit]:
    """
    Fuse ranked lists by reciprocal rank.

    Rank-based rather than score-based because BM25 scores and cosine distances
    are not on a comparable scale; normalising them would be a made-up mapping.
    """
    scores: dict[str, float] = {}
    chunks: dict[str, Chunk] = {}
    for ranked in ranked_lists:
        for hit in ranked:
            scores[hit.chunk.chunk_id] = scores.get(hit.chunk.chunk_id, 0.0) + 1.0 / (
                rrf_k + hit.rank
            )
            chunks[hit.chunk.chunk_id] = hit.chunk

    ordered = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))
    return [
        Hit(chunk=chunks[chunk_id], score=score, rank=rank)
        for rank, (chunk_id, score) in enumerate(ordered[:k], start=1)
    ]


class Hybrid:
    """BM25 + dense retrieval, fused with RRF."""

    def __init__(self, chunks: list[Chunk], candidate_k: int = 20) -> None:
        self.bm25 = BM25(chunks)
        self.dense = Dense(chunks)
        self.candidate_k = candidate_k

    def search(self, query: str, k: int = 10) -> list[Hit]:
        lexical = self.bm25.search(query, k=self.candidate_k)
        dense = self.dense.search(query, k=self.candidate_k)
        return reciprocal_rank_fusion([lexical, dense], k=k)


def build_retriever(kind: str, chunks: list[Chunk]):
    if kind == "bm25":
        return BM25(chunks)
    if kind == "hybrid":
        return Hybrid(chunks)
    raise ValueError(f"unknown retriever {kind!r} (choose bm25 or hybrid)")
