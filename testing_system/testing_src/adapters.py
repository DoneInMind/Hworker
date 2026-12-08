"""Мост HWorker -> hworker.testing.

Единственное место, которое знает про старые Homework/Solution/Check.
Ядро (pipeline/package/qualify) остаётся независимым от них.
"""

import datetime

from ..check.validate import validate_wo_store
from ..config import get_task_info
from ..depot import search, store
from ..depot.objects import Check, CheckCategoryEnum, Criteria, Homework, Solution
from .package import make_package
from .pipeline import run_task


def _as_bytes(value) -> bytes:
    if hasattr(value, "content"):
        value = value.content
    return bytes(value)


def _jsonable(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return str(value)


def package_from_teacher(task: str, teacher_solution: Solution, teacher_checks: list, settings: dict = None):
    """Собирает TestPackage из Solution/Check преподавателя.

    reference/ — все не-check файлы преподавателя (там уже есть prog.py),
    tests/*.in — runtime-тесты преподавателя (эталонные тесты опциональны),
    validator.py — input-валидатор из input_validator.py, если он есть.
    """
    if teacher_solution is None:
        raise ValueError("teacher solution is required")

    content = teacher_solution.content or {}
    input_src = content.get("input_validator.py")
    if input_src is None:
        input_src = content.get("validator.py")

    files = {}
    for path, data in content.items():
        if path in ("input_validator.py", "validator.py"):
            continue
        files[f"reference/{path}"] = _as_bytes(data)
    if input_src is not None:
        files["validator.py"] = _as_bytes(input_src)

    checks = teacher_checks or []
    for check in checks:
        if getattr(check, "category", None) != CheckCategoryEnum.runtime:
            continue
        name = check.ID.rsplit("/", 1)[-1]
        for filename, data in (check.content or {}).items():
            if filename.endswith(".in"):
                files[f"tests/{name}.in"] = _as_bytes(data)

    if settings is None:
        settings = get_task_info(task)
    return make_package(task, files, _jsonable(settings))


def solutions_from_homeworks(homeworks: list, exclude: str = None) -> dict:
    """Homework.content -> {user: {files, timestamp}} для run_task."""
    solutions = {}
    for hw in homeworks:
        if exclude is not None and hw.USER_ID == exclude:
            continue
        files = {path: _as_bytes(data) for path, data in (hw.content or {}).items()}
        solutions[hw.USER_ID] = {"files": files, "timestamp": hw.timestamp}
    return solutions


def run_validators(solution: Solution) -> list:
    """Запускает существующие Check(category=validate) и сохраняет CheckResult.

    Допуск/балл остаётся за старым score: мы лишь продуцируем те же CheckResult,
    что и hworker.check.validate.validate.
    """
    results = []
    for check_id in (solution.checks or {}):
        checker = search(Check, Criteria("ID", "==", check_id), first=True)
        if checker is None or checker.category != CheckCategoryEnum.validate:
            continue
        result = validate_wo_store(checker, solution)
        store(result)
        results.append(result)
    return results


def run_task_hworker(
    task: str,
    kind: str = "preliminary",
    runner=None,
    reference_user: str = None,
    settings: dict = None,
    diagnostics: bool = False,
):
    """Входная точка модуля для старых объектов HWorker.

    Берёт Homework задачи из депота, строит TestPackage из Homework
    преподавателя и solutions из остальных Homework, затем вызывает run_task.
    """
    from .. import make

    info = settings if settings is not None else get_task_info(task)
    ref = reference_user or (info.get("reference_user") if isinstance(info, dict) else None)
    if not ref and isinstance(info, dict):
        checks = info.get("checks") or {}
        if checks:
            ref = next(iter(checks)).split(":", 1)[0]
    if not ref:
        raise ValueError("reference_user is required (config [tasks.<task>].reference_user)")

    homeworks = list(search(Homework, Criteria("TASK_ID", "==", task), actual=True))
    teacher_hw = next((hw for hw in homeworks if hw.USER_ID == ref), None)
    if teacher_hw is None:
        raise ValueError(f"no teacher homework for {ref!r} at {task!r}")

    teacher_solution = make.get_solution(teacher_hw)
    teacher_checks = make.get_checks(teacher_hw)
    package = package_from_teacher(task, teacher_solution, teacher_checks, info)
    solutions = solutions_from_homeworks(homeworks, exclude=ref)
    student_solutions = {
        hw.USER_ID: make.get_solution(hw) for hw in homeworks if hw.USER_ID != ref
    }

    summary = run_task(task, kind, runner, package, solutions, diagnostics=diagnostics)
    for solution in student_solutions.values():
        if solution is not None:
            run_validators(solution)
    return summary
