.PHONY: install eval eval-bm25 eval-hybrid test query clean

install:
	uv sync --group dev

eval: eval-hybrid

eval-hybrid:
	uv run aml-eval eval --retriever hybrid --out results/hybrid.json

eval-bm25:
	uv run aml-eval eval --retriever bm25 --out results/bm25.json

test:
	uv run pytest -q

query:
	@test -n "$(Q)" || (echo 'usage: make query Q="what is structuring?"' && exit 1)
	uv run aml-eval query "$(Q)"

corpus:
	uv run python -m amlrag.fetch_corpus

clean:
	rm -rf .pytest_cache results/*.json.bak
