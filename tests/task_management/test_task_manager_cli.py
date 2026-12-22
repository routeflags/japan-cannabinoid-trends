"""CLI entry-point tests (subprocess, temp DB, no network)."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _run(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    existing = env.get("PYTHONPATH", "")
    src = str(REPO_ROOT / "src")
    env["PYTHONPATH"] = src + (os.pathsep + existing if existing else "")
    completed = subprocess.run(
        [sys.executable, "-m", "task_management.cli", *args],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    if check and completed.returncode != 0:
        raise AssertionError(
            f"command failed ({completed.returncode}): {' '.join(args)}\n"
            f"stdout={completed.stdout}\nstderr={completed.stderr}"
        )
    return completed


def _out(result: subprocess.CompletedProcess) -> str:
    return result.stdout.strip()


def test_cli_full_lifecycle_with_reports(tmp_path):
    db = str(tmp_path / "task-manager.db")
    init = _run("init", "--db", db, check=True)
    assert "applied migrations: [1, 2]" in init.stdout

    task = _out(_run(
        "create",
        "--task-doc", ".agents/task-manager/tasks/task_cli.md",
        "--contract-ref", "contract-ledger:demo",
        "--study-ref", "datasets/demo",
        "--created-by", "AGENT",
        "--db", db,
        check=True,
    ))
    assert task == "task_cli"
    _run(
        "plan", task,
        "--plan-ref", "docs/plan.md",
        "--required-ref", "acceptance:C:1",
        "--required-ref", "storage:S:1",
        "--required-ref", "validation:V:1",
        "--actor", "AGENT",
        "--db", db,
        check=True,
    )
    claim_id = _out(_run(
        "claim", task, "--agent", "AGENT", "--ttl-minutes", "60", "--db", db,
        check=True,
    ))
    assert claim_id == "1"
    _run("start", task, "--agent", "AGENT", "--db", db, check=True)
    artifact_ref = "datasets/demo/data/processed/out.csv"
    artifact_id = _out(_run(
        "record-artifact", task,
        "--ref", artifact_ref,
        "--role", "artifact",
        "--data-layer", "processed",
        "--sensitivity", "public_candidate",
        "--actor", "AGENT",
        "--db", db,
        check=True,
    ))
    assert artifact_id.startswith("artifact_")
    evaluation_id = _out(_run(
        "record-evaluation", task,
        "--artifact", artifact_ref,
        "--condition", "C:1",
        "--result", "pass",
        "--evaluator", "AGENT",
        "--evidence", "docs/evidence/e1.md",
        "--db", db,
        check=True,
    ))
    assert evaluation_id == "1"
    target_id = _out(_run(
        "resolve-storage-target", task,
        "--condition", "S:1",
        "--kind", "repository",
        "--target-ref", artifact_ref,
        "--result", "pass",
        "--evidence", "docs/evidence/s1.md",
        "--actor", "AGENT",
        "--db", db,
        check=True,
    ))
    _run(
        "prepare-shipping", task,
        "--artifact", artifact_ref,
        "--target", target_id,
        "--actor", "AGENT",
        "--db", db,
        check=True,
    )
    inventory_id = _out(_run(
        "record-inventory", task,
        "--artifact", artifact_ref,
        "--target", target_id,
        "--location", artifact_ref,
        "--sha256", "a" * 64,
        "--size", "12",
        "--format", "csv",
        "--tracking-state", "tracked",
        "--recorded-by", "AGENT",
        "--db", db,
        check=True,
    ))
    _run(
        "mark-shipped", task,
        "--artifact", artifact_ref,
        "--target", target_id,
        "--inventory", inventory_id,
        "--actor", "AGENT",
        "--db", db,
        check=True,
    )
    validation_id = _out(_run(
        "record-validation", task,
        "--artifact", artifact_ref,
        "--item", "V:1",
        "--result", "pass",
        "--inventory", inventory_id,
        "--mode", "automated",
        "--validated-by", "AGENT",
        "--evidence", "docs/evidence/v1.md",
        "--storage-condition", "S:1",
        "--db", db,
        check=True,
    ))
    deliverable_id = _out(_run(
        "mark-deliverable", task,
        "--artifact", artifact_ref,
        "--validation-id", validation_id,
        "--version-ref", "v0.1.0",
        "--actor", "AGENT",
        "--db", db,
        check=True,
    ))
    assert deliverable_id.startswith("deliverable_")
    status = json.loads(_out(_run(
        "status", "--format", "json", "--db", db, check=True
    )))
    assert status["summary"]["task_count"] == 1
    assert status["tasks"][0]["current_status"] == "deliverable_ready"
    show = json.loads(_out(_run(
        "show", task, "--format", "json", "--db", db, check=True
    )))
    assert show["task"]["task_id"] == task
    _run(
        "close", task,
        "--summary-ref", "docs/reports/summary.md",
        "--outcome", "deliverable",
        "--actor", "AGENT",
        "--db", db,
        check=True,
    )
    audit = json.loads(_out(_run(
        "audit", "--format", "json", "--db", db, check=True
    )))
    assert audit["summary"]["clean"] is True
    assert audit["summary"]["finding_count"] == 0


def test_cli_invalid_transition_exits_2_without_writing(tmp_path):
    db = str(tmp_path / "tm.db")
    task = _out(_run(
        "create", "--task-doc", "tasks/t_cli_fail.md",
        "--contract-ref", "contract:x", "--created-by", "AGENT",
        "--db", db, check=True,
    ))
    failed = _run("start", task, "--agent", "AGENT", "--db", db)
    assert failed.returncode == 2
    assert "task-manager error" in failed.stderr
    status = json.loads(_out(_run("status", "--format", "json", "--db", db, check=True)))
    assert status["tasks"][0]["current_status"] == "open"


def test_cli_audit_exit_one_on_finding_and_zero_on_warning(tmp_path):
    db = str(tmp_path / "tm.db")
    task = _out(_run(
        "create", "--task-doc", "tasks/t_audit_cli.md",
        "--contract-ref", "contract:x", "--created-by", "AGENT",
        "--db", db, check=True,
    ))
    connection = sqlite3.connect(db)
    connection.execute(
        "UPDATE tasks SET current_status = 'in_progress' WHERE task_id = ?", (task,)
    )
    connection.commit()
    connection.close()
    audit = _run("audit", "--db", db)
    assert audit.returncode == 1
    assert "status_event_mismatch" in audit.stdout

    db2 = str(tmp_path / "tm2.db")
    task2 = _out(_run(
        "create", "--task-doc", "tasks/t_warn.md",
        "--contract-ref", "contract:x", "--created-by", "AGENT",
        "--db", db2, check=True,
    ))
    _run(
        "plan", task2, "--plan-ref", "docs/plan.md", "--actor", "AGENT",
        "--db", db2, check=True,
    )
    _run("claim", task2, "--agent", "AGENT", "--ttl-minutes", "60", "--db", db2, check=True)
    connection = sqlite3.connect(db2)
    connection.execute(
        "UPDATE agent_claims SET expires_at = '2000-01-01T00:00:00.000Z'"
    )
    connection.commit()
    connection.close()
    warned = _run("audit", "--format", "json", "--db", db2)
    assert warned.returncode == 0
    payload = json.loads(warned.stdout)
    assert payload["summary"]["clean"] is True
    assert payload["summary"]["warning_count"] == 1


def test_cli_secret_and_missing_args_rejected_exit_2(tmp_path):
    db = str(tmp_path / "tm.db")
    secret = "sk-" + "z" * 24
    result = _run(
        "create", "--task-doc", "tasks/t_secret.md",
        "--contract-ref", f"contract:{secret}", "--created-by", "AGENT",
        "--db", db,
    )
    assert result.returncode == 2
    assert secret not in result.stderr
    missing = _run("create", "--task-doc", "tasks/t_missing.md", "--contract-ref", "c", "--db", db)
    assert missing.returncode == 2
    status = json.loads(_out(_run("status", "--format", "json", "--db", db, check=True)))
    assert status["summary"]["task_count"] == 0


def test_cli_non_deliverable_close_accepts_documented_hyphen_value(tmp_path):
    db = str(tmp_path / "tm.db")
    task = _out(_run(
        "create", "--task-doc", "tasks/t_cli_close.md",
        "--contract-ref", "contract:x", "--created-by", "AGENT",
        "--db", db, check=True,
    ))
    _run(
        "close", task,
        "--summary-ref", "docs/summary.md",
        "--outcome", "non-deliverable",
        "--non-deliverable-reason-ref", "docs/reason.md",
        "--actor", "AGENT",
        "--db", db,
        check=True,
    )
    show = json.loads(_out(_run(
        "show", task, "--format", "json", "--db", db, check=True
    )))
    assert show["task"]["current_status"] == "closed"


def test_cli_global_db_option_before_subcommand(tmp_path):
    db = str(tmp_path / "tm_global.db")
    result = _run("--db", db, "init", check=True)
    assert "initialized" in result.stdout
    assert Path(db).is_file()
