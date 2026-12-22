"""Claim lifecycle, expiry, ownership and concurrency tests."""

from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from task_management import TaskManager
from task_management.domain import claim_is_active
from task_management.errors import TransitionRejected
from task_management_fixtures import *  # noqa: F401,F403


def _status(manager, task):
    return manager.show(task)["task"]["current_status"]


def test_claim_requires_plan_and_open_task(manager, make_task):
    task = make_task("task_claim")
    with pytest.raises(TransitionRejected):
        manager.claim(task, "AGENT", 60)
    manager.plan(task, "AGENT", "docs/plan.md", [])
    with pytest.raises(Exception):
        manager.claim(task, "AGENT", 0)
    with pytest.raises(Exception):
        manager.claim(task, "AGENT", -5)
    with pytest.raises(Exception):
        manager.claim(task, "AGENT", True)
    claim_id = manager.claim(task, "AGENT", 60)
    assert claim_id == 1
    assert _status(manager, task) == "open"


def test_active_claim_blocks_second_claim_and_non_holder_start(manager, make_task):
    task = make_task("task_active")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    manager.claim(task, "AGENT", 60)
    with pytest.raises(TransitionRejected):
        manager.claim(task, "OTHER", 60)
    with pytest.raises(TransitionRejected):
        manager.start(task, "OTHER")
    manager.start(task, "AGENT")
    assert _status(manager, task) == "in_progress"
    # already in_progress cannot be claimed again
    with pytest.raises(TransitionRejected):
        manager.claim(task, "OTHER", 60)


def test_release_claim_by_holder_or_owner_keeps_status_and_allows_reclaim(manager, make_task):
    task = make_task("task_release")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    manager.claim(task, "AGENT", 60)
    with pytest.raises(TransitionRejected):
        manager.release_claim(task, "OTHER")
    manager.release_claim(task, "AGENT")
    assert _status(manager, task) == "open"
    with pytest.raises(TransitionRejected):
        manager.release_claim(task, "AGENT")
    manager.claim(task, "OTHER", 60)
    # owner actor can force-release within TTL
    manager.release_claim(task, "owner")
    assert _status(manager, task) == "open"


def test_start_requires_unexpired_active_claim_holder(manager, make_task, db_path):
    task = make_task("task_expired_start")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    claim_id = manager.claim(task, "AGENT", 60)
    connection = sqlite3.connect(db_path)
    connection.execute(
        "UPDATE agent_claims SET expires_at = '2000-01-01T00:00:00.000Z' WHERE claim_id = ?",
        (claim_id,),
    )
    connection.commit()
    connection.close()
    with pytest.raises(TransitionRejected, match="expired"):
        manager.start(task, "AGENT")
    # claim() auto-releases the expired claim and records an audit event
    new_claim = manager.claim(task, "AGENT", 60)
    assert new_claim != claim_id
    show = manager.show(task)
    assert any(event["event_type"] == "claim_released" for event in show["events"])
    old_claim = [c for c in show["claims"] if c["claim_id"] == claim_id][0]
    assert old_claim["released_at"] is not None
    manager.start(task, "AGENT")
    assert _status(manager, task) == "in_progress"


def test_expired_active_claim_is_warning_not_finding(manager, make_task, db_path):
    task = make_task("task_warning")
    manager.plan(task, "AGENT", "docs/plan.md", [])
    claim_id = manager.claim(task, "AGENT", 60)
    connection = sqlite3.connect(db_path)
    connection.execute(
        "UPDATE agent_claims SET expires_at = '2000-01-01T00:00:00.000Z' WHERE claim_id = ?",
        (claim_id,),
    )
    connection.commit()
    connection.close()
    # expire without attempting another claim, then run audit
    report = manager.audit()
    assert report["summary"]["clean"] is True
    assert [w["code"] for w in report["warnings"]] == ["expired_active_claim"]
    assert claim_is_active(manager.show(task)["claims"][0], "2026-01-01T00:00:00.000Z") is False


def test_concurrent_claims_only_one_wins(tmp_path):
    db = tmp_path / "concurrent.db"
    manager = TaskManager(db)
    task = manager.create("tasks/t_conc.md", "contract:x", "A")
    manager.plan(task, "A", "docs/plan.md", [])

    def attempt(agent: str):
        local = TaskManager(db)
        try:
            return (agent, local.claim(task, agent, 60), None)
        except TransitionRejected as error:
            return (agent, None, str(error))

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, ["A", "B"]))
    winners = [r for r in results if r[1] is not None]
    losers = [r for r in results if r[1] is None]
    assert len(winners) == 1, results
    assert len(losers) == 1, results
    claims = manager.show(task)["claims"]
    assert len([c for c in claims if c["released_at"] is None]) == 1


def test_release_claim_without_active_claim_rejected(manager, make_task):
    task = make_task("task_noclaim")
    with pytest.raises(TransitionRejected):
        manager.release_claim(task, "A")
