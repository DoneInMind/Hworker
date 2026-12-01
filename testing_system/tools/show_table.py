"""Показывает реальную таблицу из БД и где лежат данные."""

import os
import sqlite3
import sys
import uuid

WORK = os.path.join(os.getcwd(), "work", "HWorker-main")
sys.path.insert(0, WORK)

import hworker.depot.database.common as common  # noqa: E402

DB = os.path.join(os.getcwd(), "tmp", f"show_table_{uuid.uuid4().hex}_test.db")
common._database_path = DB

from hworker.testing import StubRunner, make_package, run_task  # noqa: E402

TASK = "show_table_task"
runner = StubRunner()


def main():
    package = make_package(
        TASK,
        {
            "reference/prog.py": b"print(input())\n",
            "validator.py": b"",
            "tests/01.in": b"1\n",
        },
        {"time_limit": 1.0},
    )
    run_task(
        TASK,
        "preliminary",
        runner=runner,
        package=package,
        solutions={
            "alice": {"files": {"prog.py": b"print(input())\n", "check/01.in": b"2\n"}, "timestamp": 1_700_000_000.0},
            "bob": {"files": {"prog.py": b"print(input())\n"}, "timestamp": 1_700_000_001.0},
        },
    )

    conn = sqlite3.connect(DB)
    lines = []
    lines.append(f"DB file: {DB}")
    lines.append(f"size: {os.path.getsize(DB)} bytes")
    lines.append(f"page_size: {conn.execute('PRAGMA page_size').fetchone()[0]}")
    lines.append(f"page_count: {conn.execute('PRAGMA page_count').fetchone()[0]}")
    lines.append("")

    lines.append("TABLES (name, rootpage):")
    for name, root in conn.execute("SELECT name, rootpage FROM sqlite_master WHERE type='table' ORDER BY rootpage"):
        lines.append(f"  {name:<20} rootpage={root}")

    lines.append("")
    lines.append("=== verdict: DDL ===")
    ddl = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='verdict'").fetchone()[0]
    lines.append(ddl)

    lines.append("")
    lines.append("=== verdict: columns (cid, name, type, notnull, pk) ===")
    for row in conn.execute("PRAGMA table_info(verdict)"):
        lines.append(f"  {row[0]:>2}  {row[1]:<22} {row[2]:<10} notnull={row[3]} pk={row[4]}")

    lines.append("")
    lines.append("=== verdict: indexes ===")
    for idx in conn.execute("PRAGMA index_list(verdict)"):
        name = idx[1]
        cols = [r[2] for r in conn.execute(f"PRAGMA index_info('{name}')")]
        lines.append(f"  {name}: {cols}")

    lines.append("")
    lines.append("=== verdict: rows ===")
    cur = conn.execute(
        "SELECT ID, USER_ID, TASK_ID, timestamp, solution_hash, input_hash, "
        "run_value_hash, expected_value_hash, package_tag, run_ID FROM verdict"
    )
    names = [d[0] for d in cur.description]
    for row in cur:
        lines.append("  " + ", ".join(f"{n}={v}" for n, v in zip(names, row)))

    lines.append("")
    lines.append("=== run_result: row with BLOB ===")
    cur = conn.execute(
        "SELECT ID, program_hash, input_hash, value_hash, termination, exit_code, stdout, stdout_size, stdout_complete "
        "FROM run_result LIMIT 1"
    )
    names = [d[0] for d in cur.description]
    for row in cur:
        lines.append("  " + ", ".join(f"{n}={v!r}" for n, v in zip(names, row)))

    with open("table_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("written table_report.txt")


if __name__ == "__main__":
    main()
