"""Migration/seed tests for the local task-management SQLite index.

In-memory SQLite parses the tracked migration; temp files verify checksum and
foreign-key/partial-index enforcement.
"""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pytest

from task_management import TaskManager
from task_management.errors import MigrationError
from task_management.migrations import (
    MIGRATIONS_DIR,
    apply_migrations,
    load_migrations,
    split_sql_statements,
)
from task_management_fixtures import *  # noqa: F401,F403

NON_TERMINAL = (
    "open",
    "in_progress",
    "accepted",
    "shipping_ready",
    "shipped",
    "inventoried",
    "validating",
    "validated",
    "deliverable_ready",
)


def _memory_connection():
    connection = sqlite3.connect(":memory:", isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def test_ddl_parses_in_memory_and_creates_expected_tables():
    connection = _memory_connection()
    applied = apply_migrations(connection)
    assert applied == [1, 2]
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    assert {
        "schema_migrations",
        "tasks",
        "task_document_refs",
        "allowed_status_transitions",
        "task_events",
        "task_required_refs",
        "task_links",
        "agent_claims",
        "task_artifacts",
        "task_evaluations",
        "task_storage_targets",
        "task_inventory_records",
        "task_validations",
        "task_deliverables",
    } <= tables


def test_transition_seed_covers_every_nonterminal_failed_quarantine_and_close():
    connection = _memory_connection()
    apply_migrations(connection)
    edges = {
        (row[0], row[1])
        for row in connection.execute(
            "SELECT from_status, to_status FROM allowed_status_transitions"
        )
    }
    for status in NON_TERMINAL:
        assert (status, "failed") in edges, status
        assert (status, "quarantined") in edges, status
    for status in NON_TERMINAL:
        if status == "deliverable_ready":
            assert (status, "closed") in edges
        else:
            assert (status, "closed") in edges, status
    # terminal states have no outgoing rows
    for terminal in ("closed", "failed", "quarantined"):
        assert not [edge for edge in edges if edge[0] == terminal]


def test_state_machine_normal_chain_seed_exists():
    connection = _memory_connection()
    apply_migrations(connection)
    edges = {
        (row[0], row[1])
        for row in connection.execute(
            "SELECT from_status, to_status FROM allowed_status_transitions"
        )
    }
    chain = [
        ("open", "in_progress"),
        ("in_progress", "accepted"),
        ("accepted", "shipping_ready"),
        ("shipping_ready", "shipped"),
        ("shipped", "inventoried"),
        ("inventoried", "validating"),
        ("validating", "validated"),
        ("validated", "deliverable_ready"),
        ("deliverable_ready", "closed"),
    ]
    for edge in chain:
        assert edge in edges, edge


def test_status_simplification_migrates_existing_rows_and_events(tmp_path):
    legacy_dir = tmp_path / "legacy-migrations"
    legacy_dir.mkdir()
    (legacy_dir / "0001_initial.sql").write_bytes(
        (MIGRATIONS_DIR / "0001_initial.sql").read_bytes()
    )
    connection = _memory_connection()
    assert apply_migrations(connection, legacy_dir) == [1]

    for task_id, status, transitions in (
        (
            "legacy_accepted",
            "proposed",
            [
                ("proposed", "planned"),
                ("planned", "claimed"),
                ("claimed", "in_progress"),
                ("in_progress", "awaiting_evaluation"),
                ("awaiting_evaluation", "accepted"),
            ],
        ),
        (
            "legacy_open",
            "proposed",
            [("proposed", "planned"), ("planned", "claimed")],
        ),
    ):
        connection.execute(
            "INSERT INTO tasks(task_id, task_doc_path, work_type, contract_ref, "
            "current_status, created_by) VALUES (?, ?, 'production', 'contract:x', ?, 'A')",
            (task_id, f"tasks/{task_id}.md", status),
        )
        connection.execute(
            "INSERT INTO task_events(task_id, event_type, actor) VALUES (?, 'created', 'A')",
            (task_id,),
        )
        for index, (from_status, to_status) in enumerate(transitions, start=1):
            connection.execute(
                "INSERT INTO task_events(task_id, event_type, from_status, to_status, "
                "actor, occurred_at) VALUES (?, 'status_changed', ?, ?, 'A', ?)",
                (
                    task_id,
                    from_status,
                    to_status,
                    f"2026-10-16T12:00:{index:02d}.000Z",
                ),
            )
    assert connection.execute(
        "SELECT current_status FROM tasks WHERE task_id = 'legacy_accepted'"
    ).fetchone()[0] == "accepted"
    assert connection.execute(
        "SELECT current_status FROM tasks WHERE task_id = 'legacy_open'"
    ).fetchone()[0] == "claimed"

    assert apply_migrations(connection) == [2]
    assert connection.execute(
        "SELECT current_status FROM tasks WHERE task_id = 'legacy_accepted'"
    ).fetchone()[0] == "accepted"
    assert connection.execute(
        "SELECT current_status FROM tasks WHERE task_id = 'legacy_open'"
    ).fetchone()[0] == "open"
    events = connection.execute(
        "SELECT from_status, to_status FROM task_events "
        "WHERE task_id = 'legacy_accepted' AND event_type = 'status_changed' "
        "ORDER BY event_id"
    ).fetchall()
    assert [tuple(event) for event in events] == [
        ("open", "in_progress"),
        ("in_progress", "accepted"),
    ]
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "UPDATE tasks SET current_status = 'proposed' "
            "WHERE task_id = 'legacy_open'"
        )


def test_migration_is_idempotent(tmp_path):
    db = tmp_path / "tm.db"
    first = TaskManager(db)
    assert first.initialize() == []
    second = TaskManager(db)
    assert second.initialize() == []
    connection = sqlite3.connect(db)
    rows = connection.execute(
        "SELECT version, checksum FROM schema_migrations"
    ).fetchall()
    connection.close()
    expected = [
        (
            version,
            hashlib.sha256(
                (MIGRATIONS_DIR / filename).read_bytes()
            ).hexdigest(),
        )
        for version, filename in (
            (1, "0001_initial.sql"),
            (2, "0002_simplify_statuses.sql"),
        )
    ]
    assert rows == expected


def test_checksum_mismatch_fails_closed(db_path):
    TaskManager(db_path)
    connection = sqlite3.connect(db_path)
    connection.execute("UPDATE schema_migrations SET checksum = 'deadbeef' WHERE version = 1")
    connection.commit()
    connection.close()
    with pytest.raises(MigrationError, match="checksum mismatch"):
        TaskManager(db_path)


def test_foreign_keys_and_partial_unique_claim_index(db_path, manager):
    task = manager.create("tasks/t1.md", "contract:x", "A")
    manager.plan(task, "A", "docs/plan.md", [])
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.execute(
            "INSERT INTO task_events(event_id, task_id, event_type, actor) "
            "VALUES (999, 'missing-task', 'correction', 'A')"
        )
    except sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError("foreign key should reject missing task")
    # two active claims are blocked by the partial unique index
    connection.execute(
        "INSERT INTO agent_claims(claim_id, task_id, agent_id, expires_at) "
        "VALUES (101, ?, 'A', '2999-01-01T00:00:00.000Z')",
        (task,),
    )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO agent_claims(claim_id, task_id, agent_id, expires_at) "
            "VALUES (102, ?, 'B', '2999-01-01T00:00:00.000Z')",
            (task,),
        )
    connection.close()


def test_append_only_event_triggers_block_update_and_delete(manager, db_path):
    task = manager.create("tasks/t1.md", "contract:x", "A")
    connection = sqlite3.connect(db_path)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "UPDATE task_events SET actor = 'B' WHERE task_id = ?", (task,)
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("DELETE FROM task_events WHERE task_id = ?", (task,))
    connection.close()


def test_split_sql_handles_trigger_blocks():
    migrations = load_migrations()
    statements = split_sql_statements(migrations[0].sql)
    assert any("CREATE TRIGGER task_status_transition_guard" in s for s in statements)
    assert any("INSERT INTO allowed_status_transitions" in s for s in statements)


def test_missing_applied_migration_file_fails_closed(tmp_path, db_path):
    TaskManager(db_path)
    # Create a scratch migration directory that lacks version 1.
    directory = tmp_path / "migrations"
    directory.mkdir()
    (directory / "0002_extra.sql").write_text("SELECT 1;", encoding="utf-8")
    connection = sqlite3.connect(db_path, isolation_level=None)
    with pytest.raises(MigrationError, match="missing from disk"):
        apply_migrations(connection, directory)
    connection.close()
