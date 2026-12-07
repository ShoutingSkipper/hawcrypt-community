"""Process lifecycle for every external tool the scanner runs.

What this module enforces, on every platform:
- no shell, no inherited stdin;
- a scrubbed environment: API secrets, database URLs and cloud credentials never reach a tool;
- a wall-clock timeout, after which the tool's whole process tree is killed, not just its parent
  (POSIX: its own session and process group; Windows: a new process group and `taskkill /T`).

On POSIX it also applies resource limits to each tool: CPU seconds, data-segment size, open
files and core dumps. Windows has no per-process rlimits without job objects, so there the
timeout and tree kill are the bound.

What it does NOT provide, and production still needs (docs/worker-isolation.md): a container or
VM boundary per scan, enforced network egress to the pinned target only, and worker credentials
separate from the API's. A timeout is not a security boundary.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess

SECRET_ENV = re.compile(r"SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL|PRIVATE|API_KEY|DATABASE_URL|^AWS_|^AZURE_|"
                        r"^GOOGLE_|^GH_|^GITHUB_|^QR_(SECRET|DATABASE|STORAGE)", re.I)
MEMORY_MB = int(os.getenv("QR_ENGINE_MEMORY_MB", "2048"))
MAX_OPEN_FILES = 1024


def clean_env(extra: dict | None = None) -> dict:
    """The parent environment minus anything that looks like a credential."""
    env = {k: v for k, v in (extra if extra is not None else os.environ).items() if not SECRET_ENV.search(k)}
    return env


def _posix_limits(cpu_seconds: int):
    def apply():  # runs in the child between fork and exec
        import resource
        os.setsid()  # own session and process group, so the whole tree can be killed
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 5))
        mem = MEMORY_MB * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_DATA, (mem, mem))
        resource.setrlimit(resource.RLIMIT_NOFILE, (MAX_OPEN_FILES, MAX_OPEN_FILES))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return apply


def _kill_tree(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=30)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


def run_tool(cmd: list[str], timeout: float, cwd: str | None = None, env: dict | None = None,
             stdin_data: bytes | None = None) -> subprocess.CompletedProcess:
    """Run one external tool. Raises FileNotFoundError if it cannot start and
    subprocess.TimeoutExpired (after killing the whole tree) if it overruns."""
    kwargs: dict = {"cwd": cwd, "env": clean_env(env), "stdout": subprocess.PIPE, "stderr": subprocess.PIPE,
                    "stdin": subprocess.PIPE if stdin_data is not None else subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["preexec_fn"] = _posix_limits(int(timeout) + 1)
    proc = subprocess.Popen(cmd, **kwargs)
    try:
        out, err = proc.communicate(input=stdin_data, timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        raise
    finally:
        if proc.poll() is None:
            _kill_tree(proc)
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err)
