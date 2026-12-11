"""Частичная инвалидация: retest_* пересчитывают только затронутые объекты."""
import datetime
from dataclasses import dataclass

from ..depot import search, store_many
from ..depot.objects import Criteria, Outcome, RunResult, TestCase, TestStatus, Verdict
from . import ids
from .dbutil import search_in
from .execute import run_program_batch, to_raw
from .parse import parse_homework
from .pipeline import interpret_pairs
from .qualify import qualify_inputs, qualify_one
from .runner import Limits, StubRunner
from .verdict import interpret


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
    data = {}
    for k, v in package.files.items():
        if k.startswith("tests/") and k.endswith(".in"):
            data[ids.digest(v)] = v
    for c in search(TestCase, Criteria("TASK_ID", "==", package.TASK_ID), actual=True):
        data[c.input_hash] = c.input
    return data


def _cmp(mode="exact", eps=1e-6):
    return ids.compare_hash(mode, eps)


def _add_pair_stats(stats, pair_results):
    for _verdict, fact_computed, outcome_computed in pair_results:
        stats.add_outcome(outcome_computed)
        stats.add_fact(fact_computed)


def retest_solution(user, task, package, files, timestamp, runner=None, limits=None) -> DeltaStats:
    runner = runner or StubRunner()
    limits = limits or Limits()
    cmp_h = _cmp()
    stats = DeltaStats()
    report, cases, solution = parse_homework(user, task, files, timestamp)
    store_many([report] + cases)
    if not solution:
        return stats

    sol_h = report.solution_hash
    inputs = input_data(package)

    statuses = {}
    for h, data in inputs.items():
        st, computed = qualify_one(package, h, data, runner, limits)
        statuses[h] = st
        stats.add_status(computed)

    results, prog_h, env_h, lim_h, computed_map = run_program_batch(runner, solution, "prog.py", inputs, limits)
    for h in inputs:
        stats.add_run(computed_map.get(h, False))

    specs = []
    for h, result in results.items():
        if result.termination == "error":
            continue
        specs.append((user, task, package, sol_h, h, result, statuses[h].expected_output, limits, prog_h, env_h, lim_h, cmp_h))

    _add_pair_stats(stats, interpret_pairs(specs))
    return stats


def retest_test(task, package, input_hash, data, runner, limits, solutions) -> DeltaStats:
    cmp_h = _cmp()
    stats = DeltaStats()
    status, computed = qualify_one(package, input_hash, data, runner, limits)
    stats.add_status(computed)

    specs = []
    for user, info in solutions.items():
        report, _, solution = parse_homework(user, task, info["files"], info["timestamp"])
        if not solution:
            continue
        results, prog_h, env_h, lim_h, computed_map = run_program_batch(
            runner, solution, "prog.py", {input_hash: data}, limits
        )
        stats.add_run(computed_map.get(input_hash, False))
        result = results.get(input_hash)
        if result is None or result.termination == "error":
            continue
        specs.append((user, task, package, report.solution_hash, input_hash, result, status.expected_output,
                      limits, prog_h, env_h, lim_h, cmp_h))

    _add_pair_stats(stats, interpret_pairs(specs))
    return stats


def retest_reference(task, package, runner, limits, solutions) -> DeltaStats:
    cmp_h = _cmp()
    stats = DeltaStats()
    inputs = input_data(package)

    # Старый expected (latest) до переквалификации.
    old_by_input = {}
    for o in search_in(TestStatus, "input_hash", list(inputs)):
        old_by_input.setdefault(o.input_hash, o)

    new_statuses = qualify_inputs(package, inputs, runner, limits)
    affected = [
        h for h in inputs
        if old_by_input.get(h) is None or old_by_input.get(h).expected_value_hash != new_statuses[h].expected_value_hash
    ]

    specs = []
    affected_data = {h: inputs[h] for h in affected}
    for user, info in solutions.items():
        report, _, solution = parse_homework(user, task, info["files"], info["timestamp"])
        if not solution:
            continue
        results, prog_h, env_h, lim_h, computed_map = run_program_batch(
            runner, solution, "prog.py", affected_data, limits
        )
        for h in affected:
            stats.add_run(computed_map.get(h, False))
            result = results.get(h)
            if result is None or result.termination == "error":
                continue
            specs.append((user, task, package, report.solution_hash, h, result, new_statuses[h].expected_output,
                          limits, prog_h, env_h, lim_h, cmp_h))

    _add_pair_stats(stats, interpret_pairs(specs))
    return stats


def retest_compare(task, package, runner, limits, solutions, mode="exact", eps=1e-6) -> DeltaStats:
    cmp_h = _cmp(mode, eps)
    stats = DeltaStats()

    facts = list(search(Verdict, Criteria("TASK_ID", "==", task)))
    sigs = {(f.run_value_hash, f.expected_value_hash) for f in facts}
    if not sigs:
        return stats

    run_vals = list({r for r, _e in sigs})
    exp_vals = list({e for _r, e in sigs})

    run_by_value = {}
    for rr in search_in(RunResult, "value_hash", run_vals):
        run_by_value.setdefault(rr.value_hash, rr)
    expected_by_value = {}
    for st in search_in(TestStatus, "expected_value_hash", exp_vals):
        expected_by_value.setdefault(st.expected_value_hash, st)

    keys = [ids.outcome_key(r, e, cmp_h) for r, e in sigs]
    existing = {o.ID for o in search_in(Outcome, "ID", keys)}

    to_store = []
    for r, e in sigs:
        key = ids.outcome_key(r, e, cmp_h)
        if key in existing:
            continue
        rr = run_by_value.get(r)
        st = expected_by_value.get(e)
        if rr is None or st is None:
            continue
        verdict = interpret(to_raw(rr), st.expected_output, limits.time)
        to_store.append(
            Outcome(
                ID=key,
                timestamp=datetime.datetime.now().timestamp(),
                verdict=verdict,
                run_value_hash=r,
                expected_value_hash=e,
                compare_hash=cmp_h,
            )
        )

    stats.outcomes_recomputed = len(to_store)
    store_many(to_store)
    return stats
