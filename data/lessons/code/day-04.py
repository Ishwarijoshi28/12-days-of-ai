"""Day 4 - Evals: a tiny harness with two scorers and a bootstrap confidence interval."""
import random

CASES = [
    {"input": "2+2", "expected": "4"},
    {"input": "capital of France", "expected": "Paris"},
    {"input": "3*7", "expected": "21"},
    {"input": "sqrt(81)", "expected": "9"},
    {"input": "10/4", "expected": "2.5"},
    {"input": "largest planet", "expected": "Jupiter"},
    {"input": "7-10", "expected": "-3"},
    {"input": "capital of Japan", "expected": "Tokyo"},
]
ANSWERS = {"2+2": "4", "capital of France": "Paris", "3*7": "21", "sqrt(81)": "8", "10/4": "2.5",
           "largest planet": "jupiter", "7-10": "-3", "capital of Japan": "Tokyo"}


def system_under_test(prompt: str) -> str:  # stand-in for your model/agent; deliberately imperfect
    return ANSWERS[prompt]


SCORERS = {
    "exact": lambda out, exp: out == exp,
    "normalized": lambda out, exp: out.strip().lower() == exp.strip().lower(),
}


def bootstrap_ci(scores: list[int], n_resamples: int = 2000, seed: int = 0):
    rng = random.Random(seed)  # fixed seed: the eval itself must be reproducible
    means = sorted(sum(rng.choices(scores, k=len(scores))) / len(scores) for _ in range(n_resamples))
    return means[int(0.025 * n_resamples)], means[int(0.975 * n_resamples) - 1]


outputs = [(case, system_under_test(case["input"])) for case in CASES]
for name, scorer in SCORERS.items():
    scores = [int(scorer(out, case["expected"])) for case, out in outputs]
    low, high = bootstrap_ci(scores)
    print(f"{name:<10} pass_rate={sum(scores) / len(scores):.2f}  95% CI=[{low:.2f}, {high:.2f}]  n={len(scores)}")

print("failures (normalized):", [c["input"] for c, out in outputs if not SCORERS["normalized"](out, c["expected"])])
