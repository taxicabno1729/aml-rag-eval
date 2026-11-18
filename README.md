# aml-rag-eval

A source-grounded retrieval service over AML and on-chain documents, with the
evaluation harness that measures it.

Every answer is quoted from a committed document and cites it. When the corpus
does not cover a question the service refuses instead of improvising — and the
harness scores that refusal as a first-class result, because in compliance work
a confident wrong answer is the expensive failure.

```bash
uv sync --group dev
make eval        # prints the table below, writes results/hybrid.json
make query Q="what is structuring of cash deposits?"
```

## What is measured

| Metric | What it answers |
|---|---|
| recall@k | was the right document in the top k? |
| MRR | how early did it appear? |
| nDCG@10 | same, rank-discounted |
| refusal accuracy | did it decline the 3 unanswerable questions? |
| citation groundedness | is each answer sentence actually in the cited chunk? |

Retrieval correctness and answer grounding are reported separately on purpose.
Folding them into one "accuracy" hides exactly the trade-off this harness exists
to expose.

## Measured results

23 answerable questions, 3 unanswerable, 17 documents / 464 chunks, `k=10`.

| Retriever | recall@1 | recall@5 | recall@10 | MRR | nDCG@10 | refusal | groundedness |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25 (lexical only) | 78.3% | 100.0% | 100.0% | 0.873 | 0.905 | 100% | 100% |
| hybrid (BM25 + MiniLM, RRF) | **91.3%** | 100.0% | 100.0% | **0.957** | **0.968** | 100% | 100% |

Index build time: BM25 0.01 s, hybrid 11.6 s on an M-series laptop.

The hybrid gain is concentrated at rank 1 — lexical retrieval already found the
right document within five, it just did not rank it first. That is the honest
reading of +13 points of recall@1 on a corpus this small.

Reproduce with `make eval` and `make eval-bm25`; results are committed in
`results/hybrid.json` and `results/bm25.json` with per-question outcomes.

## What these numbers do not say

- **Grounding is lexical overlap, not entailment.** A sentence scoring 1.0 is
  provably copied from the cited chunk; that makes it verifiable, not true.
  Nothing here measures whether the source document itself is right.
- **The corpus is 17 documents.** recall@5 and recall@10 are saturated at 100%
  and therefore carry almost no information. The signal is in recall@1 and MRR.
- **No LLM is in the loop for the committed numbers.** Answers are extractive,
  which is what makes them reproducible offline. An optional grounded-generation
  path exists (`answer_with_llm`) and is scored with the same lexical check; it
  is not used by CI, so an API outage cannot change these figures.
- **Refusal is a vocabulary-coverage heuristic**, not entailment. It handles the
  three off-topic probes correctly; a question that shares vocabulary with the
  corpus without being answered by it could still slip through. That error mode
  is named here rather than discovered later.

## Corpus and licences

`corpus/*.md` holds the documents as committed text, each with a header giving
its source URL, retrieval date and licence. Re-fetch with `make corpus`.

- 15 documents from Wikipedia, **CC BY-SA 4.0** — attribution retained in each
  file header and in the citations the service returns.
- 2 documents from ethereum.org.

Nothing is paraphrased or generated: the text is the source text, so a claim in
this README can be checked against the file it cites.

## Design notes

- **Hybrid fusion is rank-based (reciprocal rank fusion), not score-based.**
  BM25 scores and cosine distances are not on a comparable scale; blending them
  numerically would invent a mapping that does not exist.
- **Embeddings are ChromaDB's default ONNX MiniLM**, not sentence-transformers.
  Torch would add ~2 GB for a 17-document corpus and buy nothing. The model is
  downloaded on first hybrid run (~86 MB).
- **Chunk ids are content-hashed**, so the committed results refer to the same
  chunks anyone else gets from the same corpus.
- **No API key is required** for tests, CI, or the committed numbers.

## Layout

```
src/amlrag/corpus.py      load + provenance-aware chunking
src/amlrag/retrieval.py   BM25, dense (Chroma), RRF fusion
src/amlrag/metrics.py     recall / MRR / nDCG / refusal / groundedness
src/amlrag/answer.py      extractive answers with citations, or refusal
src/amlrag/evaluate.py    the harness
src/amlrag/cli.py         aml-eval eval | query
data/golden_set.json      23 answerable + 3 unanswerable questions
results/                  committed measurements, replayable
```

## Status

Working: retrieval, refusal, citing answers, harness, tests, CI.

Not built, and not claimed anywhere: a hosted demo (ChromaDB alongside a server
does not fit Vercel's serverless model cleanly, and a static page pretending to
serve retrieval would be worse than no demo), and an LLM-judge faithfulness
score.
