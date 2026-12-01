"""Демонстрация change-driven частичной инвалидации + outcome-нормализации."""

import os
import sys
import uuid

WORK = os.path.join(os.getcwd(), "work", "HWorker-main")
sys.path.insert(0, WORK)

import hworker.depot.database.common as common  # noqa: E402

common._database_path = os.path.join(os.getcwd(), "tmp", f"zero_delta_{uuid.uuid4().hex}_test.db")

from hworker.depot import search, store  # noqa: E402
from hworker.depot.objects import Criteria, Outcome, TestCase, Verdict  # noqa: E402
from hworker.testing import Limits, StubRunner, make_package, run_task  # noqa: E402
from hworker.testing import ids  # noqa: E402
from hworker.testing.delta import retest_compare, retest_reference, retest_solution, retest_test  # noqa: E402

TASK = "delta_task"
runner = StubRunner()
limits = Limits()

PACKAGE_FILES = {
    "reference/prog.py": b"print(1)\n",
    "validator.py": b"",
    "tests/01.in": b"1\n",
}
SETTINGS = {"time_limit": 1.0}

SOLUTIONS = {
    "alice": {"files": {"prog.py": b"print(input())\n", "check/01.in": b"2\n"}, "timestamp": 1_700_000_000.0},
    "bob": {"files": {"prog.py": b"print(input())\n"}, "timestamp": 1_700_000_001.0},
}


def main():
    package = make_package(TASK, PACKAGE_FILES, SETTINGS)
    summary = run_task(TASK, "preliminary", runner=runner, package=package, solutions=SOLUTIONS)
    assert summary.pool == 2
    assert len(list(search(Verdict, Criteria("TASK_ID", "==", TASK)))) == 4
    assert len(list(search(Outcome))) == 2

    # 1) изменилось решение alice -> только её пары
    alice_new = {"prog.py": b"print(input().strip())\n", "check/01.in": b"2\n"}
    s1 = retest_solution("alice", TASK, package, alice_new, 1_700_000_002.0, runner, limits)
    assert s1.facts_recomputed == 2, s1
    assert s1.runs_computed == 2, s1
    SOLUTIONS["alice"] = {"files": alice_new, "timestamp": 1_700_000_002.0}

    # 2) изменился эталон (заглушка echo -> expected не изменился)
    package2 = make_package(TASK, dict(PACKAGE_FILES, **{"reference/prog.py": b"print(2)\n"}), SETTINGS)
    s2 = retest_reference(TASK, package2, runner, limits, SOLUTIONS)
    assert s2.facts_recomputed == 0, s2
    assert s2.runs_computed == 0, s2
    assert s2.outcomes_recomputed == 0, s2

    # 3) изменилось сравнение -> только Outcome, факты/прогоны не трогаем
    s3 = retest_compare(TASK, package2, runner, limits, SOLUTIONS, mode="tokens", eps=1e-6)
    assert s3.facts_recomputed == 0, s3
    assert s3.runs_computed == 0, s3
    assert s3.outcomes_recomputed >= 1, s3

    # 4) изменился один тест -> только пары этого входа
    new_data = b"3\n"
    new_hash = ids.digest(new_data)
    store(
        TestCase(
            ID=ids.test_case_id("alice", TASK, "1"),
            USER_ID="alice",
            TASK_ID=TASK,
            timestamp=1_700_000_003.0,
            name="1",
            source="student",
            input=new_data,
            input_hash=new_hash,
            claimed_output=b"",
            has_output=False,
        )
    )
    s4 = retest_test(TASK, package2, new_hash, new_data, runner, limits, SOLUTIONS)
    assert s4.statuses_recomputed == 1, s4
    assert s4.facts_recomputed == 2, s4
    assert s4.runs_computed == 2, s4

    print("DELTA OK")
    print("  solution :", s1)
    print("  reference:", s2)
    print("  compare  :", s3)
    print("  test     :", s4)


if __name__ == "__main__":
    main()
