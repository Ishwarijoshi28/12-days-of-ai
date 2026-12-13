"""Day 7 - Agentic memory: retrieval scored by relevance + recency + importance (the three factors used by
the Generative Agents paper). Relevance here is word overlap; in production use embeddings."""
import re
from dataclasses import dataclass


def words(text: str) -> set:
    """Lowercased word set with a crude plural/3rd-person stem ('restaurants' -> 'restaurant')."""
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", text.lower())}


@dataclass
class Memory:
    text: str
    importance: float  # 1 (trivial) .. 10 (critical); in practice often assigned by an LLM at write time
    created_at: float  # hours


class MemoryStore:
    def __init__(self, half_life_hours: float = 24.0, weights=(1.0, 0.25, 0.5)):
        self.items: list[Memory] = []
        self.half_life = half_life_hours
        self.w_rel, self.w_rec, self.w_imp = weights

    def add(self, text: str, importance: float, now: float) -> None:
        self.items.append(Memory(text, importance, now))

    def score(self, memory: Memory, query: str, now: float) -> float:
        q, m = words(query), words(memory.text)
        relevance = len(q & m) / len(q | m) if q | m else 0.0  # Jaccard overlap
        recency = 0.5 ** ((now - memory.created_at) / self.half_life)
        return self.w_rel * relevance + self.w_rec * recency + self.w_imp * (memory.importance / 10)

    def retrieve(self, query: str, now: float, k: int = 2):
        ranked = sorted(self.items, key=lambda m: self.score(m, query, now), reverse=True)
        return [(round(self.score(m, query, now), 3), m.text) for m in ranked[:k]]


store = MemoryStore()
store.add("User is allergic to peanuts", importance=10, now=0)
store.add("User asked about weather in Pune", importance=2, now=70)
store.add("User prefers vegetarian restaurants", importance=7, now=10)
store.add("User said hello", importance=1, now=71)

now = 72  # hours since start
for query in ("which vegetarian restaurant should I pick for dinner", "what food should I avoid ordering"):
    print(query)
    for score, text in store.retrieve(query, now, k=2):
        print(f"   {score:.3f}  {text}")
