"""Read-only audit tests: every corruption fixture is detected without repair."""

from __future__ import annotations

import hashlib
import sqlite3

import pytest

from task_management import TaskManager
from task_management.errors import MigrationError
from task_management_fixtures import *  # noqa: F401,F403

ARTIFACT = "datasets/demo/data/processed/out.csv"


def _codes(report):
    return {finding["code"] for finding in report["findings"]}


def _connect(db_path):
    return sqlite3.connect(db_path)


def test_status_event_mismatch_detected(manager, make_task, db_path):
    task = make_task("task_mismatch")
    connection = _connect(db_path)
    connection.execute(
        "UPDATE tasks SET current_status = 'in_progress' WHERE task_id = ?", (task,)
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "status_event_mismatch" in _codes(report)
    assert report["summary"]["clean"] is False


def test_duplicate_active_claims_detected_when_index_broken(manager, make_task, db_path):
    task = make_task("task_dup_claim")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    connection = _connect(db_path)
    connection.execute("DROP INDEX one_active_claim_per_task")
    connection.execute(
        "INSERT INTO agent_claims(claim_id, task_id, agent_id, expires_at) "
        "VALUES (1, ?, 'A', '2999-01-01T00:00:00.000Z')",
        (task,),
    )
    connection.execute(
        "INSERT INTO agent_claims(claim_id, task_id, agent_id, expires_at) "
        "VALUES (2, ?, 'B', '2999-01-01T00:00:00.000Z')",
        (task,),
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "duplicate_active_claims" in _codes(report)


def test_accepted_without_pass_evaluation_and_cache_mismatch(manager, drive_accepted, db_path):
    task = drive_accepted("task_no_eval")["task"]
    connection = _connect(db_path)
    connection.execute("DELETE FROM task_evaluations WHERE task_id = ?", (task,))
    connection.commit()
    connection.close()
    report = manager.audit()
    codes = _codes(report)
    assert "accepted_without_pass_evaluation" in codes
    assert "required_ref_without_pass_result" in codes


def test_shipping_target_not_resolved_detected(manager, drive_shipping_ready, db_path):
    context = drive_shipping_ready("task_bad_target")
    connection = _connect(db_path)
    connection.execute(
        "UPDATE task_storage_targets SET resolved_result = 'fail' WHERE target_id = ?",
        (context["target"],),
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "shipping_target_not_resolved" in _codes(report)


def test_validated_without_inventory_detected(manager, drive_accepted, db_path):
    task = drive_accepted("task_no_inv")["task"]
    connection = _connect(db_path)
    connection.execute(
        "UPDATE tasks SET current_status = 'validated' WHERE task_id = ?", (task,)
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "validated_without_inventory" in _codes(report)


def test_deliverable_linked_to_non_pass_validation_detected(
    manager, drive_deliverable_ready, db_path
):
    context = drive_deliverable_ready("task_deliv_bad")
    connection = _connect(db_path)
    connection.execute(
        "UPDATE task_validations SET result = 'fail' WHERE validation_id = ?",
        (context["validation"],),
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "deliverable_without_pass_validation" in _codes(report)


def test_waiver_incomplete_and_gate_refs_unsatisfied_detected(manager, make_task, db_path):
    task = make_task("task_waiver_missing_time")
    manager.plan(task, "AGENT", "docs/plan.md", [("acceptance", "C:1"), ("storage", "S:1"), ("validation", "V:1")])
    connection = _connect(db_path)
    connection.execute(
        """
        UPDATE task_required_refs
        SET status = 'waived', waived_by = 'OWNER',
            waiver_reason_ref = 'docs/owner.md', waived_at = NULL
        WHERE task_id = ? AND ref = 'C:1'
        """,
        (task,),
    )
    connection.execute(
        "UPDATE tasks SET current_status = 'accepted' WHERE task_id = ?", (task,)
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    codes = _codes(report)
    assert "waiver_incomplete" in codes
    assert "acceptance_required_refs_unsatisfied" in codes


def test_required_refs_missing_for_stage_detected(manager, make_task, db_path):
    task = make_task("task_empty_refs")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    connection = _connect(db_path)
    connection.execute(
        "UPDATE tasks SET current_status = 'accepted' WHERE task_id = ?", (task,)
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "required_refs_missing_for_stage" in _codes(report)
    assert "accepted_without_pass_evaluation" in _codes(report)


def test_absolute_and_multiline_ref_detected_via_unchecked_column(manager, make_task, db_path):
    first = make_task("task_abs_a")
    second = make_task("task_abs_b")
    connection = _connect(db_path)
    connection.execute(
        """
        INSERT INTO task_links(link_id, from_task_id, to_task_id, link_type,
                               reason_ref, created_by, created_at)
        VALUES (1, ?, ?, 'related', '/absolute/ref.md', 'AGENT',
                '2026-10-16T12:00:00.000Z')
        """,
        (first, second),
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "absolute_or_multiline_path" in _codes(report)


def test_suspiciously_long_ref_detected(manager, make_task, db_path):
    task = make_task("task_long_ref")
    long_ref = "docs/" + "a" * 600
    connection = _connect(db_path)
    connection.execute(
        "UPDATE tasks SET task_doc_path = ? WHERE task_id = ?", (long_ref, task)
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "suspicious_long_ref" in _codes(report)


def test_progress_after_quarantine_detected(manager, make_task, db_path):
    task = make_task("task_quarantine_progress")
    manager.quarantine(task, "AGENT", "docs/quarantine.md")
    connection = _connect(db_path)
    next_event = connection.execute(
        "SELECT COALESCE(MAX(event_id), 0) + 1 FROM task_events"
    ).fetchone()[0]
    connection.execute(
        """
        INSERT INTO task_events(event_id, task_id, event_type, actor, occurred_at)
        VALUES (?, ?, 'shipped', 'AGENT', '2999-01-01T00:00:00.000Z')
        """,
        (next_event, task),
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "quarantined_progress_after_quarantine" in _codes(report)


def test_replan_lineage_inconsistency_detected(manager, make_task, db_path):
    old = make_task("task_old_audit")
    manager.fail(old, "AGENT", "docs/fail.md")
    manager.replan(old, "AGENT", "tasks/task_new_audit.md", "docs/owner.md", "AGENT")
    connection = _connect(db_path)
    connection.execute(
        "UPDATE tasks SET current_status = 'open' WHERE task_id = ?", (old,)
    )
    connection.commit()
    connection.close()
    report = manager.audit()
    assert "replan_target_not_failed_or_quarantined" in _codes(report)


def test_audit_and_status_are_read_only(db_path, manager, make_task):
    task = make_task("task_readonly")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    manager.claim(task, "AGENT", 60)
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()
    report = manager.audit()
    status = manager.status()
    show = manager.show(task)
    after = hashlib.sha256(db_path.read_bytes()).hexdigest()
    assert before == after
    assert report["scope"] == "local_task_index"
    assert "not a global" in report["scope_note"]
    assert status["summary"]["task_count"] == 1
    assert show["task"]["task_id"] == task


def test_missing_required_schema_fails_closed_not_repaired(db_path, manager):
    connection = _connect(db_path)
    connection.execute("DROP TRIGGER task_status_transition_guard")
    connection.commit()
    connection.close()
    with pytest.raises(MigrationError):
        manager.audit()
