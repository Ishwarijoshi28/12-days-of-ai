"""Day 3 - Multi-agent orchestration: orchestrator-worker with isolated workers and partial-failure handling.

Workers here are plain functions standing in for LLM sub-agents. The orchestration pattern is the point:
fan out, give each worker only its own slice of context, collect results, survive a failed worker.
"""
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError, as_completed

TICKETS_BY_TOPIC = {
    "billing": "refund refund invoice late fee",
    "shipping": "delay carrier refund tracking",
    "auth": None,  # simulates a data source that is down
    "inventory": "stock stock stock",  # simulates a worker that hangs (see SLOW below)
    "product": "bug crash refund feature",
}


SLOW = {"inventory": 2.0}  # seconds of simulated stall


def worker(topic: str, text: str | None) -> dict:
    time.sleep(SLOW.get(topic, 0))
    if text is None:
        raise RuntimeError(f"no data available for {topic!r}")
    words = text.split()
    return {"topic": topic, "words": len(words), "refund_mentions": words.count("refund")}


def orchestrate(tasks: dict, timeout: float = 0.5) -> dict:
    results, failures = [], []
    pool = ThreadPoolExecutor(max_workers=4)
    pending = {pool.submit(worker, topic, text): topic for topic, text in tasks.items()}
    try:
        # The timeout must be on as_completed: result(timeout=...) on an already-finished future never waits.
        for future in as_completed(list(pending), timeout=timeout):
            topic = pending.pop(future)
            try:
                results.append(future.result())
            except Exception as exc:
                failures.append({"topic": topic, "error": str(exc)})
    except TimeoutError:
        failures += [{"topic": topic, "error": "timed out"} for topic in pending.values()]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)  # threads cannot be killed; we just stop waiting
    results.sort(key=lambda r: r["topic"])  # deterministic merge order regardless of finish order
    return {
        "results": results,
        "failures": failures,
        "total_refund_mentions": sum(r["refund_mentions"] for r in results),
        "complete": not failures,
    }


report = orchestrate(TICKETS_BY_TOPIC)
for row in report["results"]:
    print(row)
print("failures:", report["failures"])
print("total refund mentions:", report["total_refund_mentions"], "| complete:", report["complete"])
