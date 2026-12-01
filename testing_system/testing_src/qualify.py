"""Квалификация пакета и тестов (заглушки + кэш статусов).

Валидатор всегда принимает вход; эталон возвращает вход как ожидаемый вывод.
qualify_one/qualify_inputs переиспользуют уже сохранённый TestStatus по ключу.
"""

import datetime

from ..depot import search, store_many
from ..depot.objects import Criteria, PackageStatus, TestStatus
from . import ids


def environment_hash(runner, limits) -> str:
    return ids.env_hash({**runner.environment(), "limits": limits.as_dict()})


def qualify_package(package, env_h: str) -> PackageStatus:
    return PackageStatus(
        ID=package.ID,
        TASK_ID=package.TASK_ID,
        timestamp=datetime.datetime.now().timestamp(),
        ok=True,
        errors=[],
        warnings=[],
        env_hash=env_h,
    )


def reference_expected(package, data: bytes) -> bytes:
    # Заглушка: ожидаемый вывод = вход (echo).
    return data


def qualify_one(package, input_hash: str, data: bytes, runner, limits) -> tuple[TestStatus, bool]:
    """Квалификация одного входа с кэшем. Возвращает (status, computed)."""
    env_h = environment_hash(runner, limits)
    dec = ids.validity_value_hash("valid", "")
    expected = reference_expected(package, data)
    exp = ids.expected_value_hash(expected)
    key = ids.status_key(input_hash, dec, exp)

    cached = search(TestStatus, Criteria("ID", "==", key), first=True)
    if cached is not None and cached.env_hash == env_h:
        return cached, False

    status = TestStatus(
        ID=key,
        TASK_ID=package.TASK_ID,
        timestamp=datetime.datetime.now().timestamp(),
        input_hash=input_hash,
        env_hash=env_h,
        decision_value_hash=dec,
        expected_value_hash=exp,
        status="valid",
        reason="",
        expected_output=expected,
    )
    store_many([status])
    return status, True


def qualify_inputs(package, inputs: dict, runner, limits) -> dict:
    statuses = {}
    for h, data in inputs.items():
        statuses[h], _ = qualify_one(package, h, data, runner, limits)
    return statuses
