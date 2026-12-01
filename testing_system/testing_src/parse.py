"""Разбор посылки (минимально): prog.py + check/NAME.in -> решение и тесты."""

from ..depot.objects import ParseReport, TestCase
from . import ids


def parse_homework(user: str, task: str, files: dict[str, bytes], timestamp: float):
    solution = {p: d for p, d in files.items() if not p.startswith("check/")}
    tests = {}
    for p, d in files.items():
        if p.startswith("check/") and p.endswith(".in"):
            tests[p[len("check/"):-3]] = d
    solution_hash = ids.files_digest(solution, "prog.py") if solution else ""
    report = ParseReport(
        ID=ids.parse_report_id(user, task),
        USER_ID=user,
        TASK_ID=task,
        timestamp=timestamp,
        homework_ID=f"{user}:{task}",
        ok=bool(solution),
        solution_hash=solution_hash,
        diagnostics=[],
    )
    cases = [
        TestCase(
            ID=ids.test_case_id(user, task, name),
            USER_ID=user,
            TASK_ID=task,
            timestamp=timestamp,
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
