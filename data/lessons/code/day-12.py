"""Day 12 - Sandboxed execution: run untrusted Python in a child process with resource limits, a timeout,
a scrubbed environment and a throwaway working directory. POSIX enforces resource limits via the
`resource` module; on Windows it falls back to isolated mode (`-I`), empty env, temp workdir and timeout.

IMPORTANT: this is ONE layer. It does not block network access or reads of files the OS user can read.
For real untrusted code add container/gVisor/microVM isolation (see the lesson).
"""
import os
import subprocess
import sys
import tempfile

try:
    import resource
except ImportError:  # Windows does not ship the POSIX resource module
    resource = None


def limit_resources():  # runs in the child between fork and exec (POSIX only)
    resource.setrlimit(resource.RLIMIT_CPU, (1, 1))                       # 1 CPU-second
    resource.setrlimit(resource.RLIMIT_AS, (512 * 2**20, 512 * 2**20))   # 512 MiB address space
    resource.setrlimit(resource.RLIMIT_FSIZE, (1 * 2**20, 1 * 2**20))    # files up to 1 MiB
    resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))                   # cap process count (per-user, best effort)
    os.setsid()                                                          # own session/process group


def run_untrusted(code: str, wall_timeout: float = 3.0) -> dict:
    with tempfile.TemporaryDirectory() as workdir:
        kwargs = {}
        if resource is not None:
            kwargs["preexec_fn"] = limit_resources
        elif os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", code],          # -I: isolated mode (ignores env vars and user site)
                cwd=workdir, env={}, capture_output=True, text=True,
                timeout=wall_timeout, **kwargs,
            )
        except subprocess.TimeoutExpired:
            return {"outcome": "timeout"}
    if proc.returncode < 0:
        return {"outcome": f"killed by signal {-proc.returncode}"}
    return {"outcome": "ok" if proc.returncode == 0 else f"exit {proc.returncode}",
            "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip().splitlines()[-1:] }


os.environ["DEMO_SECRET"] = "hunter2"  # present in the parent, must not leak to the child
programs = {
    "well-behaved": "print(sum(range(10)))",
    "secret probe": "import os; print('DEMO_SECRET =', os.environ.get('DEMO_SECRET'))",
    "infinite loop": "while True: pass",
    "memory hog": "x = bytearray(2 * 10**9)",
    "file bomb": "open('big.bin','wb').write(b'0' * (5 * 2**20))",
}
for name, code in programs.items():
    print(f"{name:<14} -> {run_untrusted(code)}")
