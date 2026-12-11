import datetime
from dataclasses import dataclass, field

from ..depot import search, store_many
from ..depot.objects import (
    Criteria,
    Outcome,
    PackageStatus,
    ParseReport,
    Pool,
    TestPackage,
    TestRun,
    TestStatus,
    Verdict,
)
from . import ids
from .dbutil import search_in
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


def _run_value_hash(result) -> str:
    if getattr(result, "value_hash", ""):
        return result.value_hash
    return ids.run_value_hash(result.termination, result.exit_code, ids.digest(result.stdout), failure_class(result))


def interpret_pair(user, task, package, sol_h, in_h, result, expected, limits, prog_h, env_h, lim_h, cmp_h):
    run_h = _run_value_hash(result)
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


def interpret_pairs(pairs):
    specs = []
    for user, task, package, sol_h, in_h, result, expected, limits, prog_h, env_h, lim_h, cmp_h in pairs:
        run_h = _run_value_hash(result)
        exp_h = ids.expected_value_hash(expected)
        okey = ids.outcome_key(run_h, exp_h, cmp_h)
        fkey = ids.verdict_key(user, task, sol_h, in_h)
        run_id = ids.run_key(prog_h, in_h, lim_h, env_h)
        specs.append((user, task, package, sol_h, in_h, result, expected, limits, run_h, exp_h, okey, fkey, run_id))

    okeys = list({s[10] for s in specs})
    fkeys = list({s[11] for s in specs})
    outcomes = {o.ID: o for o in search_in(Outcome, "ID", okeys)}
    facts = {v.ID: v for v in search_in(Verdict, "ID", fkeys)}

    to_store = []
    results = []
    for user, task, package, sol_h, in_h, result, expected, limits, run_h, exp_h, okey, fkey, run_id in specs:
        ocached = outcomes.get(okey)
        outcome_computed = ocached is None
        if ocached is None:
            verdict = interpret(result, expected, limits.time)
            to_store.append(
                Outcome(
                    ID=okey,
                    timestamp=datetime.datetime.now().timestamp(),
                    verdict=verdict,
                    run_value_hash=run_h,
                    expected_value_hash=exp_h,
                    compare_hash=cmp_h,
                )
            )
            outcomes[okey] = to_store[-1]
        else:
            verdict = ocached.verdict

        fcached = facts.get(fkey)
        fact_computed = fcached is None or fcached.run_value_hash != run_h or fcached.expected_value_hash != exp_h
        if fact_computed:
            to_store.append(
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
                    run_ID=run_id,
                )
            )
            facts[fkey] = to_store[-1]
        results.append((verdict, fact_computed, outcome_computed))

    store_many(to_store)
    return results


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


def _fill_summary_from_facts(task, cmp_h, summary):
    facts = list(search(Verdict, Criteria("TASK_ID", "==", task)))
    if not facts:
        return
    okeys = [ids.outcome_key(f.run_value_hash, f.expected_value_hash, cmp_h) for f in facts]
    verdicts = {o.ID: o.verdict for o in search_in(Outcome, "ID", okeys)}
    for f, okey in zip(facts, okeys):
        verdict = verdicts.get(okey)
        if verdict is None:
            continue
        us = summary.users.setdefault(f.USER_ID, UserSummary())
        us.verdicts[verdict] = us.verdicts.get(verdict, 0) + 1
        us.passed = us.verdicts.get("OK", 0)
        us.total = sum(us.verdicts.values())


def run_task(
    task: str,
    kind: str = "preliminary",
    runner=None,
    package=None,
    solutions=None,
    diagnostics: bool = False,
) -> TaskSummary:
    if package is None:
        raise ValueError("package is required")

    runner = runner or StubRunner()
    limits = limits_from_settings(package)
    cmp = ids.compare_hash("exact", 1e-6)
    env_h = environment_hash(runner, limits)
    summary = TaskSummary(task, kind)

    def note(text):
        if diagnostics:
            summary.missing.append(text)

    status = qualify_package(package, env_h)
    store_many([package, status])
    summary.package_ok = status.ok
    if not status.ok:
        summary.system_errors += 1
    for error in status.errors:
        note(f"package:{error}")
    for warning in status.warnings:
        note(f"package:{warning}")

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
            note(f"user:{user}")
    store_many(list(reports.values()) + cases)

    package_files = getattr(package, "files", None)
    package_files = package_files if isinstance(package_files, dict) else {}
    ref_tests = {
        k: v for k, v in package_files.items() if k.startswith("tests/") and k.endswith(".in")
    }
    ref_inputs = {ids.digest(v): v for v in ref_tests.values()}
    if not ref_inputs:
        note("reference_tests")

    student_inputs = {c.input_hash: c.input for c in cases}
    all_inputs = {**ref_inputs, **student_inputs}
    if not all_inputs:
        note("tests")

    statuses = qualify_inputs(package, all_inputs, runner, limits)
    for h, st in statuses.items():
        if st.status != "valid":
            note(f"input:{h}")
            if st.reason in ("no_reference", "reference_failed"):
                summary.system_errors += 1
    pool = [h for h in all_inputs if statuses[h].status == "valid"]
    summary.pool = len(pool)

    sol_info = {
        user: {"timestamp": reports[user].timestamp, "solution_hash": reports[user].solution_hash}
        for user, solution in parsed_solutions.items()
        if reports[user].ok and solution
    }

    pool_obj = Pool(
        ID=ids.pool_key(task, package.package_tag, pool),
        TASK_ID=task,
        timestamp=datetime.datetime.now().timestamp(),
        package_tag=package.package_tag,
        entries=pool,
    )
    sol_digest = ids.solutions_digest(sol_info)
    round_digest = ids.round_digest(package.package_tag, env_h, pool_obj.ID, sol_digest)

    prev = search(TestRun, Criteria("round_digest", "==", round_digest), first=True)
    if prev is not None and prev.complete:
        summary.mutants = 0
        _fill_summary_from_facts(task, cmp, summary)
        return summary

    pair_specs = []
    for user, solution in parsed_solutions.items():
        report = reports[user]
        if not report.ok or not solution:
            continue
        results, prog_h, env_h2, lim_h = run_program(
            runner, solution, "prog.py", {h: all_inputs[h] for h in pool}, limits
        )
        for h in pool:
            if h not in results or results[h].termination == "error":
                summary.system_errors += 1
                note(f"run:{h}")
                continue
            pair_specs.append(
                (
                    user, task, package, report.solution_hash, h, results[h], statuses[h].expected_output,
                    limits, prog_h, env_h2, lim_h, cmp,
                )
            )

    pair_results = interpret_pairs(pair_specs)
    for (user, *_rest), (verdict, _fc, _oc) in zip(pair_specs, pair_results):
        counts = summary.users[user].verdicts
        counts[verdict] = counts.get(verdict, 0) + 1
        summary.users[user].passed = counts.get("OK", 0)
        summary.users[user].total = sum(counts.values())

    summary.mutants = len(qualify_mutants(package, pool, runner, limits))

    store_many(
        [
            pool_obj,
            TestRun(
                ID=ids.test_run_id(task, kind),
                TASK_ID=task,
                timestamp=datetime.datetime.now().timestamp(),
                kind=kind,
                package_tag=package.package_tag,
                pool_ID=pool_obj.ID,
                solutions_digest=sol_digest,
                solutions_count=len(sol_info),
                round_digest=round_digest,
                complete=summary.system_errors == 0,
                env_hash=env_h,
            ),
        ]
    )
    return summary


def diagnose_task(task: str, kind: str = "preliminary") -> list:
    issues = []
    run_ = search(TestRun, Criteria("ID", "==", ids.test_run_id(task, kind)), first=True)
    if run_ is None:
        return ["run:missing"]

    package = search(TestPackage, Criteria("ID", "==", f"{task}@{run_.package_tag}"), first=True)
    if package is not None:
        status = search(PackageStatus, Criteria("ID", "==", package.ID), first=True)
        if status is not None:
            issues.extend(f"package:{item}" for item in status.errors)
            issues.extend(f"package:{item}" for item in status.warnings)
        files = package.files if isinstance(package.files, dict) else {}
        if not any(k.startswith("tests/") and k.endswith(".in") for k in files):
            issues.append("reference_tests")

    for report in search(ParseReport, Criteria("TASK_ID", "==", task), actual=True):
        if not report.ok:
            issues.append(f"user:{report.USER_ID}")

    pool = search(Pool, Criteria("ID", "==", run_.pool_ID), first=True)
    if pool is not None:
        if not pool.entries:
            issues.append("tests")
        for input_hash in pool.entries:
            status = search(TestStatus, Criteria("input_hash", "==", input_hash), first=True)
            if status is None or status.status != "valid":
                issues.append(f"input:{input_hash}")

    if not run_.complete:
        issues.append("run:incomplete")
    return issues
