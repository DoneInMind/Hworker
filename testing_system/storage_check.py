"""Интеграционная проверка нового слоя хранения на SQLite (без pytest)."""

import os
import sys
import uuid

WORK = os.path.join(os.getcwd(), "work", "HWorker-main")
sys.path.insert(0, WORK)

import hworker.depot.database.common as common  # noqa: E402

DB = os.path.join(os.getcwd(), "tmp", f"storage_{uuid.uuid4().hex}_test.db")
common._database_path = DB

from hworker.depot import delete, search, store, store_many  # noqa: E402
from hworker.depot.objects import (  # noqa: E402
    Criteria,
    Outcome,
    PackageStatus,
    ParseReport,
    RunResult,
    TestCase,
    TestPackage,
    TestRun,
    TestStatus,
    Verdict,
)
from hworker.testing import ids  # noqa: E402

TASK = "storage_test"
ENV = "envhash"
LIM = "limhash"


def make_package(ts: float = 1000.0) -> TestPackage:
    ref = {"prog.py": b"print(1)\n"}
    val = {"validator.py": b"import sys\nsys.exit(0)\n"}
    settings = {"time_limit": 1.0}
    ref_tests = {"01": b"1\n"}
    neg = {}
    rh = ids.reference_hash(ref)
    qh = ids.validator_hash(val)
    sh = ids.settings_hash(settings)
    rth = ids.ref_tests_hash(ref_tests)
    nh = ids.negatives_hash(neg)
    tag = ids.package_tag(rh, qh, sh, rth, nh)
    return TestPackage(
        ID=ids.package_id(TASK, tag),
        TASK_ID=TASK,
        timestamp=ts,
        package_tag=tag,
        reference_hash=rh,
        validator_hash=qh,
        settings_hash=sh,
        ref_tests_hash=rth,
        negatives_hash=nh,
        files={"reference/prog.py": b"print(1)\n", "validator.py": b"import sys\nsys.exit(0)\n"},
        settings=settings,
    )


def check_package_and_status():
    pkg = make_package()
    store(pkg)
    found = search(TestPackage, Criteria("ID", "==", pkg.ID), first=True)
    assert found is not None and found.package_tag == pkg.package_tag
    assert found.reference_hash == pkg.reference_hash
    # replace (non-versioned)
    store(make_package(ts=2000.0))
    rows = list(search(TestPackage, Criteria("ID", "==", pkg.ID)))
    assert len(rows) == 1 and rows[0].timestamp == 2000.0
    # status
    status = PackageStatus(ID=pkg.ID, TASK_ID=TASK, timestamp=1001.0, ok=True, errors=[], warnings=[], env_hash=ENV)
    store(status)
    got = search(PackageStatus, Criteria("ID", "==", pkg.ID), first=True)
    assert got.env_hash == ENV


def check_parse_and_case():
    r = ParseReport(
        ID=ids.parse_report_id("u", TASK), USER_ID="u", TASK_ID=TASK, timestamp=1000.0,
        homework_ID="u:" + TASK, ok=True, solution_hash="sh", diagnostics=[],
    )
    store(r)
    c = TestCase(
        ID=ids.test_case_id("u", TASK, "1"), USER_ID="u", TASK_ID=TASK, timestamp=1000.0,
        name="1", source="student", input=b"1\n", input_hash=ids.digest(b"1\n"),
        claimed_output=b"", has_output=False,
    )
    store(c)
    assert list(search(ParseReport, Criteria("ID", "==", r.ID)))
    assert list(search(TestCase, Criteria("input_hash", "==", ids.digest(b"1\n"))))


def check_status_run_verdict():
    pkg = make_package()
    dec = ids.validity_value_hash("valid", "")
    exp = ids.expected_value_hash(b"1\n")
    st = TestStatus(
        ID=ids.status_key("in", dec, exp), TASK_ID=TASK, timestamp=1000.0,
        input_hash="in", env_hash=ENV, decision_value_hash=dec, expected_value_hash=exp,
        status="valid", reason="", expected_output=b"1\n",
    )
    store(st)
    got = search(TestStatus, Criteria("input_hash", "==", "in"), first=True)
    assert got.expected_value_hash == exp

    prog = "proghash"
    lim = LIM
    rk = ids.run_key(prog, "in", lim, ENV)
    stdout = b"1\n"
    vh = ids.run_value_hash("exited", 0, ids.digest(stdout), "none")
    rr = RunResult(
        ID=rk, timestamp=1001.0, program_hash=prog, input_hash="in", limits_hash=lim, env_hash=ENV,
        value_hash=vh, termination="exited", exit_code=0, cpu=0.0, wall=0.0, max_rss=0,
        stdout=stdout, stdout_hash=ids.digest(stdout), stdout_size=len(stdout), stderr=b"",
        stdout_complete=True,
    )
    store(rr)
    got = search(RunResult, Criteria("ID", "==", rk), first=True)
    assert got.value_hash == vh

    cmp = ids.compare_hash("exact", 1e-6)
    ok = ids.outcome_key(vh, exp, cmp)
    outcome = Outcome(ID=ok, timestamp=1002.0, verdict="OK", run_value_hash=vh, expected_value_hash=exp, compare_hash=cmp)
    store(outcome)
    got = search(Outcome, Criteria("ID", "==", ok), first=True)
    assert got.verdict == "OK" and got.run_value_hash == vh

    vk = ids.verdict_key("u", TASK, "sh", "in")
    v = Verdict(
        ID=vk, USER_ID="u", TASK_ID=TASK, timestamp=1003.0,
        solution_hash="sh", input_hash="in", run_value_hash=vh, expected_value_hash=exp,
        package_tag=pkg.package_tag, run_ID=rk,
    )
    store(v)
    got = search(Verdict, Criteria("ID", "==", vk), first=True)
    assert got.package_tag == pkg.package_tag and got.run_value_hash == vh


def check_run_and_store_many():
    pkg = make_package()
    sols = {"u": {"timestamp": 1.0, "solution_hash": "sh"}}
    rd = ids.round_digest(pkg.package_tag, ENV, ["in"], sols)
    tr = TestRun(
        ID=ids.test_run_id(TASK, "final"), TASK_ID=TASK, timestamp=1000.0,
        kind="final", package_tag=pkg.package_tag, pool=["in"], solutions=sols,
        round_digest=rd, complete=True, env_hash=ENV, missing=[],
    )
    tr2 = TestRun(
        ID=ids.test_run_id(TASK, "final"), TASK_ID=TASK, timestamp=2000.0,
        kind="final", package_tag=pkg.package_tag, pool=["in"], solutions=sols,
        round_digest=rd, complete=True, env_hash=ENV, missing=["v"],
    )
    store_many([tr, tr2])
    finals = list(search(TestRun, Criteria("ID", "==", ids.test_run_id(TASK, "final"))))
    assert len(finals) == 2
    assert max(x.timestamp for x in finals) == 2000.0
    # Criteria "in"
    ids_ = [tr.ID, tr2.ID]
    assert len(list(search(TestRun, Criteria("ID", "in", ids_)))) == 2


def check_none_rejected():
    for op in (
        lambda: store(TestStatus(ID="x", TASK_ID=TASK, timestamp=1.0, input_hash="i", env_hash=ENV,
                                 decision_value_hash="d", expected_value_hash="e", status="valid",
                                 reason="", expected_output=None)),
        lambda: store_many([TestRun(ID="x", TASK_ID=TASK, timestamp=1.0, kind="final", package_tag="p",
                                    pool=[], solutions={}, round_digest="r", complete=True,
                                    env_hash=None, missing=[])]),
    ):
        try:
            op()
        except ValueError:
            pass
        else:
            raise AssertionError("None field must be rejected")


def main():
    for t in (TestPackage, PackageStatus, ParseReport, TestCase, TestStatus, RunResult, Outcome, Verdict, TestRun):
        delete(t)
    check_package_and_status()
    check_parse_and_case()
    check_status_run_verdict()
    check_run_and_store_many()
    check_none_rejected()
    print("STORAGE OK", DB)


if __name__ == "__main__":
    main()
