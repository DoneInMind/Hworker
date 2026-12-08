"""Система запуска: заглушка, кроссплатформенный subprocess и POSIX-песочница.

Уровни:
  - StubRunner          — эхо, для нулевых тестов;
  - SubprocessRunner    — кроссплатформенный single-shot запуск с таймаутом;
  - PosixSandboxRunner  — то же + rlimits и убийство группы процессов (Linux/macOS).

Исполнение всегда single-shot: WA/RE/TLE — это результат, а не повод
перезапускать тест. Повторы допустимы только для инфраструктурных сбоев
и делаются уровнем выше (оркестратор), не здесь.
"""

import math
import os
import platform
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

try:
    import resource
except ImportError:
    resource = None


@dataclass
class Limits:
    time: float = 1.0
    memory: int = 0
    output: int = 0
    wall: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class RawResult:
    termination: str = "exited"
    exit_code: int = 0
    cpu: float = 0.0
    wall: float = 0.0
    max_rss: int = 0
    stdout: bytes = b""
    stderr: bytes = b""
    stdout_complete: bool = True


class StubRunner:
    name = "stub"
    version = "1"

    def environment(self) -> dict:
        return {"runner": self.name}

    def run_batch(self, files, entry, inputs, limits, env=None):

        return [RawResult(stdout=data) for data in inputs]


class SubprocessRunner:
    """Кроссплатформенный single-shot раннер: subprocess + таймаут."""

    name = "subprocess"
    version = "1"

    def environment(self) -> dict:

        return {
            "runner": self.name,
            "runner_version": self.version,
            "python": f"{sys.version_info.major}.{sys.version_info.minor}",
            "os": platform.system(),
            "machine": platform.machine(),
        }

    def run_batch(self, files, entry, inputs, limits, env=None):
        return [self._run_one(files, entry, data, limits, env) for data in inputs]

    def _run_one(self, files: dict, entry: str, data: bytes, limits: Limits, env=None) -> RawResult:
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="hworker_run_") as tmp:
            root = Path(tmp)
            self._write_files(root, files)

            run_env = os.environ.copy()
            run_env.update(
                {
                    "PYTHONHASHSEED": "0",
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "HOME": str(root),
                    "TMPDIR": str(root),
                    "TMP": str(root),
                    "TEMP": str(root),
                }
            )
            if env:
                run_env.update({str(k): str(v) for k, v in env.items()})

            try:
                proc = subprocess.Popen(
                    [sys.executable, entry],
                    cwd=str(root),
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=run_env,
                    **self._popen_kwargs(limits),
                )
            except OSError as exc:
                return RawResult(
                    termination="error",
                    exit_code=-1,
                    stderr=str(exc).encode(),
                    wall=time.perf_counter() - started,
                )

            timeout = limits.time if limits.time and limits.time > 0 else None
            try:
                out, err = proc.communicate(input=data, timeout=timeout)
                termination = "exited" if proc.returncode is not None and proc.returncode >= 0 else "killed"
                exit_code = proc.returncode if proc.returncode is not None else -1
            except subprocess.TimeoutExpired:
                self._kill_tree(proc)
                try:
                    out, err = proc.communicate(timeout=2)
                except subprocess.TimeoutExpired:
                    out, err = b"", b""
                termination = "timeout"
                exit_code = proc.returncode if proc.returncode is not None else -1

            stdout_complete = True
            if limits.output and len(out) > limits.output:
                out = out[: limits.output]
                stdout_complete = False
                termination = "output_limit"
            if limits.output and len(err) > limits.output:
                err = err[: limits.output]

            return RawResult(
                termination=termination,
                exit_code=exit_code,
                cpu=0.0,
                wall=time.perf_counter() - started,
                max_rss=0,
                stdout=out,
                stderr=err,
                stdout_complete=stdout_complete,
            )

    def _popen_kwargs(self, limits: Limits) -> dict:
        return {}

    def _kill_tree(self, proc: subprocess.Popen) -> None:
        proc.kill()

    @staticmethod
    def _write_files(root: Path, files: dict) -> None:
        for rel, data in files.items():
            rel_path = Path(rel)
            if rel_path.is_absolute() or ".." in rel_path.parts:
                raise ValueError(f"Unsafe path in program files: {rel!r}")
            dest = root / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)


class PosixSandboxRunner(SubprocessRunner):
    """POSIX-усиление: rlimits, отдельная сессия и убийство группы процессов."""

    name = "posix-sandbox"

    def _popen_kwargs(self, limits: Limits) -> dict:
        return {"start_new_session": True, "preexec_fn": self._make_preexec(limits)}

    def _make_preexec(self, limits: Limits):
        def apply_limits() -> None:
            if limits.time and limits.time > 0:
                cpu = max(1, int(math.ceil(limits.time)))
                resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
            if limits.memory and limits.memory > 0:
                try:
                    resource.setrlimit(resource.RLIMIT_AS, (limits.memory, limits.memory))
                except (ValueError, OSError):
                    pass
            if limits.output and limits.output > 0:
                try:
                    resource.setrlimit(resource.RLIMIT_FSIZE, (limits.output, limits.output))
                except (ValueError, OSError):
                    pass
            try:
                resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
            except (ValueError, OSError):
                pass

        return apply_limits

    def _kill_tree(self, proc: subprocess.Popen) -> None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            proc.kill()


def make_runner():
    """Выбор реализации по платформе; единственное место с ветвлением по ОС."""
    if os.name == "posix":
        return PosixSandboxRunner()
    return SubprocessRunner()
