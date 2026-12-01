"""Property-тесты для нового ids.py (структурированные ключи, компонентные хэши)."""

import ids


def test_digest_stable():
    assert ids.digest(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert len(ids.digest(b"")) == 64


def test_files_digest_order_path_entry():
    files = {"b.py": b"2", "a.py": b"1"}
    assert ids.files_digest(files) == ids.files_digest({"a.py": b"1", "b.py": b"2"})
    assert ids.files_digest(files) != ids.files_digest({"a.py": b"2", "b.py": b"1"})
    assert ids.files_digest(files) != ids.files_digest(files, entry="prog.py")


def test_json_digest_key_order():
    assert ids.json_digest({"a": 1, "b": 2}) == ids.json_digest({"b": 2, "a": 1})


def test_recipe_key_tag_and_order():
    assert ids.recipe_key("x", "a", "b") == ids.recipe_key("x", "a", "b")
    assert ids.recipe_key("x", "a", "b") != ids.recipe_key("y", "a", "b")
    assert ids.recipe_key("x", "a", "b") != ids.recipe_key("x", "b", "a")


def test_component_hashes():
    ref = {"prog.py": b"print(1)\n"}
    val = {"validator.py": b"import sys\nsys.exit(0)\n"}
    assert ids.reference_hash(ref) != ids.validator_hash(val)
    assert ids.settings_hash({"t": 1.0}) == ids.settings_hash({"t": 1.0})


def test_value_hashes():
    assert ids.expected_value_hash(b"ok") == ids.digest(b"ok")
    v1 = ids.run_value_hash("exited", 0, ids.digest(b"ok"), "none")
    v2 = ids.run_value_hash("exited", 0, ids.digest(b"ok"), "timeout")
    assert v1 != v2
    assert ids.validity_value_hash("valid", "") != ids.validity_value_hash("invalid", "")


def test_keys_depend_on_all_parts():
    assert ids.run_key("p", "i", "l", "e") == ids.run_key("p", "i", "l", "e")
    assert ids.run_key("p", "i", "l", "e") != ids.run_key("p", "i", "l", "e2")
    assert ids.verdict_key("u", "t", "s", "i") == ids.verdict_key("u", "t", "s", "i")
    assert ids.verdict_key("u", "t", "s", "i") != ids.verdict_key("u", "t", "s", "i2")
    assert ids.verdict_key("u", "t", "s", "i") != ids.verdict_key("u2", "t", "s", "i")
    assert ids.outcome_key("r", "x", "c") == ids.outcome_key("r", "x", "c")
    assert ids.outcome_key("r", "x", "c") != ids.outcome_key("r", "x", "c2")
    assert ids.status_key("i", "d", "x") != ids.status_key("i", "d", "x2")


def test_package_tag_and_id():
    tag = ids.package_tag("r", "q", "s", "rt", "n")
    assert ids.package_id("t", tag) == f"t@{tag}"
    assert tag != ids.package_tag("r2", "q", "s", "rt", "n")


def test_test_run_id_validation():
    assert ids.test_run_id("t", "final") == "t:final"
    try:
        ids.test_run_id("t", "bogus")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown kind must raise")


def test_round_digest():
    solutions = {"alice": {"solution_hash": "a"}, "bob": {"solution_hash": "b"}}
    base = ids.round_digest("pkg", "env", ["i2", "i1"], solutions)
    assert base == ids.round_digest("pkg", "env", ["i1", "i2"], solutions)
    assert base != ids.round_digest("pkg", "env2", ["i1", "i2"], solutions)
    assert base != ids.round_digest("pkg", "env", ["i1"], solutions)
