"""Day 10 - Semantic caching: similarity lookup with namespace isolation, TTL, and a safety guard.

The 'embedding' is character-trigram counts so the example runs offline. It is LEXICAL similarity; a real
system would use an embedding model. The failure mode shown below (near-identical text, different meaning)
exists with real embeddings too.
"""
import math
import re
from collections import Counter


def embed(text: str, n: int = 3) -> Counter:
    t = " " + re.sub(r"\W+", " ", text.lower()).strip() + " "
    return Counter(t[i:i + n] for i in range(len(t) - n + 1))


def cosine(a: Counter, b: Counter) -> float:
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    norm = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return dot / norm if norm else 0.0


def numbers(text: str) -> set:
    return set(re.findall(r"\d+", text))


class SemanticCache:
    def __init__(self, threshold: float = 0.8, ttl: float = 3600, guard_numbers: bool = False):
        self.threshold, self.ttl, self.guard_numbers = threshold, ttl, guard_numbers
        self.entries: list[dict] = []

    def put(self, query: str, answer: str, namespace: str, now: float) -> None:
        self.entries.append({"q": query, "vec": embed(query), "a": answer, "ns": namespace, "t": now})

    def get(self, query: str, namespace: str, now: float):
        vec, best, best_sim = embed(query), None, 0.0
        for e in self.entries:
            if e["ns"] != namespace or now - e["t"] > self.ttl:
                continue  # different tenant/model/prompt-version, or expired: never share
            if self.guard_numbers and numbers(e["q"]) != numbers(query):
                continue  # identifiers must match exactly
            sim = cosine(vec, e["vec"])
            if sim > best_sim:
                best, best_sim = e, sim
        return (best["a"], round(best_sim, 3)) if best and best_sim >= self.threshold else (None, round(best_sim, 3))


for guard in (False, True):
    cache = SemanticCache(guard_numbers=guard)
    cache.put("How do I reset my password?", "Use the 'Forgot password' link.", "tenant-A|model-1|prompt-v3", now=0)
    cache.put("Status of order 1234?", "Order 1234 shipped yesterday.", "tenant-A|model-1|prompt-v3", now=0)
    print(f"--- guard_numbers={guard}")
    for q, ns, now in [
        ("how can i reset my password", "tenant-A|model-1|prompt-v3", 10),
        ("What is your refund policy?", "tenant-A|model-1|prompt-v3", 10),
        ("how do I reset my password", "tenant-B|model-1|prompt-v3", 10),
        ("how do I reset my password", "tenant-A|model-1|prompt-v3", 99999),
        ("Status of order 1235?", "tenant-A|model-1|prompt-v3", 10),
    ]:
        answer, sim = cache.get(q, ns, now)
        print(f"{q!r:<34} ns={ns.split('|')[0]} t={now:<6} sim={sim:<5} -> {'HIT: ' + answer if answer else 'miss'}")
