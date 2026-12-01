"""Нулевой сквозной прогон тестирующей системы на SQLite (заглушки).

Проверяет: package -> parse -> qualify -> run -> verdict -> TestRun -> mutation(stub).
"""

import os
import sys
import uuid

WORK = os.path.join(os.getcwd(), "work", "HWorker-main")
sys.path.insert(0, WORK)

import hworker.depot.database.common as common  # noqa: E402

common._database_path = os.path.join(os.getcwd(), "tmp", f"zero_{uuid.uuid4().hex}_test.db")

from hworker.depot import search  # noqa: E402
from hworker.depot.objects import Criteria, Outcome, PackageStatus, TestRun, Verdict  # noqa: E402
from hworker.testing import Limits, StubRunner, make_package, run_task  # noqa: E402

TASK = "zero_task"

PACKAGE_FILES = {
    "reference/prog.py": b"print(input())\n",
    "validator.py": b"",
    "tests/01.in": b"1\n",
}
SETTINGS = {"time_limit": 1.0}

SOLUTIONS = {
    "alice": {
        "files": {"prog.py": b"print(input())\n", "check/01.in": b"2\n"},
        "timestamp": 1_700_000_000.0,
    },
    "bob": {
        "files": {"prog.py": b"print(input())\n"},
        "timestamp": 1_700_000_001.0,
    },
}


def main():
    package = make_package(TASK, PACKAGE_FILES, SETTINGS)
    runner = StubRunner()
    summary = run_task(TASK, "preliminary", runner=runner, package=package, solutions=SOLUTIONS)

    assert summary.package_ok, "package must be ok"
    assert summary.pool == 2, f"expected pool=2, got {summary.pool}"
    assert summary.system_errors == 0
    assert summary.mutants == 0

    facts = list(search(Verdict, Criteria("TASK_ID", "==", TASK)))
    assert len(facts) == 4, f"expected 4 verdict facts, got {len(facts)}"
    outcomes = list(search(Outcome))
    assert len(outcomes) == 2, f"expected 2 outcomes (one per input), got {len(outcomes)}"
    assert all(o.verdict == "OK" for o in outcomes)

    status = search(PackageStatus, Criteria("ID", "==", package.ID), first=True)
    assert status is not None and status.ok

    run_ = search(TestRun, Criteria("ID", "==", f"{TASK}:preliminary"), first=True)
    assert run_ is not None and run_.complete and len(run_.pool) == summary.pool

    print("ZERO OK")
    print(f"  package_tag = {package.package_tag[:16]}")
    print(f"  pool        = {summary.pool}")
    for user, u in sorted(summary.users.items()):
        print(f"  {user:<8} parsed={u.parsed} passed={u.passed}/{u.total} verdicts={u.verdicts}")


if __name__ == "__main__":
    main()
