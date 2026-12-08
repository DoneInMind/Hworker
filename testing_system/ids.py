"""Идентификаторы и ключи тестирующей системы.

Два уровня идентичности:
  recipe_key(tag, ...) — «как вычислить»: хэши прямых зависимостей + параметры;
  value_hash(...)      — «что получилось»: хэш значения объекта.

Родители включают в свой ключ хэш *значения* зависимости (а не её рецепт),
поэтому изменение рецепта без изменения значения не инвалидирует потомков.
"""
import hashlib
import json

KINDS = ("preliminary", "final")
REFERENCE_AUTHOR = "package"


def digest(data: bytes) -> str:
    """SHA-256 от байтов, 64 hex."""
    return hashlib.sha256(data).hexdigest()


def files_digest(files: dict[str, bytes], entry: str = "") -> str:
    """Хэш набора файлов (POSIX-пути + содержимое), не зависит от порядка."""
    h = hashlib.sha256(entry.encode() + b"\0")
    for path in sorted(files):
        h.update(path.encode() + b"\0" + digest(files[path]).encode() + b"\0")
    return h.hexdigest()


def json_digest(obj) -> str:
    """Хэш JSON-сериализуемого описания (settings/environment)."""
    return digest(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode())


def recipe_key(tag: str, *parts) -> str:
    """Непрозрачный ключ-рецепт: тег + компоненты/параметры прямых зависимостей."""
    return digest(json.dumps([tag, *parts], ensure_ascii=False, sort_keys=False).encode())




def reference_hash(files: dict[str, bytes]) -> str:
    return files_digest(files, "prog.py")


def validator_hash(files: dict[str, bytes]) -> str:
    return files_digest(files, "validator.py")


def settings_hash(settings: dict) -> str:
    return json_digest(settings)


def limits_hash(limits: dict) -> str:
    return json_digest(limits)


def env_hash(env: dict) -> str:
    return json_digest(env)


def compare_hash(mode: str, eps: float) -> str:
    return json_digest({"mode": mode, "eps": eps})


def ref_tests_hash(inputs: dict[str, bytes]) -> str:
    return json_digest({"tests": sorted(digest(v) for v in inputs.values())})


def negatives_hash(inputs: dict[str, bytes]) -> str:
    return json_digest({"negatives": sorted(digest(v) for v in inputs.values())})


def package_tag(ref_h: str, val_h: str, set_h: str, ref_tests_h: str, neg_h: str) -> str:
    return recipe_key("package", ref_h, val_h, set_h, ref_tests_h, neg_h)




def expected_value_hash(stdout: bytes) -> str:
    return digest(stdout)


def validity_value_hash(status: str, code: str) -> str:
    return json_digest({"status": status, "code": code})


def run_value_hash(termination: str, exit_code: int, stdout_hash: str, failure_class: str) -> str:
    return json_digest(
        {"termination": termination, "exit_code": exit_code, "stdout": stdout_hash, "failure": failure_class}
    )




def expected_key(in_h: str, ref_h: str, lim_h: str, env_h: str) -> str:
    return recipe_key("exp", in_h, ref_h, lim_h, env_h)


def validity_key(in_h: str, val_h: str, lim_h: str, env_h: str) -> str:
    return recipe_key("val", in_h, val_h, lim_h, env_h)


def status_key(in_h: str, dec_h: str, exp_h: str, val_h: str = "") -> str:
    if val_h:
        return recipe_key("status", in_h, dec_h, exp_h, val_h)
    return recipe_key("status", in_h, dec_h, exp_h)


def validation_key(val_h: str, in_h: str) -> str:
    return recipe_key("tvalidation", val_h, in_h)


def run_key(prog_h: str, in_h: str, lim_h: str, env_h: str) -> str:
    return recipe_key("run", prog_h, in_h, lim_h, env_h)


def verdict_key(user: str, task: str, sol_h: str, in_h: str) -> str:


    return recipe_key("verdict", user, task, sol_h, in_h)


def outcome_key(run_h: str, exp_h: str, cmp_h: str) -> str:

    return recipe_key("outcome", run_h, exp_h, cmp_h)


def pool_key(task: str, package_tag: str, entries) -> str:
    return recipe_key("pool", task, package_tag, json_digest(sorted(entries)))


def solutions_digest(solutions) -> str:
    return json_digest(sorted((u, s["solution_hash"]) for u, s in solutions.items()))


def round_digest(pkg_h: str, env_h: str, pool_id: str, sol_digest: str) -> str:
    return recipe_key("round", pkg_h, env_h, pool_id, sol_digest)




def package_id(task: str, tag: str) -> str:
    return f"{task}@{tag}"


def parse_report_id(user: str, task: str) -> str:
    return f"{user}:{task}"


def test_case_id(author: str, task: str, name: str) -> str:
    return f"{author}:{task}/{name}"


def test_run_id(task: str, kind: str) -> str:
    if kind not in KINDS:
        raise ValueError(f"Unknown test run kind {kind!r}, expected one of {KINDS}")
    return f"{task}:{kind}"
