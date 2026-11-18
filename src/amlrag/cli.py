"""Command line entry point: ``aml-eval``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .evaluate import evaluate


def render_markdown(result: dict) -> str:
    recall = result["recall"]
    ndcg = result["ndcg"]
    lines = [
        f"### {result['retriever']}",
        "",
        f"- corpus: **{result['n_docs']} documents**, {result['n_chunks']} chunks"
        f" (index built in {result['index_seconds']}s)",
        f"- questions: {result['n_answerable']} answerable, "
        f"{result['n_unanswerable']} unanswerable",
        "",
        "| metric | value |",
        "|---|---:|",
        f"| recall@1 | {recall['1']:.1%} |",
        f"| recall@5 | {recall['5']:.1%} |",
        f"| recall@10 | {recall['10']:.1%} |",
        f"| MRR | {result['mrr']:.3f} |",
        f"| nDCG@10 | {ndcg['10']:.3f} |",
        f"| refusal accuracy (unanswerable) | {result['refusal_accuracy']:.1%} |",
        f"| citation groundedness | "
        f"{(result['mean_groundedness'] or 0):.1%} |",
        "",
    ]
    if result["false_refusals"]:
        lines.append(
            "Refused despite a supporting document: "
            + ", ".join(result["false_refusals"])
        )
        lines.append("")
    misses = [
        item for item in result["items"]
        if item["rank_of_first_hit"] is None and item["gold_doc_ids"]
    ]
    if misses:
        lines.append("<details><summary>Retrieval misses</summary>")
        lines.append("")
        for item in misses:
            lines.append(
                f"- **{item['item_id']}** {item['question']} — expected "
                f"`{item['gold_doc_ids'][0]}`, got "
                f"{item['retrieved_doc_ids'][:3]}"
            )
        lines += ["", "</details>"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aml-eval", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("eval", help="run the evaluation harness")
    run.add_argument("--retriever", default="hybrid", choices=["bm25", "hybrid"])
    run.add_argument("--k", type=int, default=10)
    run.add_argument("--out", default=None, help="write JSON results here")
    run.add_argument("--quiet", action="store_true")

    query = sub.add_parser("query", help="answer a single question")
    query.add_argument("question")
    query.add_argument("--retriever", default="hybrid", choices=["bm25", "hybrid"])
    query.add_argument("--k", type=int, default=5)

    args = parser.parse_args(argv)

    if args.command == "query":
        from .answer import answer
        from .corpus import load_corpus
        from .retrieval import build_retriever

        retriever = build_retriever(args.retriever, load_corpus())
        hits = retriever.search(args.question, k=args.k)
        result = answer(args.question, hits)
        print(result.text)
        if result.citations:
            citation = result.citations[0]
            print(f"\nSource: {citation.doc_title} — {citation.source}")
        return 0

    result = evaluate(args.retriever, k=args.k, verbose=not args.quiet)
    print()
    print(render_markdown(result))

    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=2) + "\n")
        print(f"\nwrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
