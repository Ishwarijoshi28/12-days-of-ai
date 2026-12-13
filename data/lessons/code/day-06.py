"""Day 6 - Harness engineering: the loop around the model. Step budget, loop detection, independent
verification of 'done', and checkpointing. Models are scripted so this runs offline."""
import json
import os
import tempfile

FILES = {"answer.txt": "42"}


def read_file(path: str):
    return FILES[path]  # raises KeyError for missing files


class Harness:
    def __init__(self, model, tools, verify, max_steps=6, max_repeats=2, checkpoint_dir=None):
        self.model, self.tools, self.verify = model, tools, verify
        self.max_steps, self.max_repeats = max_steps, max_repeats
        self.checkpoint_dir = checkpoint_dir or tempfile.mkdtemp()

    def run(self, task: str) -> dict:
        state = {"task": task, "history": [], "status": "running"}
        seen: dict[str, int] = {}
        for step in range(self.max_steps):
            action = self.model(state)
            if action["type"] == "final":
                state["answer"] = action["answer"]
                if self.verify(state):
                    state["status"] = "done"
                    break
                state["history"].append({"step": step, "verifier": "rejected", "answer": action["answer"]})
                continue
            key = json.dumps(action, sort_keys=True)
            seen[key] = seen.get(key, 0) + 1
            if seen[key] > self.max_repeats:
                state["status"] = "aborted: loop detected"
                break
            try:
                result = {"ok": self.tools[action["name"]](**action["args"])}
            except Exception as exc:
                result = {"error": f"{type(exc).__name__}: {exc}"}
            state["history"].append({"step": step, "action": action, "result": result})
            self._checkpoint(state)
        else:
            state["status"] = "aborted: step budget exhausted"
        self._checkpoint(state)
        return state

    def _checkpoint(self, state: dict) -> None:
        tmp = os.path.join(self.checkpoint_dir, "state.json.tmp")
        with open(tmp, "w") as fh:
            json.dump(state, fh)
        os.replace(tmp, os.path.join(self.checkpoint_dir, "state.json"))  # atomic: never a half-written file


def scripted(actions):
    iterator = iter(actions)
    return lambda state: next(iterator)


tools = {"read_file": read_file}
verify = lambda state: state["answer"] == "42"

stuck = scripted([{"type": "tool", "name": "read_file", "args": {"path": "missing.txt"}}] * 6)
print("stuck agent  ->", Harness(stuck, tools, verify).run("find the answer")["status"])

careless = scripted([
    {"type": "tool", "name": "read_file", "args": {"path": "answer.txt"}},
    {"type": "final", "answer": "41"},
    {"type": "final", "answer": "42"},
])
final = Harness(careless, tools, verify).run("find the answer")
print("careless one ->", final["status"], "| answer:", final["answer"],
      "| verifier rejections:", sum(1 for h in final["history"] if h.get("verifier") == "rejected"))

endless = scripted([{"type": "tool", "name": "read_file", "args": {"path": f"f{i}.txt"}} for i in range(10)])
print("endless one  ->", Harness(endless, tools, verify, max_steps=4).run("find the answer")["status"])
