"""Квалификация пакета и входов: обязательный эталонный код как источник ожидания."""

import datetime
import importlib.util
import tempfile
from pathlib import Path

from ..depot import search, store_many
from ..depot.objects import Criteria, PackageStatus, TestStatus, TestValidation
from . import ids
from .execute import run_program
from .package import reference_files


def environment_hash(runner, limits) -> str:
    return ids.env_hash({**runner.environment(), "limits": limits.as_dict()})


def qualify_package(package, env_h: str) -> PackageStatus:
    files = getattr(package, "files", None)
    files = files if isinstance(files, dict) else {}
    errors = []
    warnings = []
    if "prog.py" not in reference_files(files):
        errors.append("no reference program")
    if not any(k.startswith("tests/") and k.endswith(".in") for k in files):
        warnings.append("no reference tests")
    return PackageStatus(
        ID=package.ID,
        TASK_ID=package.TASK_ID,
        timestamp=datetime.datetime.now().timestamp(),
        ok=not errors,
        errors=errors,
        warnings=warnings,
        env_hash=env_h,
    )


def _expected_from_reference(package, input_hash: str, data: bytes, runner, limits):
    ref = reference_files(getattr(package, "files", None) or {})
    if "prog.py" not in ref:
        return None, "no_reference"
    results, *_ = run_program(runner, ref, "prog.py", {input_hash: data}, limits)
    result = results.get(input_hash)
    if result is None or result.termination != "exited" or result.exit_code != 0:
        return None, "reference_failed"
    return result.stdout, ""


def _run_input_validator(source: bytes, data: bytes) -> tuple[str, str]:
    """Выполняет input-валидатор из пакета. Контракт: validator(data) -> bool | (bool, reason)."""
    with tempfile.TemporaryDirectory(prefix="hworker_input_validator_") as tmp:
        path = Path(tmp) / "validator.py"
        path.write_bytes(source)
        spec = importlib.util.spec_from_file_location("hworker_input_validator", path)
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
            fn = getattr(module, "validator", None) or getattr(module, "validate", None)
            if fn is None:
                return "invalid", "validator_missing"
            result = fn(data)
            if isinstance(result, (tuple, list)) and len(result) == 2:
                ok, reason = result
            else:
                ok, reason = bool(result), ""
            if ok:
                return "valid", ""
            return "invalid", str(reason)
        except Exception as exc:
            return "invalid", f"validator_error:{type(exc).__name__}:{exc}"


def _input_validation(package, input_hash: str, data: bytes) -> tuple[str, str, str]:
    files = getattr(package, "files", None)
    files = files if isinstance(files, dict) else {}
    if "validator.py" not in files:
        return "valid", "", ""
    vh = package.validator_hash
    key = ids.validation_key(vh, input_hash)
    cached = search(TestValidation, Criteria("ID", "==", key), first=True)
    if cached is not None and cached.validator_hash == vh:
        return cached.status, cached.reason, vh

    status, reason = _run_input_validator(files["validator.py"], data)
    store_many(
        [
            TestValidation(
                ID=key,
                TASK_ID=package.TASK_ID,
                timestamp=datetime.datetime.now().timestamp(),
                input_hash=input_hash,
                validator_hash=vh,
                status=status,
                reason=reason,
            )
        ]
    )
    return status, reason, vh


def qualify_one(package, input_hash: str, data: bytes, runner, limits) -> tuple[TestStatus, bool]:
    """Квалификация одного входа с кэшем; ожидание — вывод эталона."""
    env_h = environment_hash(runner, limits)
    v_status, v_reason, vh = _input_validation(package, input_hash, data)
    if v_status != "valid":
        status = "invalid"
        reason = v_reason
        expected = b""
    else:
        expected, reason = _expected_from_reference(package, input_hash, data, runner, limits)
        if expected is not None:
            status = "valid"
            reason = ""
        else:
            status = "invalid"
            expected = b""
            reason = reason or "no_reference"

    decision = ids.validity_value_hash(status, reason)
    exp = ids.expected_value_hash(expected)
    key = ids.status_key(input_hash, decision, exp, vh)

    cached = search(TestStatus, Criteria("ID", "==", key), first=True)
    if cached is not None and cached.env_hash == env_h:
        return cached, False

    obj = TestStatus(
        ID=key,
        TASK_ID=package.TASK_ID,
        timestamp=datetime.datetime.now().timestamp(),
        input_hash=input_hash,
        env_hash=env_h,
        decision_value_hash=decision,
        expected_value_hash=exp,
        status=status,
        reason=reason,
        expected_output=expected,
    )
    store_many([obj])
    return obj, True


def qualify_inputs(package, inputs: dict, runner, limits) -> dict:
    statuses = {}
    for h, data in inputs.items():
        statuses[h], _ = qualify_one(package, h, data, runner, limits)
    return statuses
