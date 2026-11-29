"""Okapi BM25 implemented from scratch.

    score(q, d) = sum over query terms t of
        idf(t) * tf(t,d) * (k1 + 1) / ( tf(t,d) + k1 * (1 - b + b * |d| / avgdl) )

    idf(t) = ln( 1 + (N - n_t + 0.5) / (n_t + 0.5) )      (the non-negative Lucene form)

k1 controls term-frequency saturation, b controls length normalisation.
"""
import math
from collections import Counter, defaultdict

from .config import CFG
from .text import tokenize


class BM25:
    def __init__(self, documents, k1=CFG.bm25_k1, b=CFG.bm25_b):
        self.k1, self.b = k1, b
        self.n_docs = len(documents)
        self.doc_len = []
        self.postings = defaultdict(list)  # term -> [(doc_idx, tf)]
        for i, doc in enumerate(documents):
            tokens = tokenize(doc)
            self.doc_len.append(len(tokens))
            for term, tf in Counter(tokens).items():
                self.postings[term].append((i, tf))
        self.avgdl = sum(self.doc_len) / max(self.n_docs, 1)
        self.idf = {
            t: math.log(1 + (self.n_docs - len(p) + 0.5) / (len(p) + 0.5))
            for t, p in self.postings.items()
        }

    def scores(self, query):
        """Sparse scores {doc_idx: score} for documents sharing at least one query term."""
        acc = defaultdict(float)
        for term in set(tokenize(query)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, tf in self.postings[term]:
                norm = self.k1 * (1 - self.b + self.b * self.doc_len[i] / self.avgdl)
                acc[i] += idf * tf * (self.k1 + 1) / (tf + norm)
        return acc

    def search(self, query, k=10):
        ranked = sorted(self.scores(query).items(), key=lambda kv: (-kv[1], kv[0]))
        return ranked[:k]
