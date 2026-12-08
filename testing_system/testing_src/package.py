"""Пакет задания: сборка TestPackage из каталога файлов (минимально)."""

import datetime

from ..depot.objects import TestPackage
from . import ids


def _strip_prefix(files: dict, prefix: str) -> dict:
    return {k[len(prefix):]: v for k, v in files.items() if k.startswith(prefix)}


def reference_files(files: dict) -> dict:
    if not isinstance(files, dict):
        return {}
    return _strip_prefix(files, "reference/")


def make_package(task: str, files: dict, settings: dict) -> TestPackage:
    files = files if isinstance(files, dict) else {}
    reference = reference_files(files)
    validator = {"validator.py": files["validator.py"]} if "validator.py" in files else {}
    ref_tests = {k[len("tests/"):]: v for k, v in files.items() if k.startswith("tests/") and k.endswith(".in")}
    negatives = {k[len("negative/"):]: v for k, v in files.items() if k.startswith("negative/")}
    rh = ids.reference_hash(reference)
    qh = ids.validator_hash(validator)
    sh = ids.settings_hash(settings)
    rth = ids.ref_tests_hash(ref_tests)
    nh = ids.negatives_hash(negatives)
    tag = ids.package_tag(rh, qh, sh, rth, nh)
    return TestPackage(
        ID=ids.package_id(task, tag),
        TASK_ID=task,
        timestamp=datetime.datetime.now().timestamp(),
        package_tag=tag,
        reference_hash=rh,
        validator_hash=qh,
        settings_hash=sh,
        ref_tests_hash=rth,
        negatives_hash=nh,
        files=dict(files),
        settings=dict(settings),
    )
