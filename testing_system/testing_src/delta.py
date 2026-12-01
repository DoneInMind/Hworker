"""Change-driven частичная инвалидация (шаг 2) + outcome-нормализация.

По событию изменения пересчитывает только затронутые объекты. Вердикт
разделён на Outcome (значение) и Verdict (факт): смена compare пересчитывает
только различные сигнатуры, не трогая факты.
"""

from dataclasses import dataclass

from ..depot import search, store_many
from ..depot.objects import Criteria, RunResult, TestCase
from . import ids
from .execute import run_program
from .parse import parse_homework
from .pipeline import interpret_pair
from .qualify import environment_hash, qualify_one
from .runner import Limits, StubRunner


@dataclass
class DeltaStats:
    statuses_recomputed: int = 0
    statuses_reused: int = 0
    runs_computed: int = 0
    runs_reused: int = 0
    outcomes_recomputed: int = 0
    outcomes_reused: int = 0
    facts_recomputed: int = 0
    facts_reused: int = 0

    def add_status(self, computed: bool):
        if computed:
            self.statuses_recomputed += 1
        else:
            self.statuses_reused += 1

    def add_run(self, computed: bool):
        if computed:
            self.runs_computed += 1
        else:
            self.runs_reused += 1

    def add_outcome(self, computed: bool):
        if computed:
            self.outcomes_recomputed += 1
        else:
            self.outcomes_reused += 1

    def add_fact(self, computed: bool):
        if computed:
            self.facts_recomputed += 1
        else:
            self.facts_reused += 1


def input_data(package) -> dict:
    """Все входы текущего пула: эталонные из пакета + студенческие из depot."""
    data = {}
    for k, v in package.files.items():
        if k.startswith("tests/") and k.endswith(".in"):
            data[ids.digest(v)] = v
    for c in search(TestCase, Criteria("TASK_ID", "==", package.TASK_ID)):
        data[c.input_hash] = c.input
    return data


def _run_one(runner, solution, entry, h, data, limits):
    prog_h = ids.files_digest(solution, entry)
    lim_h = ids.limits_hash(limits.as_dict())
    env_h = environment_hash(runner, limits)
    key = ids.run_key(prog_h, h, lim_h, env_h)
    cached = search(RunResult, Criteria("ID", "==", key), first=True)
    computed = cached is None
    results, prog_h2, env_h2, lim_h2 = run_program(runner, solution, entry, {h: data}, limits)
    return results[h], prog_h2, env_h2, lim_h2, computed


def _pair(user, task, package, sol_h, in_h, status, result, limits, prog_h, env_h, lim_h, cmp_h, stats):
    _, fact_computed, outcome_computed = interpret_pair(
        user, task, package, sol_h, in_h, result, status.expected_output, limits, prog_h, env_h, lim_h, cmp_h
    )
    stats.add_outcome(outcome_computed)
    stats.add_fact(fact_computed)


def _cmp(mode="exact", eps=1e-6):
    return ids.compare_hash(mode, eps)


def retest_solution(user, task, package, files, timestamp, runner=None, limits=None) -> DeltaStats:
    """Решение изменилось: пересчитываем только пары этого решения."""
    runner = runner or StubRunner()
    limits = limits or Limits()
    cmp_h = _cmp()
    stats = DeltaStats()
    report, cases, solution = parse_homework(user, task, files, timestamp)
    store_many([report] + cases)
    if not solution:
        return stats
    sol_h = report.solution_hash
    for h, data in input_data(package).items():
        status, computed = qualify_one(package, h, data, runner, limits)
        stats.add_status(computed)
        result, prog_h, env_h, lim_h, run_computed = _run_one(runner, solution, "prog.py", h, data, limits)
        stats.add_run(run_computed)
        _pair(user, task, package, sol_h, h, status, result, limits, prog_h, env_h, lim_h, cmp_h, stats)
    return stats


def retest_test(task, package, input_hash, data, runner, limits, solutions) -> DeltaStats:
    """Тест изменился: пересчитываем только пары, где назначен этот вход."""
    cmp_h = _cmp()
    stats = DeltaStats()
    status, computed = qualify_one(package, input_hash, data, runner, limits)
    stats.add_status(computed)
    for user, info in solutions.items():
        report, _, solution = parse_homework(user, task, info["files"], info["timestamp"])
        if not solution:
            continue
        result, prog_h, env_h, lim_h, run_computed = _run_one(runner, solution, "prog.py", input_hash, data, limits)
        stats.add_run(run_computed)
        _pair(user, task, package, report.solution_hash, input_hash, status, result, limits, prog_h, env_h, lim_h, cmp_h, stats)
    return stats


def retest_reference(task, package, runner, limits, solutions) -> DeltaStats:
    """Эталон изменился: пересчитываем expected; факты трогаем только там,
    где изменился expected (cutoff по хэшу значения)."""
    cmp_h = _cmp()
    stats = DeltaStats()
    inputs = input_data(package)
    statuses = {}
    for h, data in inputs.items():
        st, computed = qualify_one(package, h, data, runner, limits)
        stats.add_status(computed)
        statuses[h] = st
    for user, info in solutions.items():
        report, _, solution = parse_homework(user, task, info["files"], info["timestamp"])
        if not solution:
            continue
        for h in inputs:
            result, prog_h, env_h, lim_h, run_computed = _run_one(runner, solution, "prog.py", h, inputs[h], limits)
            stats.add_run(run_computed)
            _pair(user, task, package, report.solution_hash, h, statuses[h], result, limits, prog_h, env_h, lim_h, cmp_h, stats)
    return stats


def retest_compare(task, package, runner, limits, solutions, mode="exact", eps=1e-6) -> DeltaStats:
    """Сравнение изменилось: пересчитываем только Outcome (различные сигнатуры),
    факты-вердикты и прогоны не трогаем."""
    cmp_h = _cmp(mode, eps)
    stats = DeltaStats()
    inputs = input_data(package)
    statuses = {}
    for h, data in inputs.items():
        st, computed = qualify_one(package, h, data, runner, limits)
        stats.add_status(computed)
        statuses[h] = st
    for user, info in solutions.items():
        report, _, solution = parse_homework(user, task, info["files"], info["timestamp"])
        if not solution:
            continue
        for h in inputs:
            result, prog_h, env_h, lim_h, run_computed = _run_one(runner, solution, "prog.py", h, inputs[h], limits)
            stats.add_run(run_computed)
            _pair(user, task, package, report.solution_hash, h, statuses[h], result, limits, prog_h, env_h, lim_h, cmp_h, stats)
    return stats
