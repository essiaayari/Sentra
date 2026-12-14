"""Offline lexical retrieval (BM25-style) from a small original policy corpus."""
import json
import math
import re
from collections import Counter
from importlib.resources import files

def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())

class PolicyRetriever:
    def __init__(self):
        self.docs = json.loads(files("sentra").joinpath("data/policies.json").read_text(encoding="utf-8"))
        self.tokens = [Counter(tokenize(d["title"] + " " + d["category"].replace("_", " ") + " " + d["text"])) for d in self.docs]
        self.avg_len = sum(sum(c.values()) for c in self.tokens) / len(self.tokens)
        self.df = Counter(t for doc in self.tokens for t in doc)

    def retrieve(self, query: str, category: str = "", k: int = 2) -> list[dict[str, str]]:
        terms = set(tokenize(query + " " + category.replace("_", " ")))
        scores = []
        for doc, counts in zip(self.docs, self.tokens):
            length = sum(counts.values())
            score = 0.0
            for t in terms:
                f = counts[t]
                if f:
                    idf = math.log(1 + (len(self.docs) - self.df[t] + 0.5) / (self.df[t] + 0.5))
                    score += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * length / self.avg_len))
            if doc["category"] == category:
                score += 10
            scores.append((score, doc))
        return [doc for score, doc in sorted(scores, key=lambda x: (-x[0], x[1]["id"]))[:max(0,k)] if score > 0]
