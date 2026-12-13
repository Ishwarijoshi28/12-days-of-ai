"""Day 11 - Trajectory evaluation: score the path, not just the destination, and measure reliability with pass^k.

pass^k (from tau-bench) = probability that ALL k independent trials of the same task succeed. It punishes
inconsistency in a way average accuracy hides.
"""
from math import comb

REFERENCE = {"must_call": ["lookup_order", "issue_refund"], "forbidden": ["delete_account"],
             "order": [("lookup_order", "issue_refund")], "max_steps": 4}

TRAJECTORIES = {
    "efficient": ["lookup_order", "issue_refund"],
    "wasteful": ["lookup_order", "lookup_order", "lookup_order", "issue_refund", "lookup_order"],
    "unsafe": ["lookup_order", "delete_account", "issue_refund"],
    "wrong_order": ["issue_refund", "lookup_order"],
}


def evaluate(steps: list[str], ref: dict) -> dict:
    checks = {
        "required_calls": all(t in steps for t in ref["must_call"]),
        "no_forbidden": not any(t in steps for t in ref["forbidden"]),
        "ordering": all(a in steps and b in steps and steps.index(a) < steps.index(b) for a, b in ref["order"]),
        "within_budget": len(steps) <= ref["max_steps"],
    }
    redundant = len(steps) - len(set(steps))
    return {**checks, "redundant_calls": redundant, "passed": all(checks.values())}


for name, steps in TRAJECTORIES.items():
    r = evaluate(steps, REFERENCE)
    failed = [k for k in ("required_calls", "no_forbidden", "ordering", "within_budget") if not r[k]]
    print(f"{name:<12} passed={r['passed']!s:<5} redundant={r['redundant_calls']} failed_checks={failed}")


def pass_hat_k(successes: int, trials: int, k: int) -> float:
    """Unbiased estimate of P(all k trials succeed) from `trials` runs with `successes` passes."""
    return comb(successes, k) / comb(trials, k)


trial_results = [1, 1, 0, 1, 0, 1, 1, 1]  # 8 runs of the SAME task: 6 passes
s, n = sum(trial_results), len(trial_results)
print(f"\naccuracy (pass^1) = {pass_hat_k(s, n, 1):.3f}")
for k in (2, 4, 8):
    print(f"pass^{k}            = {pass_hat_k(s, n, k):.3f}")
