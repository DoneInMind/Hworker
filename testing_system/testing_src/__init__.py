"""hworker.testing — новая тестирующая система (минимальный каркас)."""

from .package import make_package
from .pipeline import TaskSummary, run_task
from .runner import Limits, PosixSandboxRunner, StubRunner, SubprocessRunner, make_runner

__all__ = [
    "make_package",
    "run_task",
    "TaskSummary",
    "StubRunner",
    "SubprocessRunner",
    "PosixSandboxRunner",
    "Limits",
    "make_runner",
]
