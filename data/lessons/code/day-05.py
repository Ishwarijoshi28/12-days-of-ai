"""Day 5 - Observability: a minimal tracer producing parent/child spans with attributes and errors.

Uses a fake counter clock so the printed timings are deterministic. Swap in time.perf_counter() and an
OpenTelemetry exporter for real use.
"""
import contextvars
import functools
import itertools

_clock = itertools.count(0, 5)  # fake milliseconds
_current: contextvars.ContextVar = contextvars.ContextVar("current_span", default=None)
SPANS: list[dict] = []


def annotate(**attrs):
    SPANS[_current.get() - 1]["attrs"].update(attrs)


def traced(name: str):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            span = {"id": len(SPANS) + 1, "name": name, "parent": _current.get(), "start": next(_clock), "error": None, "attrs": {}}
            SPANS.append(span)
            token = _current.set(span["id"])
            try:
                return fn(*args, **kwargs)
            except Exception as exc:
                span["error"] = f"{type(exc).__name__}: {exc}"
                raise
            finally:
                span["end"] = next(_clock)
                _current.reset(token)
        return wrapper
    return decorate


@traced("llm.call")
def llm(prompt: str) -> str:
    annotate(model="demo-model", prompt_tokens=len(prompt) // 4, completion_tokens=12)
    if "boom" in prompt:
        raise TimeoutError("upstream timeout")
    return "ok"


@traced("tool.search")
def search(query: str) -> list:
    annotate(query=query, hits=1)
    return ["doc-1"]


@traced("agent.run")
def agent(question: str) -> None:
    search(question)
    llm("answer using docs: " + question)
    try:
        llm("boom")
    except TimeoutError:
        annotate(degraded=True)  # we handled it, but the trace must still show what happened


agent("refund policy")


def depth(span: dict) -> int:
    return 0 if span["parent"] is None else 1 + depth(SPANS[span["parent"] - 1])


for span in SPANS:
    status = f"ERROR {span['error']}" if span["error"] else "ok"
    print(f"{'  ' * depth(span)}{span['name']:<12} {span['end'] - span['start']:>3}ms  {status}  {span['attrs']}")
