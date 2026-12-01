"""hworker.testing — новая тестирующая система (минимальный каркас)."""

from .package import make_package
from .pipeline import TaskSummary, run_task
from .runner import Limits, StubRunner

__all__ = ["make_package", "run_task", "TaskSummary", "StubRunner", "Limits"]
