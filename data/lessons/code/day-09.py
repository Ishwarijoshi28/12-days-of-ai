"""Day 9 - Inference-time scaling: how accuracy changes with N samples per problem.

Simulation (no model needed): each problem has its own per-sample success probability. Wrong samples land on
one of 5 distractor answers. We compare single-sample accuracy, majority voting (self-consistency), and an
oracle 'pass@N' (any sample correct) which is what a perfect verifier could reach.
"""
import random
from collections import Counter

rng = random.Random(7)
N_PROBLEMS = 3000
problem_p = [rng.uniform(0.05, 0.85) for _ in range(N_PROBLEMS)]  # per-sample correctness, varies by difficulty


def sample(p: float) -> str:
    return "correct" if rng.random() < p else f"wrong-{rng.randrange(5)}"


def majority(answers: list) -> str:
    return Counter(answers).most_common(1)[0][0]  # ties resolved by first-seen order


print(f"{'N':>3}  {'single':>7}  {'majority':>8}  {'pass@N (oracle)':>15}")
for n in (1, 3, 5, 9, 17, 33):
    maj_hits = oracle_hits = single_hits = 0
    for p in problem_p:
        answers = [sample(p) for _ in range(n)]
        single_hits += answers[0] == "correct"
        maj_hits += majority(answers) == "correct"
        oracle_hits += "correct" in answers
    print(f"{n:>3}  {single_hits / N_PROBLEMS:>7.3f}  {maj_hits / N_PROBLEMS:>8.3f}  {oracle_hits / N_PROBLEMS:>15.3f}")
