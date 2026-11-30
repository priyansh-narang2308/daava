"""Hybrid retrieval: BM25 + dense (SIE embed) fused with RRF, optional SIE rerank.

    idx = HybridIndex(docs)                 # docs: [{"id":..., "text":..., ...}]
    hits = idx.search("query", k=5)         # [{"id","text","score","why":{bm25_rank,dense_rank,rerank}}]

Every stage can be switched off for ablations: HybridIndex(docs, dense=False, rerank=False).
Phase 3 baseline (36 fictional docs): BM25 NDCG@5 0.716 but Devanagari Recall@5 0.292,
which is the gap dense multilingual embeddings are meant to close (local R1 measures it).
"""
from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

from .sie import P

_TOK = re.compile(r"\w+", re.UNICODE)


def tokens(s: str) -> list[str]:
    return [t.lower() for t in _TOK.findall(s)]


class BM25:
    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.docs = [tokens(t) for t in texts]
        self.k1, self.b = k1, b
        self.avg = sum(map(len, self.docs)) / max(1, len(self.docs))
        df = Counter(w for d in self.docs for w in set(d))
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}
        self.tf = [Counter(d) for d in self.docs]

    def scores(self, query: str) -> np.ndarray:
        q = tokens(query)
        out = np.zeros(len(self.docs))
        for i, (tf, d) in enumerate(zip(self.tf, self.docs)):
            norm = self.k1 * (1 - self.b + self.b * len(d) / (self.avg or 1))
            out[i] = sum(self.idf.get(w, 0) * tf[w] * (self.k1 + 1) / (tf[w] + norm) for w in q if w in tf)
        return out


def rrf(rankings: list[list[int]], k: int = 60) -> dict[int, float]:
    s: dict[int, float] = {}
    for r in rankings:
        for pos, i in enumerate(r):
            s[i] = s.get(i, 0) + 1 / (k + pos + 1)
    return s


class HybridIndex:
    def __init__(self, docs: list[dict], text_key: str = "text", dense: bool = True, rerank: bool = True,
                 perception=None):
        self.docs, self.key = docs, text_key
        self.use_dense, self.use_rerank = dense, rerank
        self.P = perception or P
        texts = [d[text_key] for d in docs]
        self.bm25 = BM25(texts)
        self.vecs = None
        if dense and docs:
            v = self.P.embed(texts)
            self.vecs = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)

    def search(self, query: str, k: int = 5, pool: int = 20) -> list[dict]:
        if not self.docs:
            return []
        bm = self.bm25.scores(query)
        bm_rank = [i for i in np.argsort(-bm) if bm[i] > 0][:pool]
        rankings, dense_rank = [bm_rank], []
        if self.vecs is not None:
            q = self.P.embed([query], is_query=True)[0]
            ds = self.vecs @ (q / (np.linalg.norm(q) + 1e-9))
            dense_rank = list(np.argsort(-ds)[:pool])
            rankings.append(dense_rank)
        fused = rrf(rankings)
        cand = sorted(fused, key=lambda i: -fused[i])[:pool]
        rr = {}
        if self.use_rerank and cand:
            order = self.P.rerank(query, [self.docs[i][self.key] for i in cand])
            rr = {cand[j]: s for j, s in order}
            cand = [cand[j] for j, _ in order]
        out = []
        for i in cand[:k]:
            d = dict(self.docs[i])
            d["score"] = round(float(rr.get(i, fused[i])), 4)
            d["why"] = {"bm25_rank": bm_rank.index(i) + 1 if i in bm_rank else None,
                        "dense_rank": dense_rank.index(i) + 1 if i in dense_rank else None,
                        "rerank": round(float(rr[i]), 4) if i in rr else None}
            out.append(d)
        return out


def cluster(texts: list[str], threshold: float = 0.75, perception=None) -> list[list[int]]:
    """Greedy single-link grouping by cosine similarity of SIE embeddings (alerts, duplicate
    tickets, messages in one thread). Returns groups of indices. Calibrate threshold on labelled data."""
    if not texts:
        return []
    v = (perception or P).embed(texts)
    v = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
    sim = v @ v.T
    parent = list(range(len(texts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if sim[i, j] >= threshold:
                parent[find(i)] = find(j)
    groups: dict[int, list[int]] = {}
    for i in range(len(texts)):
        groups.setdefault(find(i), []).append(i)
    return sorted(groups.values(), key=lambda g: (-len(g), g[0]))
