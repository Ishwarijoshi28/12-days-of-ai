"""Day 1 - Context Engineering: pack a context window under a token budget, by priority.

Token counting here is a crude proxy (~4 chars/token). In production use your model's real tokenizer.
"""


def count_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def pack(blocks: list[dict], budget: int):
    """Greedy pack by priority (lower = more important). Required blocks must fit or we fail loudly."""
    kept, used = [], 0
    for block in sorted(blocks, key=lambda b: b["priority"]):
        cost = count_tokens(block["text"])
        if used + cost <= budget:
            kept.append(block)
            used += cost
        elif block.get("required"):
            raise ValueError(f"required block {block['name']!r} needs {cost} tokens, only {budget - used} left")
    kept.sort(key=lambda b: b["position"])  # reading order: rules first, evidence in the middle, question last
    return kept, used


blocks = [
    {"name": "system_rules", "text": "You are a support agent. Answer only from the provided policy. " * 3, "priority": 0, "position": 0, "required": True},
    {"name": "user_question", "text": "Can I get a refund for a damaged item after 40 days?", "priority": 0, "position": 9, "required": True},
    {"name": "policy_refunds", "text": "Refunds are available within 30 days. Damaged items: contact support. " * 6, "priority": 1, "position": 3},
    {"name": "policy_shipping", "text": "Shipping takes 3 to 7 business days within the country. " * 6, "priority": 3, "position": 4},
    {"name": "history_turn_2", "text": "User asked about delivery times; agent answered 3 to 7 days. " * 4, "priority": 2, "position": 2},
    {"name": "history_turn_1", "text": "User greeted the agent and asked for help with an order. " * 4, "priority": 4, "position": 1},
]

for budget in (400, 150, 90):
    kept, used = pack(blocks, budget)
    print(f"budget={budget:>3} used={used:>3} kept={[b['name'] for b in kept]}")

try:
    pack(blocks, 20)
except ValueError as err:
    print("budget=20  ->", err)
