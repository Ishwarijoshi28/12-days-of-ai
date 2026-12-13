"""Day 2 - Tool calling: a registry that validates model-proposed calls before executing anything.

The 'model' is a scripted list of calls so the example runs offline. A real model emits the same shape:
a tool name plus a JSON arguments object that YOUR code must treat as untrusted input.
"""
import json

TOOLS: dict[str, dict] = {}


def tool(name: str, description: str, params: dict):
    def register(fn):
        TOOLS[name] = {"fn": fn, "description": description, "params": params}
        return fn
    return register


@tool("get_weather", "Current temperature for a city", {"city": str})
def get_weather(city):
    return {"city": city, "temp_c": {"Mumbai": 31, "Pune": 27}.get(city, 20)}


@tool("add", "Add two numbers", {"a": float, "b": float})
def add(a, b):
    return {"sum": a + b}


def type_ok(value, expected) -> bool:
    if isinstance(value, bool):
        return expected is bool
    if expected is float:
        return isinstance(value, (int, float))
    return isinstance(value, expected)


def execute(call: dict) -> dict:
    """Never raises: failures become structured results the model can read and recover from."""
    spec = TOOLS.get(call.get("name"))
    if spec is None:
        return {"error": f"unknown tool {call.get('name')!r}", "available_tools": sorted(TOOLS)}
    args = call.get("arguments", {})
    missing = [k for k in spec["params"] if k not in args]
    unexpected = [k for k in args if k not in spec["params"]]
    if missing or unexpected:
        return {"error": "invalid arguments", "missing": missing, "unexpected": unexpected}
    for key, expected in spec["params"].items():
        if not type_ok(args[key], expected):
            return {"error": f"argument {key!r} must be {expected.__name__}, got {type(args[key]).__name__}"}
    try:
        return spec["fn"](**args)
    except Exception as exc:  # tool bugs must not crash the agent loop
        return {"error": f"tool raised {type(exc).__name__}: {exc}"}


proposed_calls = [
    {"name": "get_weather", "arguments": {"city": "Mumbai"}},
    {"name": "add", "arguments": {"a": 2, "b": 3.5}},
    {"name": "add", "arguments": {"a": "2", "b": 3}},
    {"name": "get_weather", "arguments": {"town": "Pune"}},
    {"name": "teleport", "arguments": {}},
]
transcript = []
for call in proposed_calls:
    result = execute(call)
    transcript.append({"role": "tool", "name": call["name"], "content": json.dumps(result)})
    print(f"{call['name']:<12} -> {result}")
