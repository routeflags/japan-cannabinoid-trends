"""Lifecycle / transition / close / fail / quarantine / replan behavior tests."""

from __future__ import annotations

import sqlite3

import pytest

from task_management import TaskManager
from task_management.errors import (
    InputRejected,
    SchemaValidationError,
    TransitionRejected,
)
from task_management_fixtures import *  # noqa: F401,F403

ARTIFACT = "datasets/demo/data/processed/out.csv"


def _status(manager, task):
    return manager.show(task)["task"]["current_status"]


def test_full_normal_lifecycle_and_audit_clean(manager, make_task):
    task = make_task("task_full")
    assert _status(manager, task) == "open"
    manager.plan(
        task,
        "AGENT",
        "docs/plan.md",
        [
            {"kind": "acceptance", "ref": "C:1", "source_doc_path": "docs/contract.md"},
            {"kind": "storage", "ref": "S:1", "source_doc_path": "docs/contract.md"},
            {"kind": "validation", "ref": "V:1", "source_doc_path": "docs/contract.md"},
        ],
    )
    assert _status(manager, task) == "open"
    manager.claim(task, "AGENT", 60)
    assert _status(manager, task) == "open"
    manager.start(task, "AGENT")
    assert _status(manager, task) == "in_progress"
    manager.record_artifact(
        task, "AGENT", ARTIFACT, "artifact", "processed", "public_candidate"
    )
    assert _status(manager, task) == "in_progress"
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", "pass", "AGENT", "docs/evidence/e1.md"
    )
    assert _status(manager, task) == "accepted"
    target = manager.resolve_storage_target(
        task, "AGENT", "S:1", "remote", ARTIFACT, "pass", "docs/evidence/s1.md"
    )
    assert _status(manager, task) == "accepted"  # remote is still not released
    manager.prepare_shipping(task, "AGENT", ARTIFACT, target)
    assert _status(manager, task) == "shipping_ready"
    inventory = manager.record_inventory(
        task,
        "AGENT",
        ARTIFACT,
        target,
        ARTIFACT,
        "csv",
        "tracked",
        "AGENT",
        sha256="b" * 64,
        size_bytes=42,
    )
    manager.mark_shipped(task, "AGENT", ARTIFACT, target, inventory)
    assert _status(manager, task) == "inventoried"
    validation = manager.record_validation(
        task,
        "AGENT",
        ARTIFACT,
        inventory,
        "V:1",
        "pass",
        "automated",
        "AGENT",
        "docs/evidence/v1.md",
        storage_condition_ref="S:1",
    )
    assert _status(manager, task) == "validated"
    deliverable = manager.mark_deliverable(
        task, "AGENT", ARTIFACT, validation, "v0.1.0", "rc:0.1.0"
    )
    assert _status(manager, task) == "deliverable_ready"
    show = manager.show(task)
    assert show["deliverables"][0]["deliverable_id"] == deliverable
    assert show["deliverables"][0]["status"] == "candidate"
    assert show["deliverables"][0]["release_ref"] is None
    manager.close(task, "AGENT", "docs/reports/summary.md", "deliverable")
    assert _status(manager, task) == "closed"
    show = manager.show(task)
    transitions = [
        (event["from_status"], event["to_status"])
        for event in show["events"]
        if event["event_type"] == "status_changed"
    ]
    assert transitions == [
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
    # annotation events never carry to_status
    assert all(
        event["to_status"] is None
        for event in show["events"]
        if event["event_type"] != "status_changed"
    )
    audit = manager.audit()
    assert audit["summary"]["clean"] is True, audit["findings"]
    status = manager.status()
    assert status["tasks"][0]["current_status"] == "closed"
    assert "not a global" in status["scope_note"]
    record = manager.export_task_record(task)
    assert record["task_id"] == task
    assert record["current_status"] == "closed"


def test_create_validation_and_duplicate(manager):
    task = manager.create("tasks/t1.md", "contract:demo", "AGENT")
    assert task == "t1"
    assert manager.show(task)["task"]["work_type"] == "production"
    with pytest.raises(TransitionRejected):
        manager.create("tasks/t1.md", "contract:demo", "AGENT")
    with pytest.raises(SchemaValidationError):
        manager.create("tasks/t2.md", "contract:demo", "AGENT", task_doc_sha256="bad")
    with pytest.raises(SchemaValidationError):
        manager.create("/absolute/t3.md", "contract:demo", "AGENT")
    with pytest.raises(InputRejected):
        manager.create("tasks/t4.md", "contract:demo", "AGENT" + "\nX")
    with pytest.raises(SchemaValidationError):
        manager.create("tasks/t5.md", "contract:demo", "AGENT", work_type="bogus")
    # no partial row / event from rejected creates
    assert manager.status()["summary"]["task_count"] == 1


def test_non_deliverable_close_requires_reason_and_no_deliverable(manager, make_task, drive_accepted):
    task = make_task("task_doc")
    with pytest.raises(InputRejected):
        manager.close(task, "AGENT", "docs/summary.md", "non_deliverable")
    manager.close(
        task, "AGENT", "docs/summary.md", "non_deliverable", "docs/reason.md"
    )
    assert _status(manager, task) == "closed"
    show = manager.show(task)
    assert {ref["doc_role"] for ref in show["document_refs"]} == {"summary", "reason"}
    assert manager.audit()["summary"]["clean"] is True

    accepted = drive_accepted("task_accepted")["task"]
    # non-deliverable close is allowed from any non-terminal state when no
    # deliverable exists; a deliverable task is rejected (tested separately).
    manager.close(
        accepted, "AGENT", "docs/summary2.md", "non_deliverable", "docs/reason2.md"
    )
    assert _status(manager, accepted) == "closed"
    with pytest.raises(TransitionRejected):
        manager.close(
            drive_accepted("task_deliverable_guard")["task"],
            "AGENT",
            "docs/summary3.md",
            "deliverable",
        )


def test_deliverable_close_rejects_non_deliverable_outcome(manager, drive_deliverable_ready):
    context = drive_deliverable_ready("task_deliv")
    task = context["task"]
    with pytest.raises(TransitionRejected):
        manager.close(
            task, "AGENT", "docs/summary.md", "non_deliverable", "docs/reason.md"
        )
    manager.close(task, "AGENT", "docs/summary.md", "deliverable")
    assert _status(manager, task) == "closed"


def test_terminal_states_cannot_rewind(manager, make_task):
    for name, terminal in (("task_fail", "failed"), ("task_q", "quarantined")):
        task = make_task(name)
        if terminal == "failed":
            manager.fail(task, "AGENT", "docs/reason.md")
        else:
            manager.quarantine(task, "AGENT", "docs/reason.md")
        with pytest.raises(TransitionRejected):
            manager.update_status(task, "AGENT", "in_progress", "docs/x.md")
        with pytest.raises(TransitionRejected):
            manager.claim(task, "AGENT", 60)
        with pytest.raises(TransitionRejected):
            manager.fail(task, "AGENT", "docs/x.md")
        with pytest.raises(TransitionRejected):
            manager.quarantine(task, "AGENT", "docs/x.md")
    closed_task = make_task("task_closed")
    manager.close(
        closed_task, "AGENT", "docs/summary.md", "non_deliverable", "docs/reason.md"
    )
    with pytest.raises(TransitionRejected):
        manager.fail(closed_task, "AGENT", "docs/x.md")
    with pytest.raises(TransitionRejected):
        manager.update_status(closed_task, "AGENT", "in_progress", "docs/x.md")


def test_fail_and_quarantine_from_any_nonterminal(manager, make_task, drive_accepted, drive_shipping_ready, drive_validated, drive_deliverable_ready):
    proposed = make_task("task_proposed")
    manager.fail(proposed, "AGENT", "docs/fail.md")
    assert _status(manager, proposed) == "failed"

    contexts = [
        drive_accepted("acc"),
        drive_shipping_ready("ship"),
        drive_validated("val"),
        drive_deliverable_ready("del"),
    ]
    for index, context in enumerate(contexts):
        task = context["task"]
        manager.quarantine(
            task, "AGENT", "docs/quarantine.md", ".quarantine/demo"
        )
        assert _status(manager, task) == "quarantined"
    assert manager.audit()["summary"]["clean"] is True

    # quarantine blocks downstream operations on a quarantined task
    blocked = drive_accepted("blocked")["task"]
    manager.quarantine(blocked, "AGENT", "docs/quarantine.md")
    with pytest.raises(TransitionRejected):
        manager.prepare_shipping(blocked, "AGENT", ARTIFACT, "missing")
    with pytest.raises(TransitionRejected):
        manager.mark_shipped(blocked, "AGENT", ARTIFACT, "missing", "missing")
    with pytest.raises(TransitionRejected):
        manager.mark_deliverable(blocked, "AGENT", ARTIFACT, 1, "v0.1.0")
    with pytest.raises(TransitionRejected):
        manager.record_validation(
            blocked, "AGENT", ARTIFACT, "inv", "V:1", "pass",
            "automated", "AGENT", "docs/evidence/v1.md",
        )


def test_fail_and_quarantine_require_reason_ref(manager, make_task):
    task = make_task("task_reason")
    with pytest.raises(InputRejected):
        manager.fail(task, "AGENT", "")
    with pytest.raises(InputRejected):
        manager.quarantine(task, "AGENT", "")
    assert _status(manager, task) == "open"


def test_replan_creates_new_task_with_bidirectional_links(manager, make_task):
    old = make_task("task_old", work_type="validation", study_ref="datasets/demo")
    manager.fail(old, "AGENT", "docs/fail.md")
    new = manager.replan(
        old, "AGENT", "tasks/task_new.md", "docs/owner-approval.md", "AGENT"
    )
    assert new == "task_new"
    old_show = manager.show(old)
    new_show = manager.show(new)
    assert old_show["task"]["current_status"] == "failed"
    assert new_show["task"]["current_status"] == "open"
    assert new_show["task"]["work_type"] == "validation"
    assert new_show["task"]["study_ref"] == "datasets/demo"
    links = {(row["from_task_id"], row["to_task_id"], row["link_type"]) for row in new_show["links"]}
    assert links == {
        (new, old, "supersedes"),
        (old, new, "superseded-by"),
    }
    assert manager.audit()["summary"]["clean"] is True
    # replan only from failed/quarantined and requires owner reason
    with pytest.raises(TransitionRejected):
        manager.replan(new, "AGENT", "tasks/third.md", "docs/owner.md", "AGENT")
    with pytest.raises(InputRejected):
        manager.replan(old, "AGENT", "tasks/fourth.md", "", "AGENT")
    with pytest.raises(InputRejected):
        manager.replan(old, "AGENT", "tasks/task_old.md", "docs/owner.md", "AGENT")
    closed = make_task("task_closed_replan")
    manager.close(
        closed, "AGENT", "docs/summary.md", "non_deliverable", "docs/reason.md"
    )
    with pytest.raises(TransitionRejected):
        manager.replan(closed, "AGENT", "tasks/after_closed.md", "docs/owner.md", "AGENT")


def test_record_required_ref_and_update_status_generic_path(manager, planned_task):
    ref_id = manager.record_required_ref(
        planned_task,
        "AGENT",
        "storage",
        "S:2",
        "docs/contract.md",
    )
    assert ref_id >= 1
    with pytest.raises(TransitionRejected):
        manager.record_required_ref(
            planned_task, "AGENT", "storage", "S:2", "docs/contract.md"
        )
    # generic update_status allows a non-operation-owned transition when the
    # transition table permits it and its invariant is satisfied
    manager.update_status(planned_task, "AGENT", "failed", "docs/reason.md")
    assert _status(manager, planned_task) == "failed"


def test_update_status_rejects_operation_owned_and_disallowed_edges(manager, drive_shipping_ready):
    context = drive_shipping_ready("task_update")
    task = context["task"]
    # even with inventory recorded, direct shipping_ready -> shipped is banned
    manager.record_inventory(
        task, "AGENT", ARTIFACT, context["target"], ARTIFACT, "csv",
        "tracked", "AGENT", sha256="c" * 64,
    )
    for target_status in ("shipped", "deliverable_ready", "closed"):
        with pytest.raises(TransitionRejected):
            manager.update_status(
                task, "AGENT", target_status, "docs/reason.md"
            )
    proposed = manager.create("tasks/direct.md", "contract:x", "AGENT")
    with pytest.raises(TransitionRejected):
        manager.update_status(proposed, "AGENT", "shipped", "docs/reason.md")
    with pytest.raises(TransitionRejected):
        manager.update_status(proposed, "AGENT", "in_progress", "docs/reason.md")
    with pytest.raises(InputRejected):
        manager.update_status(proposed, "AGENT", "in_progress", "")
