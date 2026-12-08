"""Разбор посылки: prog.py + check/NAME.in/.out -> решение и тесты."""

import datetime

from ..depot.objects import ParseReport, TestCase
from . import ids


def parse_homework(user: str, task: str, files, timestamp):
    diagnostics = []
    ts = timestamp if timestamp is not None else datetime.datetime.now().timestamp()
    if timestamp is None:
        diagnostics.append("no timestamp")
    if not isinstance(files, dict):
        diagnostics.append("no files")
        files = {}

    clean = {}
    for path, data in files.items():
        if not isinstance(path, str) or not isinstance(data, (bytes, bytearray)):
            diagnostics.append(f"bad file: {path!r}")
            continue
        clean[path] = bytes(data)

    solution = {p: d for p, d in clean.items() if not p.startswith("check/")}
    tests = {}
    for p, d in clean.items():
        if p.startswith("check/") and p.endswith(".in"):
            tests[p[len("check/"):-3]] = d

    has_entry = "prog.py" in solution
    if not has_entry:
        diagnostics.append("no prog.py")

    report = ParseReport(
        ID=ids.parse_report_id(user, task),
        USER_ID=user,
        TASK_ID=task,
        timestamp=ts,
        homework_ID=f"{user}:{task}",
        ok=has_entry,
        solution_hash=ids.files_digest(solution, "prog.py") if solution else "",
        diagnostics=diagnostics,
    )
    cases = [
        TestCase(
            ID=ids.test_case_id(user, task, name),
            USER_ID=user,
            TASK_ID=task,
            timestamp=ts,
            name=name,
            source="student",
            input=data,
            input_hash=ids.digest(data),
            claimed_output=b"",
            has_output=False,
        )
        for name, data in sorted(tests.items())
    ]
    return report, cases, solution
