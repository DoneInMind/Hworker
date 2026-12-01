"""Конвейер одного задания (минимальный): package -> parse -> qualify -> run -> verdict."""

import datetime
from dataclasses import dataclass, field

from ..depot import search, store_many
from ..depot.objects import Criteria, Outcome, TestRun, Verdict
from . import ids
from .execute import run_program
from .mutation import qualify_mutants
from .parse import parse_homework
from .qualify import environment_hash, qualify_inputs, qualify_package
from .runner import Limits, StubRunner
from .verdict import failure_class, interpret


@dataclass
class UserSummary:
    parsed: bool = False
    passed: int = 0
    total: int = 0
    verdicts: dict = field(default_factory=dict)


@dataclass
class TaskSummary:
    task: str
    kind: str
    package_ok: bool = False
    pool: int = 0
    mutants: int = 0
    users: dict = field(default_factory=dict)
    system_errors: int = 0


def interpret_pair(user, task, package, sol_h, in_h, result, expected, limits, prog_h, env_h, lim_h, cmp_h):
    """Интерпретация одной пары с outcome-нормализацией и кэшем.

    Возвращает (verdict, fact_computed, outcome_computed).
    """
    run_h = ids.run_value_hash(result.termination, result.exit_code, ids.digest(result.stdout), failure_class(result))
    exp_h = ids.expected_value_hash(expected)

    okey = ids.outcome_key(run_h, exp_h, cmp_h)
    ocached = search(Outcome, Criteria("ID", "==", okey), first=True)
    outcome_computed = ocached is None
    if ocached is None:
        verdict = interpret(result, expected, limits.time)
        store_many(
            [
                Outcome(
                    ID=okey,
                    timestamp=datetime.datetime.now().timestamp(),
                    verdict=verdict,
                    run_value_hash=run_h,
                    expected_value_hash=exp_h,
                    compare_hash=cmp_h,
                )
            ]
        )
    else:
        verdict = ocached.verdict

    fkey = ids.verdict_key(user, task, sol_h, in_h)
    fcached = search(Verdict, Criteria("ID", "==", fkey), first=True)
    fact_computed = fcached is None or fcached.run_value_hash != run_h or fcached.expected_value_hash != exp_h
    if fact_computed:
        store_many(
            [
                Verdict(
                    ID=fkey,
                    USER_ID=user,
                    TASK_ID=task,
                    timestamp=datetime.datetime.now().timestamp(),
                    solution_hash=sol_h,
                    input_hash=in_h,
                    run_value_hash=run_h,
                    expected_value_hash=exp_h,
                    package_tag=package.package_tag,
                    run_ID=ids.run_key(prog_h, in_h, lim_h, env_h),
                )
            ]
        )
    return verdict, fact_computed, outcome_computed


def run_task(task: str, kind: str = "preliminary", runner=None, package=None, solutions=None) -> TaskSummary:
    runner = runner or StubRunner()
    limits = Limits()
    cmp = ids.compare_hash("exact", 1e-6)
    env_h = environment_hash(runner, limits)
    summary = TaskSummary(task, kind)

    # Квалификация пакета
    status = qualify_package(package, env_h)
    store_many([package, status])
    summary.package_ok = status.ok

    # Разбор посылок
    reports = {}
    cases = []
    parsed_solutions = {}
    for user, info in (solutions or {}).items():
        report, tcases, solution = parse_homework(user, task, info["files"], info["timestamp"])
        reports[user] = report
        cases.extend(tcases)
        parsed_solutions[user] = solution
        summary.users[user] = UserSummary(parsed=report.ok)
    store_many(list(reports.values()) + cases)

    # Пул: эталонные тесты из пакета + валидные студенческие
    ref_inputs = {ids.digest(v): v for k, v in package.files.items() if k.startswith("tests/") and k.endswith(".in")}
    student_inputs = {c.input_hash: c.input for c in cases}
    all_inputs = {**ref_inputs, **student_inputs}
    statuses = qualify_inputs(package, all_inputs, runner, limits)
    pool = [h for h in all_inputs if statuses[h].status == "valid"]
    summary.pool = len(pool)

    # Прогоны и вердикты
    sol_info = {}
    for user, solution in parsed_solutions.items():
        if not solution:
            continue
        report = reports[user]
        sol_info[user] = {"timestamp": report.timestamp, "solution_hash": report.solution_hash}
        results, prog_h, env_h2, lim_h = run_program(runner, solution, "prog.py", {h: all_inputs[h] for h in pool}, limits)
        counts = {}
        for h in pool:
            if h not in results:
                summary.system_errors += 1
                continue
            verdict, _, _ = interpret_pair(
                user, task, package, report.solution_hash, h, results[h], statuses[h].expected_output,
                limits, prog_h, env_h2, lim_h, cmp,
            )
            counts[verdict] = counts.get(verdict, 0) + 1
        summary.users[user].verdicts = counts
        summary.users[user].passed = counts.get("OK", 0)
        summary.users[user].total = sum(counts.values())

    # Мутанты (заглушка)
    summary.mutants = len(qualify_mutants(package, pool, runner, limits))

    # Снимок раунда
    round_digest = ids.round_digest(package.package_tag, env_h, pool, sol_info)
    store_many(
        [
            TestRun(
                ID=ids.test_run_id(task, kind),
                TASK_ID=task,
                timestamp=datetime.datetime.now().timestamp(),
                kind=kind,
                package_tag=package.package_tag,
                pool=pool,
                solutions=sol_info,
                round_digest=round_digest,
                complete=summary.system_errors == 0,
                env_hash=env_h,
                missing=[],
            )
        ]
    )
    return summary
