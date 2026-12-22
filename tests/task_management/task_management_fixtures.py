"""Shared fixtures for task-management tests (local tmp databases only)."""

from __future__ import annotations

import pytest

from task_management import TaskManager

__all__ = [
    "db_path",
    "manager",
    "make_task",
    "all_refs",
    "planned_task",
    "drive_accepted",
    "drive_shipping_ready",
    "drive_validated",
    "drive_deliverable_ready",
]


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "task-manager.db"


@pytest.fixture
def manager(db_path):
    return TaskManager(db_path)


@pytest.fixture
def make_task(manager):
    def _make(name: str = "task_001", **kwargs):
        task_doc = f".agents/task-manager/tasks/{name}.md"
        contract_ref = kwargs.pop("contract_ref", "contract-ledger:demo")
        created_by = kwargs.pop("created_by", "AGENT")
        work_type = kwargs.pop("work_type", "production")
        return manager.create(
            task_doc,
            contract_ref,
            created_by,
            work_type=work_type,
            **kwargs,
        )

    return _make


@pytest.fixture
def all_refs():
    return [
        ("acceptance", "C:1"),
        ("storage", "S:1"),
        ("validation", "V:1"),
    ]


@pytest.fixture
def planned_task(manager, make_task, all_refs):
    task = make_task("task_planned")
    manager.plan(task, "AGENT", "docs/plan.md", all_refs)
    return task


ARTIFACT_REF = "datasets/demo/data/processed/out.csv"


@pytest.fixture
def drive_accepted(manager, make_task, all_refs):
    def _drive(name: str = "task_accepted") -> dict:
        task = make_task(name)
        manager.plan(task, "AGENT", "docs/plan.md", all_refs)
        manager.claim(task, "AGENT", 60)
        manager.start(task, "AGENT")
        manager.record_artifact(
            task, "AGENT", ARTIFACT_REF, "artifact", "processed",
            "public_candidate",
        )
        manager.record_evaluation(
            task, "AGENT", ARTIFACT_REF, "C:1", "pass", "AGENT",
            "docs/evidence/e1.md",
        )
        return {"task": task, "artifact": ARTIFACT_REF}

    return _drive


@pytest.fixture
def drive_shipping_ready(manager, make_task, all_refs):
    def _drive(name: str = "task_shipping") -> dict:
        task = make_task(name)
        manager.plan(task, "AGENT", "docs/plan.md", all_refs)
        manager.claim(task, "AGENT", 60)
        manager.start(task, "AGENT")
        manager.record_artifact(
            task, "AGENT", ARTIFACT_REF, "artifact", "processed",
            "public_candidate",
        )
        manager.record_evaluation(
            task, "AGENT", ARTIFACT_REF, "C:1", "pass", "AGENT",
            "docs/evidence/e1.md",
        )
        target_id = manager.resolve_storage_target(
            task, "AGENT", "S:1", "repository", ARTIFACT_REF, "pass",
            "docs/evidence/s1.md",
        )
        manager.prepare_shipping(task, "AGENT", ARTIFACT_REF, target_id)
        return {"task": task, "artifact": ARTIFACT_REF, "target": target_id}

    return _drive


@pytest.fixture
def drive_validated(manager, make_task, all_refs):
    def _drive(name: str = "task_validated") -> dict:
        task = make_task(name)
        manager.plan(task, "AGENT", "docs/plan.md", all_refs)
        manager.claim(task, "AGENT", 60)
        manager.start(task, "AGENT")
        manager.record_artifact(
            task, "AGENT", ARTIFACT_REF, "artifact", "processed",
            "public_candidate",
        )
        manager.record_evaluation(
            task, "AGENT", ARTIFACT_REF, "C:1", "pass", "AGENT",
            "docs/evidence/e1.md",
        )
        target_id = manager.resolve_storage_target(
            task, "AGENT", "S:1", "repository", ARTIFACT_REF, "pass",
            "docs/evidence/s1.md",
        )
        manager.prepare_shipping(task, "AGENT", ARTIFACT_REF, target_id)
        inventory_id = manager.record_inventory(
            task, "AGENT", ARTIFACT_REF, target_id, ARTIFACT_REF, "csv",
            "tracked", "AGENT", sha256="a" * 64, size_bytes=12,
        )
        manager.mark_shipped(task, "AGENT", ARTIFACT_REF, target_id, inventory_id)
        validation_id = manager.record_validation(
            task, "AGENT", ARTIFACT_REF, inventory_id, "V:1", "pass",
            "automated", "AGENT", "docs/evidence/v1.md",
            storage_condition_ref="S:1",
        )
        return {
            "task": task,
            "artifact": ARTIFACT_REF,
            "target": target_id,
            "inventory": inventory_id,
            "validation": validation_id,
        }

    return _drive


@pytest.fixture
def drive_deliverable_ready(manager, drive_validated):
    def _drive(name: str = "task_deliverable") -> dict:
        context = drive_validated(name)
        context["deliverable"] = manager.mark_deliverable(
            context["task"], "AGENT", context["artifact"],
            context["validation"], "v0.1.0",
        )
        return context

    return _drive
