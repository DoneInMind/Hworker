"""Формирование прогонов: ключи, кэш RunResult, пакетный запуск (минимально)."""

import datetime

from ..depot import search, store_many
from ..depot.objects import Criteria, RunResult
from . import ids
from .runner import Limits, RawResult
from .verdict import failure_class


def environment_hash(runner, limits) -> str:
    return ids.env_hash({**runner.environment(), "limits": limits.as_dict()})


def to_raw(result: RunResult) -> RawResult:
    return RawResult(
        termination=result.termination,
        exit_code=result.exit_code,
        cpu=result.cpu,
        wall=result.wall,
        max_rss=result.max_rss,
        stdout=result.stdout,
        stderr=result.stderr,
        stdout_complete=result.stdout_complete,
    )


def run_program(runner, program, entry, inputs: dict, limits: Limits):
    """Запускает program на inputs (input_hash -> bytes), переиспользуя кэш.

    Возвращает (results: dict[input_hash, RawResult], program_hash, env_h, limits_h).
    """
    program_hash = ids.files_digest(program, entry)
    lim_h = ids.limits_hash(limits.as_dict())
    env_h = environment_hash(runner, limits)
    keys = {h: ids.run_key(program_hash, h, lim_h, env_h) for h in inputs}

    cached = {}
    for i in range(0, len(keys), 500):
        batch = list(keys.values())[i:i + 500]
        for rr in search(RunResult, Criteria("ID", "in", batch)):
            cached[rr.ID] = rr

    results = {}
    todo = {}
    for h, k in keys.items():
        if k in cached:
            results[h] = to_raw(cached[k])
        else:
            todo[h] = k

    if todo:
        raw = runner.run_batch(program, entry, [inputs[h] for h in todo], limits)
        now = datetime.datetime.now().timestamp()
        stored = []
        for h, r in zip(todo, raw):
            results[h] = r
            stdout_hash = ids.digest(r.stdout)
            value_hash = ids.run_value_hash(r.termination, r.exit_code, stdout_hash, failure_class(r))
            stored.append(
                RunResult(
                    ID=keys[h],
                    timestamp=now,
                    program_hash=program_hash,
                    input_hash=h,
                    limits_hash=lim_h,
                    env_hash=env_h,
                    value_hash=value_hash,
                    termination=r.termination,
                    exit_code=r.exit_code,
                    cpu=r.cpu,
                    wall=r.wall,
                    max_rss=r.max_rss,
                    stdout=r.stdout,
                    stdout_hash=stdout_hash,
                    stdout_size=len(r.stdout),
                    stderr=r.stderr,
                    stdout_complete=r.stdout_complete,
                )
            )
        store_many(stored)

    return results, program_hash, env_h, lim_h
