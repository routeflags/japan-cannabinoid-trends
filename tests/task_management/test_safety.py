"""Safety guards: no secrets, no body/payload persistence, no raw edits."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from pathlib import Path

import pytest

from task_management import TaskManager
from task_management.errors import InputRejected, SchemaValidationError, TransitionRejected
from task_management_fixtures import *  # noqa: F401,F403

ARTIFACT = "datasets/demo/data/processed/out.csv"
REPO_ROOT = Path(__file__).resolve().parents[2]


def test_secret_like_values_are_rejected_without_persistence(db_path, manager):
    secret = "".join(["sk-", "x" * 24])
    with pytest.raises(InputRejected) as error:
        manager.create("tasks/t_secret.md", f"contract:{secret}", "AGENT")
    assert secret not in str(error.value)
    with pytest.raises(InputRejected) as error:
        manager.create(
            "tasks/t_secret.md", "contract:x", "AGENT",
            study_ref=f"datasets/{secret}",
        )
    assert secret not in str(error.value)
    # also through artifact and evidence refs
    task = manager.create("tasks/t_secret2.md", "contract:x", "AGENT")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    manager.claim(task, "AGENT", 60)
    manager.start(task, "AGENT")
    with pytest.raises(InputRejected):
        manager.record_artifact(
            task, "AGENT", f"datasets/{secret}", "artifact", "processed",
            "public_candidate",
        )
    # verify db bytes never contain the token
    data = db_path.read_bytes()
    assert secret.encode() not in data


def test_token_assignment_and_bearer_and_private_key_rejected(manager):
    values = [
        "password=hunter2",
        "Bearer " + "a" * 20,
        "-----BEGIN RSA PRIVATE KEY-----",
        "ghp_" + "a" * 24,
        "AKIA" + "A" * 16,
    ]
    for index, value in enumerate(values):
        with pytest.raises(InputRejected):
            manager.create(
                f"tasks/t_tok{index}.md", "contract:x", "AGENT",
                study_ref=value,
            )
    assert manager.status()["summary"]["task_count"] == 0


def test_body_text_newlines_absolute_paths_and_oversize_are_rejected(manager):
    long_body = "docs/" + "a" * 600
    for bad, exc_type in (
        ("docs/" + "body\nmore", (InputRejected, SchemaValidationError)),
        ("/absolute/task.md", SchemaValidationError),
        ("~/home/task.md", SchemaValidationError),
        (long_body, (InputRejected, SchemaValidationError)),
    ):
        with pytest.raises(exc_type):
            manager.create(bad, "contract:x", "AGENT")
    with pytest.raises((InputRejected, SchemaValidationError)):
        manager.create("tasks/t_nested.md", "contract:x", "AGENT", study_ref={"payload": "x"})
    assert manager.status()["summary"]["task_count"] == 0


def test_nested_non_string_input_rejected(manager, make_task):
    task = make_task("task_nested")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    manager.claim(task, "AGENT", 60)
    manager.start(task, "AGENT")
    with pytest.raises((InputRejected, SchemaValidationError)):
        manager.record_artifact(
            task, "AGENT", ["not", "a", "ref"], "artifact", "processed",
            "public_candidate",
        )


def test_database_has_no_body_or_payload_columns_and_content_flags_zero(db_path, manager):
    task = manager.create("tasks/t_columns.md", "contract:x", "AGENT")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    manager.claim(task, "AGENT", 60)
    manager.start(task, "AGENT")
    manager.record_artifact(
        task, "AGENT", ARTIFACT, "artifact", "processed", "public_candidate"
    )
    connection = sqlite3.connect(db_path)
    tables = [
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    ]
    forbidden = {"body", "content", "payload", "raw_payload", "issue_body", "text", "prose"}
    for table in tables:
        columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
        assert not (columns & forbidden), (table, columns & forbidden)
    for table in ("task_artifacts", "task_document_refs"):
        assert all(
            row[0] == 0
            for row in connection.execute(
                f"SELECT content_stored_in_db FROM {table}"
            )
        )
    connection.close()


def test_task_doc_content_and_raw_payload_are_not_persisted(tmp_path, db_path):
    manager = TaskManager(db_path)
    sentinel = "TASK-BODY-SENTINEL-" + "9" * 20
    doc_path = tmp_path / "task.md"
    doc_path.write_text(f"# Task\n\n{sentinel}\n", encoding="utf-8")
    digest = hashlib.sha256(doc_path.read_bytes()).hexdigest()
    # Path outside repo is absolute and rejected; use a repo-relative path
    task = manager.create(
        ".agents/task-manager/tasks/task_doc.md",
        "contract:demo",
        "AGENT",
        task_doc_sha256=digest,
    )
    manager.plan(task, "AGENT", "docs/plan.md", [])
    manager.claim(task, "AGENT", 60)
    manager.start(task, "AGENT")
    raw_ref = "datasets/demo/data/raw/source/run-1/payload.json"
    manager.record_artifact(
        task, "AGENT", raw_ref, "input_ref", "raw", "restricted"
    )
    show = manager.show(task)
    assert show["task"]["task_doc_sha256"] == digest
    assert show["artifacts"][0]["data_layer"] == "raw"
    assert show["artifacts"][0]["content_stored_in_db"] == 0
    data = db_path.read_bytes()
    assert sentinel.encode() not in data
    assert b"raw payload sentinel" not in data


def test_structural_validation_is_separate_from_state_transition(manager, make_task):
    task = make_task("task_layers")
    # valid structure, invalid transition -> TransitionRejected and no event
    before = len(manager.show(task)["events"])
    with pytest.raises(TransitionRejected):
        manager.start(task, "AGENT")
    assert len(manager.show(task)["events"]) == before
    manager.plan(task, "AGENT", "docs/plan.md", [])
    manager.claim(task, "AGENT", 60)
    manager.start(task, "AGENT")
    # invalid structure -> SchemaValidationError and no artifact row
    with pytest.raises(SchemaValidationError):
        manager.record_artifact(
            task, "AGENT", ARTIFACT, "artifact", "not-a-layer", "public_candidate"
        )
    assert manager.show(task)["artifacts"] == []
    # safety rejection is InputRejected but not Cerberus schema error
    with pytest.raises(InputRejected) as error:
        manager.record_artifact(
            task, "AGENT", f"datasets/{''.join(['sk-', 'y' * 24])}",
            "artifact", "processed", "public_candidate",
        )
    assert not isinstance(error.value, SchemaValidationError)
    assert manager.show(task)["artifacts"] == []


def test_no_network_modules_imported_by_task_management():
    forbidden = re.compile(
        r"^\s*(?:import|from)\s+(socket|urllib|http\.client|requests|httpx|subprocess)\b",
        re.MULTILINE,
    )
    for path in sorted((REPO_ROOT / "src" / "task_management").rglob("*.py")):
        assert not forbidden.search(path.read_text(encoding="utf-8")), path


def test_default_index_paths_are_gitignored():
    import subprocess

    result = subprocess.run(
        [
            "git",
            "check-ignore",
            "--no-index",
            "-v",
            ".agents/task-manager/task-manager.db",
            ".agents/task-manager/task-manager.db-wal",
            ".agents/task-manager/tasks/task_001.md",
            ".agents/task-manager/issues/issue_001.md",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout.count(".gitignore") >= 4


def test_cerberus_only_imported_in_validation_core():
    imports = re.compile(r"^\s*(?:import|from)\s+cerberus\b", re.MULTILINE)
    offenders = []
    for path in sorted((REPO_ROOT / "src").rglob("*.py")):
        if imports.search(path.read_text(encoding="utf-8")):
            offenders.append(path.relative_to(REPO_ROOT).as_posix())
    assert offenders == ["src/validation/core.py"]
