"""
Fetch the evaluation corpus.

Every document is written as markdown with a provenance header (source URL,
retrieval date, licence). Nothing is paraphrased or generated: the text is the
source text, so the corpus stays auditable.

    uv run python -m amlrag.fetch_corpus

Wikipedia extracts come from the MediaWiki API under CC BY-SA 4.0.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

CORPUS_DIR = Path(__file__).resolve().parents[2] / "corpus"
USER_AGENT = "aml-rag-eval/0.1 (portfolio evaluation corpus; contact: aniket.smazumdar@gmail.com)"

WIKI_TITLES = [
    "Money laundering",
    "Know your customer",
    "Customer due diligence",
    "Suspicious activity report",
    "Financial Action Task Force",
    "Office of Foreign Assets Control",
    "Beneficial ownership",
    "Shell corporation",
    "Structuring",
    "Politically exposed person",
    "Cryptocurrency and crime",
    "Tornado Cash",
    "Bitcoin",
    "Chainalysis",
    "Wire transfer",
    "International sanctions",
]

ETHEREUM_PAGES = [
    ("ethereum-transactions", "https://ethereum.org/en/developers/docs/transactions/"),
    ("ethereum-accounts", "https://ethereum.org/en/developers/docs/accounts/"),
]


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def _strip_html(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", html)
    html = re.sub(r"(?is)<[^>]+>", " ", html)
    text = re.sub(r"&nbsp;?", " ", html)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def fetch_wikipedia() -> list[Path]:
    written = []
    for title in WIKI_TITLES:
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "prop": "extracts",
                "explaintext": "1",
                "format": "json",
                "redirects": "1",
                "titles": title,
            }
        )
        payload = json.loads(_get(f"https://en.wikipedia.org/w/api.php?{params}"))
        pages = payload["query"]["pages"]
        page = next(iter(pages.values()))
        if "extract" not in page:
            print(f"skip (no extract): {title}")
            continue

        text = page["extract"]
        slug = _slug(page.get("title", title))
        path = CORPUS_DIR / f"{slug}.md"
        path.write_text(
            f"""---
title: {page.get('title', title)}
source: https://en.wikipedia.org/wiki/{urllib.parse.quote(page.get('title', title).replace(' ', '_'))}
retrieved: {date.today().isoformat()}
licence: CC BY-SA 4.0
publisher: Wikipedia
---

{text}
""",
            encoding="utf-8",
        )
        written.append(path)
        print(f"wrote {path.name} ({len(text)} chars)")
    return written


def fetch_ethereum() -> list[Path]:
    written = []
    for slug, url in ETHEREUM_PAGES:
        try:
            html = _get(url)
        except Exception as exc:  # pragma: no cover - network dependent
            print(f"skip (fetch failed) {url}: {exc}")
            continue
        text = _strip_html(html)
        # Keep the main body only: the page repeats navigation text otherwise.
        start = text.find("Transactions")
        if start > 0:
            text = text[start:]
        text = text[:40000]
        path = CORPUS_DIR / f"{slug}.md"
        path.write_text(
            f"""---
title: ethereum.org — {slug.replace('-', ' ')}
source: {url}
retrieved: {date.today().isoformat()}
licence: ethereum.org website content (see site terms)
publisher: Ethereum Foundation
---

{text}
""",
            encoding="utf-8",
        )
        written.append(path)
        print(f"wrote {path.name} ({len(text)} chars)")
    return written


def main() -> None:
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    docs = fetch_wikipedia() + fetch_ethereum()
    print(f"\n{len(docs)} documents in {CORPUS_DIR}")


if __name__ == "__main__":
    main()
