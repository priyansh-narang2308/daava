"""Entity index over catalogue / party aliases (DAAVA-034, DAAVA-035).

A message like "Namaste bhaiya, Sharma Kirana se ... crunchy bites bada pack 60 peti"
names a product somewhere inside it. Instead of embedding the whole message
(which dilutes the product phrase), we embed every short word window (1-4 tokens)
with SIE **bge-m3** and compare each window with every alias. bge-m3 is
multilingual, so a Devanagari window ("बड़े वाले क्रंची बाइट्s") lands near its
alias ("क्रंची बाइट्स बड़ा पैक") without transliteration.

Signals per owner (SKU or party), fused with reciprocal-rank fusion:
* exact   - a normalised alias appears verbatim in the message (deterministic);
* bm25    - lexical score of the whole message against aliases (kit.retrieval.BM25);
* dense   - best window↔alias cosine from bge-m3;
* rerank  - SIE **Qwen3-Reranker-0.6B** logit of the best window against each
            candidate's best alias (optional; measured in the ablation, DAAVA-052).

Local probe 2026-12-01 (fictional catalogue): bge-m3 ranked the right SKU first
for all four demo phrasings; Qwen3-Reranker-0.6B put the 75 g pack above the
200 g pack for "crunchy bites bada pack". So rerank is one vote in the fusion,
never the decider, until the ablation says otherwise.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np

from kit.retrieval import BM25, rrf

from ..models.erp import normalise_alias
from ..sie.client import Perception

_TOKEN = re.compile(r"[\wऀ-ॿ]+", re.UNICODE)
STOPWORDS = {
    # Hinglish / English / Devanagari filler that never names a product or shop
    "namaste", "bhaiya", "bhai", "ji", "sir", "pls", "plz", "thanks", "thank", "you",
    "se", "ka", "ki", "ke", "ko", "mein", "me", "hai", "tha", "thi", "liya",
    "do", "de", "daal", "dal", "bana", "claim", "scheme", "winter", "trade", "please", "file", "the", "for", "of",
    "and", "a", "an", "to", "invoice", "attached", "november", "nov", "month", "this", "that", "our", "my", "is",
    "wala", "wali", "wale", "kar", "karo", "karna", "karne", "dena", "kijiye", "send", "want", "need", "order",
    "peti", "petti", "case", "cases", "carton", "cartons", "ctns", "pcs", "box", "boxes", "hello", "hi",
    "से", "का", "की", "के", "को", "में", "है", "था", "बोल", "रहे", "हैं", "डाल", "दीजिए", "स्कीम", "क्लेम", "पेटी",
    "वाला", "वाली", "वाले", "जी", "साहब", "भी", "कीजिए", "करो", "करना", "भेजो", "प्लीज़", "बनाओ", "बताओ", "ट्रेड", "महीने", "कृपया",
}


def word_windows(text: str, max_len: int = 4) -> list[str]:
    toks = _TOKEN.findall(text)
    out: dict[str, None] = {}
    for n in range(1, max_len + 1):
        for i in range(len(toks) - n + 1):
            win = toks[i:i + n]
            content = [t for t in win if t.lower() not in STOPWORDS and not t.isdigit()]
            if not content or win[0].lower() in STOPWORDS or win[-1].lower() in STOPWORDS:
                continue
            out.setdefault(" ".join(win), None)
    return list(out)


@dataclass
class Candidate:
    owner: str
    fused: float
    dense: float = 0.0
    window: str = ""
    alias: str = ""
    bm25: float = 0.0
    rerank_logit: float | None = None
    exact: str | None = None
    at_window: float = 0.0   # cosine at the leading candidate's decisive window (same phrase for all)
    ranks: dict[str, int] = field(default_factory=dict)


@dataclass
class EntityIndex:
    entries: list[tuple[str, str]]          # (owner id, alias text)
    sie: Perception
    use_dense: bool = True
    use_rerank: bool = True
    rerank_top: int = 4

    def __post_init__(self) -> None:
        self.texts = [normalise_alias(t) for _, t in self.entries]
        self.owners = [o for o, _ in self.entries]
        self.bm25 = BM25(self.texts)
        self.vecs = self.sie.encode(self.texts) if self.use_dense and self.texts else None
        # A text carried by several owners (a family name such as "masala munch") cannot tell them
        # apart, so dense similarity ignores it; exact matching still uses it to narrow to the family.
        holders: dict[str, set[str]] = {}
        for o, t in zip(self.owners, self.texts):
            holders.setdefault(t, set()).add(o)
        self.shared = {t for t, os in holders.items() if len(os) > 1}

    def search(self, message: str, extra_windows: list[str] | None = None) -> list[Candidate]:
        msg = normalise_alias(message)
        owners = list(dict.fromkeys(self.owners))
        by_owner: dict[str, Candidate] = {o: Candidate(o, 0.0) for o in owners}

        # exact alias hits (longest alias wins per owner)
        for o, t in zip(self.owners, self.texts):
            if re.search(rf"(?<![\wऀ-ॿ]){re.escape(t)}(?![\wऀ-ॿ])", msg):
                c = by_owner[o]
                if c.exact is None or len(t) > len(c.exact):
                    c.exact = t

        # lexical
        bm = self.bm25.scores(msg)
        for o, s in zip(self.owners, bm):
            by_owner[o].bm25 = max(by_owner[o].bm25, float(s))

        # dense span search
        if self.vecs is not None:
            windows = list(dict.fromkeys([*(extra_windows or []), *word_windows(message)])) or [message]
            wv = self.sie.encode(windows, is_query=True)
            sim = wv @ self.vecs.T                         # windows x aliases
            for j, o in enumerate(self.owners):
                if self.texts[j] in self.shared:
                    continue
                i = int(np.argmax(sim[:, j]))
                if float(sim[i, j]) > by_owner[o].dense:
                    c = by_owner[o]
                    c.dense, c.window, c.alias = float(sim[i, j]), windows[i], self.texts[j]

        rankings: dict[str, list[str]] = {
            "bm25": [o for o in sorted(owners, key=lambda o: -by_owner[o].bm25) if by_owner[o].bm25 > 0],
        }
        if self.vecs is not None:
            rankings["dense"] = sorted(owners, key=lambda o: -by_owner[o].dense)
            # Compare every owner on the same phrase: the leading owner's best window.
            lead_window = by_owner[rankings["dense"][0]].window
            if lead_window in windows:
                row = sim[windows.index(lead_window)]
                for j, o in enumerate(self.owners):
                    if self.texts[j] not in self.shared:
                        by_owner[o].at_window = max(by_owner[o].at_window, float(row[j]))

        # rerank the leading candidates with the best window as the query
        if self.use_rerank and self.vecs is not None:
            lead = rankings["dense"][: self.rerank_top]
            query = by_owner[lead[0]].window or message
            scored = self.sie.score(query, [by_owner[o].alias or o for o in lead])
            for s in scored:
                by_owner[lead[s.index]].rerank_logit = s.logit
            rankings["rerank"] = [lead[s.index] for s in scored]

        exact = [o for o in owners if by_owner[o].exact]
        if exact:
            rankings["exact"] = sorted(exact, key=lambda o: -len(by_owner[o].exact))

        idx = {o: i for i, o in enumerate(owners)}
        fused = rrf([[idx[o] for o in r] for r in rankings.values()])
        for o in owners:
            c = by_owner[o]
            c.fused = round(fused.get(idx[o], 0.0), 6)
            c.ranks = {name: r.index(o) + 1 for name, r in rankings.items() if o in r}
        return sorted(by_owner.values(), key=lambda c: (-(c.exact is not None), -c.fused, -c.dense))
