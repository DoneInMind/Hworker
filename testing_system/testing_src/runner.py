"""Система запуска: заглушка для нулевого прогона.

StubRunner «исполняет» программу, возвращая вход как stdout (echo). Реальная
изоляция/лимиты появятся позже.
"""

from dataclasses import asdict, dataclass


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


class StubRunner:
    name = "stub"

    def environment(self) -> dict:
        return {"runner": self.name}

    def run_batch(self, files, entry, inputs, limits, env=None):
        # Заглушка: каждый вход превращается в stdout (echo).
        return [RawResult(stdout=data) for data in inputs]
