"""Required-ref gates, waivers, storage/inventory/validation/deliverable rules."""

from __future__ import annotations

import sqlite3

import pytest

from task_management.errors import InputRejected, TransitionRejected
from task_management import TaskManager
from task_management_fixtures import *  # noqa: F401,F403

ARTIFACT = "datasets/demo/data/processed/out.csv"


def _status(manager, task):
    return manager.show(task)["task"]["current_status"]


def _planned(manager, make_task, name, refs):
    task = make_task(name)
    manager.plan(task, "AGENT", "docs/plan.md", refs)
    manager.claim(task, "AGENT", 60)
    manager.start(task, "AGENT")
    manager.record_artifact(
        task, "AGENT", ARTIFACT, "artifact", "processed", "public_candidate"
    )
    return task


def test_one_pass_is_never_enough_for_acceptance_gate(manager, make_task):
    task = _planned(
        manager,
        make_task,
        "task_two_acceptance",
        [
            ("acceptance", "C:1"),
            ("acceptance", "C:2"),
            ("storage", "S:1"),
            ("validation", "V:1"),
        ],
    )
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", "pass", "AGENT", "docs/e1.md"
    )
    assert _status(manager, task) == "in_progress"
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:2", "unknown", "AGENT", "docs/e2.md"
    )
    assert _status(manager, task) == "in_progress"
    with pytest.raises(TransitionRejected):
        manager.update_status(task, "AGENT", "accepted", "docs/reason.md")
    assert manager.audit()["summary"]["clean"] is True


def test_all_acceptance_conditions_pass_move_to_accepted(manager, make_task):
    task = _planned(
        manager,
        make_task,
        "task_all_pass",
        [("acceptance", "C:1"), ("acceptance", "C:2"), ("storage", "S:1"), ("validation", "V:1")],
    )
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", "pass", "AGENT", "docs/e1.md"
    )
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:2", "pass", "AGENT", "docs/e2.md"
    )
    assert _status(manager, task) == "accepted"


@pytest.mark.parametrize(
    "result",
    ["fail", "unknown", "partial", "collection_failed", "observed_zero", "missing"],
)
def test_non_pass_results_never_satisfy_gate_and_remain_distinct(manager, make_task, result):
    task = _planned(
        manager,
        make_task,
        f"task_res_{result}",
        [("acceptance", "C:1"), ("storage", "S:1"), ("validation", "V:1")],
    )
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", result, "AGENT", "docs/e.md"
    )
    assert _status(manager, task) == "in_progress"
    evaluation = manager.show(task)["evaluations"][0]
    assert evaluation["result"] == result
    assert _status(manager, task) != "accepted"
    if result in ("collection_failed", "observed_zero"):
        assert evaluation["result"] in ("collection_failed", "observed_zero")


def test_waiver_requires_owner_reason_and_timestamp_and_passes_gate(manager, make_task):
    task = _planned(
        manager,
        make_task,
        "task_waiver",
        [("acceptance", "C:1"), ("storage", "S:1"), ("validation", "V:1")],
    )
    # evaluated result 'waived' alone is not a complete owner waiver
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", "waived", "AGENT", "docs/e.md"
    )
    assert _status(manager, task) == "in_progress"
    ref_id = manager.show(task)["required_refs"][0]["required_ref_id"]
    with pytest.raises(InputRejected):
        manager.record_waiver(task, "OWNER", ref_id, "", "docs/owner.md")
    with pytest.raises(InputRejected):
        manager.record_waiver(task, "OWNER", ref_id, "OWNER", "")
    with pytest.raises(InputRejected):
        manager.record_waiver(task, "OWNER", ref_id, "OWNER", "docs/owner.md", "")
    manager.record_waiver(task, "OWNER", ref_id, "OWNER", "docs/owner.md")
    show = manager.show(task)
    row = show["required_refs"][0]
    assert row["status"] == "waived"
    assert row["waived_by"] == "OWNER"
    assert row["waiver_reason_ref"] == "docs/owner.md"
    assert row["waived_at"]
    assert show["task"]["current_status"] == "accepted"
    assert manager.audit()["summary"]["clean"] is True


def test_complete_waiver_can_satisfy_storage_gate(manager, make_task):
    task = _planned(
        manager,
        make_task,
        "task_storage_waiver",
        [("acceptance", "C:1"), ("storage", "S:1"), ("storage", "S:2"), ("validation", "V:1")],
    )
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", "pass", "AGENT", "docs/e.md"
    )
    assert _status(manager, task) == "accepted"
    refs = {row["ref"]: row for row in manager.show(task)["required_refs"]}
    manager.record_waiver(
        task, "OWNER", refs["S:2"]["required_ref_id"], "OWNER", "docs/owner.md"
    )
    target = manager.resolve_storage_target(
        task, "AGENT", "S:1", "repository", ARTIFACT, "pass", "docs/s.md"
    )
    manager.prepare_shipping(task, "AGENT", ARTIFACT, target)
    assert _status(manager, task) == "shipping_ready"


def test_prepare_shipping_rejects_unmet_storage_gate_or_failed_target(manager, make_task):
    task = _planned(
        manager,
        make_task,
        "task_shipping_gate",
        [("acceptance", "C:1"), ("storage", "S:1"), ("storage", "S:2"), ("validation", "V:1")],
    )
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", "pass", "AGENT", "docs/e.md"
    )
    target = manager.resolve_storage_target(
        task, "AGENT", "S:1", "repository", ARTIFACT, "pass", "docs/s1.md"
    )
    with pytest.raises(TransitionRejected):
        manager.prepare_shipping(task, "AGENT", ARTIFACT, target)

    failing_task = _planned(
        manager,
        make_task,
        "task_failed_target",
        [("acceptance", "C:1"), ("storage", "S:1"), ("validation", "V:1")],
    )
    manager.record_evaluation(
        failing_task, "AGENT", ARTIFACT, "C:1", "pass", "AGENT", "docs/e.md"
    )
    failed_target = manager.resolve_storage_target(
        failing_task, "AGENT", "S:1", "repository", ARTIFACT, "fail", "docs/s1.md"
    )
    with pytest.raises(TransitionRejected):
        manager.prepare_shipping(failing_task, "AGENT", ARTIFACT, failed_target)


def test_prepare_shipping_requires_registered_storage_kind(manager, make_task):
    task = _planned(
        manager,
        make_task,
        "task_no_storage_ref",
        [("acceptance", "C:1"), ("validation", "V:1")],
    )
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", "pass", "AGENT", "docs/e.md"
    )
    target = manager.resolve_storage_target(
        task, "AGENT", "S:1", "local", ARTIFACT, "pass", "docs/s.md"
    )
    with pytest.raises(TransitionRejected):
        manager.prepare_shipping(task, "AGENT", ARTIFACT, target)


def test_mark_shipped_requires_inventory_location_and_sha(manager, drive_shipping_ready):
    context = drive_shipping_ready("task_no_sha")
    task = context["task"]
    no_sha = manager.record_inventory(
        task, "AGENT", ARTIFACT, context["target"], ARTIFACT, "csv",
        "tracked", "AGENT",
    )
    with pytest.raises(TransitionRejected):
        manager.mark_shipped(task, "AGENT", ARTIFACT, context["target"], no_sha)
    with_hash = manager.record_inventory(
        task, "AGENT", ARTIFACT, context["target"], "datasets/demo/copy.csv",
        "csv", "tracked", "AGENT", sha256="d" * 64,
    )
    manager.mark_shipped(task, "AGENT", ARTIFACT, context["target"], with_hash)
    assert _status(manager, task) == "inventoried"


def test_validation_requires_inventory_and_non_pass_stays_validating(manager, drive_shipping_ready):
    context = drive_shipping_ready("task_val_fail")
    task = context["task"]
    inventory = manager.record_inventory(
        task, "AGENT", ARTIFACT, context["target"], ARTIFACT, "csv",
        "tracked", "AGENT", sha256="e" * 64,
    )
    manager.mark_shipped(task, "AGENT", ARTIFACT, context["target"], inventory)
    with pytest.raises(TransitionRejected):
        manager.record_validation(
            task, "AGENT", ARTIFACT, "missing-inventory", "V:1", "pass",
            "automated", "AGENT", "docs/v.md",
        )
    manager.record_validation(
        task, "AGENT", ARTIFACT, inventory, "V:1", "fail", "automated",
        "AGENT", "docs/v.md", storage_condition_ref="S:1",
    )
    assert _status(manager, task) == "validating"
    with pytest.raises(TransitionRejected):
        manager.mark_deliverable(task, "AGENT", ARTIFACT, 1, "v0.1.0")
    # validation result fail is recorded and audit catches unmet gate only if
    # the task moved past validating; here it is still blocking correctly.
    assert manager.show(task)["validations"][0]["result"] == "fail"


def test_mark_deliverable_rejects_non_pass_validation(manager, drive_validated, db_path):
    context = drive_validated("task_deliv_fail")
    task = context["task"]
    connection = sqlite3.connect(db_path)
    connection.execute(
        "UPDATE task_validations SET result = 'fail' WHERE validation_id = ?",
        (context["validation"],),
    )
    connection.commit()
    connection.close()
    with pytest.raises(TransitionRejected):
        manager.mark_deliverable(
            task, "AGENT", ARTIFACT, context["validation"], "v0.1.0"
        )


def test_resolve_storage_target_remote_is_not_release(manager, make_task):
    task = _planned(
        manager,
        make_task,
        "task_remote",
        [("acceptance", "C:1"), ("storage", "S:1"), ("validation", "V:1")],
    )
    manager.record_evaluation(
        task, "AGENT", ARTIFACT, "C:1", "pass", "AGENT", "docs/e.md"
    )
    manager.resolve_storage_target(
        task, "AGENT", "S:1", "remote", "remote:doi-archive/demo", "pass",
        "docs/s.md",
    )
    row = manager.show(task)["storage_targets"][0]
    assert row["target_kind"] == "remote"
    assert _status(manager, task) == "accepted"
