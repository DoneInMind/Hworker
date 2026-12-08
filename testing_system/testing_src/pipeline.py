"""Конвейер одного задания: package -> parse -> qualify -> run -> verdict."""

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
    missing: list = field(default_factory=list)
    validators: dict = field(default_factory=dict)


def interpret_pair(user, task, package, sol_h, in_h, result, expected, limits, prog_h, env_h, lim_h, cmp_h):
    """Интерпретация одной пары с outcome-нормализацией и кэшем."""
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


def limits_from_settings(package) -> Limits:
    settings = getattr(package, "settings", None)
    settings = settings if isinstance(settings, dict) else {}

    def number(key, default, cast):
        try:
            return cast(settings.get(key, default))
        except (TypeError, ValueError):
            return default

    return Limits(
        time=number("time_limit", 1.0, float),
        memory=number("resource_limit", 0, int),
        output=number("output_limit", 0, int),
        wall=number("wall_limit", 0.0, float),
    )


def run_task(task: str, kind: str = "preliminary", runner=None, package=None, solutions=None) -> TaskSummary:
    if package is None:
        raise ValueError("package is required")

    runner = runner or StubRunner()
    limits = limits_from_settings(package)
    cmp = ids.compare_hash("exact", 1e-6)
    env_h = environment_hash(runner, limits)
    summary = TaskSummary(task, kind)

    status = qualify_package(package, env_h)
    store_many([package, status])
    summary.package_ok = status.ok
    if not status.ok:
        summary.system_errors += 1
    summary.missing.extend(f"package:{e}" for e in status.errors)
    summary.missing.extend(f"package:{w}" for w in status.warnings)

    reports = {}
    cases = []
    parsed_solutions = {}
    for user, info in (solutions or {}).items():
        info = info or {}
        report, tcases, solution = parse_homework(user, task, info.get("files"), info.get("timestamp"))
        reports[user] = report
        cases.extend(tcases)
        parsed_solutions[user] = solution
        summary.users[user] = UserSummary(parsed=report.ok)
        if not report.ok or not solution:
            summary.missing.append(f"user:{user}")
    store_many(list(reports.values()) + cases)

    package_files = getattr(package, "files", None)
    package_files = package_files if isinstance(package_files, dict) else {}
    ref_tests = {
        k: v for k, v in package_files.items() if k.startswith("tests/") and k.endswith(".in")
    }
    ref_inputs = {ids.digest(v): v for v in ref_tests.values()}
    if not ref_inputs:
        summary.missing.append("reference_tests")

    student_inputs = {c.input_hash: c.input for c in cases}
    all_inputs = {**ref_inputs, **student_inputs}
    if not all_inputs:
        summary.missing.append("tests")

    statuses = qualify_inputs(package, all_inputs, runner, limits)
    for h, st in statuses.items():
        if st.status != "valid":
            summary.missing.append(f"input:{h}")
            if st.reason in ("no_reference", "reference_failed"):
                summary.system_errors += 1
    pool = [h for h in all_inputs if statuses[h].status == "valid"]
    summary.pool = len(pool)

    sol_info = {}
    for user, solution in parsed_solutions.items():
        report = reports[user]
        if not report.ok or not solution:
            continue
        sol_info[user] = {"timestamp": report.timestamp, "solution_hash": report.solution_hash}
        results, prog_h, env_h2, lim_h = run_program(runner, solution, "prog.py", {h: all_inputs[h] for h in pool}, limits)
        counts = {}
        for h in pool:
            if h not in results or results[h].termination == "error":
                summary.system_errors += 1
                summary.missing.append(f"run:{h}")
                continue
            verdict, _, _ = interpret_pair(
                user, task, package, report.solution_hash, h, results[h], statuses[h].expected_output,
                limits, prog_h, env_h2, lim_h, cmp,
            )
            counts[verdict] = counts.get(verdict, 0) + 1
        summary.users[user].verdicts = counts
        summary.users[user].passed = counts.get("OK", 0)
        summary.users[user].total = sum(counts.values())

    summary.mutants = len(qualify_mutants(package, pool, runner, limits))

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
                missing=list(summary.missing),
            )
        ]
    )
    return summary
