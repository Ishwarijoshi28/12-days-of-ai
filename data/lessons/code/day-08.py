"""Day 8 - MCP: a minimal Model Context Protocol server speaking JSON-RPC 2.0 over stdio, plus a client that
spawns it. This is a teaching subset (initialize, tools/list, tools/call) - use an official SDK for real servers.

Run:  python day-08.py        (client mode; it launches this same file with --serve as the server)
"""
import itertools
import json
import subprocess
import sys

PROTOCOL_VERSION = "2025-06-18"  # servers/clients negotiate; check the spec for current versions

TOOLS = {
    "word_count": {
        "description": "Count the words in a piece of text",
        "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
        "fn": lambda args: str(len(args["text"].split())),
    }
}


def handle(msg: dict):
    request_id = msg.get("id")
    if request_id is None:
        return None  # notifications never get a response

    def result(value):
        return {"jsonrpc": "2.0", "id": request_id, "result": value}

    def error(code, message):
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}

    method = msg.get("method")
    if method == "initialize":
        return result({"protocolVersion": PROTOCOL_VERSION, "capabilities": {"tools": {}},
                       "serverInfo": {"name": "demo-server", "version": "0.1.0"}})
    if method == "tools/list":
        return result({"tools": [{"name": n, "description": t["description"], "inputSchema": t["inputSchema"]}
                                 for n, t in TOOLS.items()]})
    if method == "tools/call":
        params = msg.get("params") or {}
        tool = TOOLS.get(params.get("name"))
        if tool is None:
            return error(-32602, f"unknown tool: {params.get('name')!r}")  # protocol-level error
        try:
            text, is_error = tool["fn"](params.get("arguments") or {}), False
        except Exception as exc:  # tool-level failure: reported in the result so the model can see it
            text, is_error = f"{type(exc).__name__}: {exc}", True
        return result({"content": [{"type": "text", "text": text}], "isError": is_error})
    return error(-32601, f"method not found: {method}")


def serve() -> None:
    for line in sys.stdin:  # stdio transport: one JSON message per line
        if line.strip():
            reply = handle(json.loads(line))
            if reply is not None:
                print(json.dumps(reply), flush=True)


def run_client() -> None:
    proc = subprocess.Popen([sys.executable, __file__, "--serve"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True)
    ids = itertools.count(1)

    def send(method, params=None):
        msg = {"jsonrpc": "2.0", "id": next(ids), "method": method, **({"params": params} if params else {})}
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        return json.loads(proc.stdout.readline())

    init = send("initialize", {"protocolVersion": PROTOCOL_VERSION, "capabilities": {},
                               "clientInfo": {"name": "demo-client", "version": "0.1.0"}})
    print("initialize     ->", init["result"]["serverInfo"], "| protocol", init["result"]["protocolVersion"])
    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")  # notification
    proc.stdin.flush()

    print("tools/list     ->", [t["name"] for t in send("tools/list")["result"]["tools"]])
    print("tools/call ok  ->", send("tools/call", {"name": "word_count", "arguments": {"text": "hello brave new world"}})["result"])
    print("tool failure   ->", send("tools/call", {"name": "word_count", "arguments": {}})["result"])
    print("unknown tool   ->", send("tools/call", {"name": "nope"})["error"])
    print("unknown method ->", send("resources/list")["error"])
    proc.stdin.close()
    proc.wait(timeout=5)


if __name__ == "__main__":
    serve() if "--serve" in sys.argv else run_client()
