"""Independent, file-level BM25 reference baseline for retrieval evaluations."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from pathlib import Path


def _terms(text: str) -> list[str]:
    """Split words, snake_case and camelCase equally in documents and queries.

    No search-engine vocabulary, stemming, stopwords, or patch labels are used.
    Paths are indexed alongside complete source bodies.
    """
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return re.findall(r"[^\W_]+", text.casefold())


class BM25Baseline:
    """Okapi BM25 with positive IDF, k1=1.2, b=0.75 and binary query TF.

    IDF is log(1 + (N - df + 0.5) / (df + 0.5)). Scores use
    IDF * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl)).
    Empty documents count toward N and avgdl. Only positive matches are returned;
    ties use relative path order. This is not a Lucene implementation.
    """

    name = "file_bm25"
    k1 = 1.2
    b = 0.75
    tokenizer = "Unicode words; snake/camel/acronym split; casefold; no stopwords"

    def __init__(self, root: Path, paths: list[Path]):
        self.postings: dict[str, list[tuple[str, int]]] = defaultdict(list)
        self.lengths: dict[str, int] = {}
        for path in sorted(set(paths)):
            name = path.relative_to(root).as_posix()
            counts = Counter(_terms(name + "\n" + path.read_text(
                encoding="utf-8", errors="replace",
            )))
            self.lengths[name] = sum(counts.values())
            for term, count in counts.items():
                self.postings[term].append((name, count))
        self.document_count = len(self.lengths)
        self.average_length = (
            sum(self.lengths.values()) / self.document_count if self.document_count else 0.0
        )

    def search(self, query: str, limit: int) -> list[str]:
        if limit <= 0 or not self.average_length:
            return []
        scores: dict[str, float] = defaultdict(float)
        for term in sorted(set(_terms(query))):
            postings = self.postings.get(term, [])
            if not postings:
                continue
            idf = math.log1p((self.document_count - len(postings) + 0.5)
                            / (len(postings) + 0.5))
            for name, frequency in postings:
                normalizer = self.k1 * (
                    1 - self.b + self.b * self.lengths[name] / self.average_length
                )
                scores[name] += idf * frequency * (self.k1 + 1) / (frequency + normalizer)
        return sorted(scores, key=lambda name: (-scores[name], name))[:limit]
