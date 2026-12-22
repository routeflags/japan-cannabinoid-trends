"""Read-only status and task-detail reports over the local task index.

These reports deliberately describe only the local SQLite index.  They do not
compute or claim global research/source-matrix completeness; that requires
authoritative per-source records and registries outside this layer.
"""

from __future__ import annotations

import sqlite3
from collections import Counter

from task_management.errors import TaskNotFound

REPORT_VERSION = "1.0.0"

SCOPE_NOTE = (
    "Local task-index status only.  This worktree DB is not a global "
    "source/compound coverage matrix, publication approval or release state; "
    "read authoritative per-source records for global status."
)


def _rows(connection: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    cursor = connection.execute(sql, params)
    columns = [description[0] for description in cursor.description or ()]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _task_row(connection: sqlite3.Connection, task_id: str) -> dict:
    rows = _rows(
        connection,
        "SELECT * FROM tasks WHERE task_id = ?",
        (task_id,),
    )
    if not rows:
        raise TaskNotFound(f"task not found: {task_id}")
    return rows[0]


def _active_claim(connection: sqlite3.Connection, task_id: str) -> dict | None:
    rows = _rows(
        connection,
        """
        SELECT claim_id, agent_id, claimed_at, expires_at
        FROM agent_claims
        WHERE task_id = ? AND released_at IS NULL
        ORDER BY claim_id DESC LIMIT 1
        """,
        (task_id,),
    )
    return rows[0] if rows else None


def _required_ref_summary(connection: sqlite3.Connection, task_id: str) -> dict:
    summary: dict[str, dict[str, int]] = {}
    for row in _rows(
        connection,
        """
        SELECT kind, status, COUNT(*) AS count
        FROM task_required_refs
        WHERE task_id = ?
        GROUP BY kind, status
        """,
        (task_id,),
    ):
        summary.setdefault(row["kind"], {})[row["status"]] = row["count"]
    return summary


def build_status_report(
    connection: sqlite3.Connection, *, status_filter: str | None = None
) -> dict:
    """List local task index records with claim/required-ref summaries."""

    params: tuple = ()
    where = ""
    if status_filter:
        where = "WHERE current_status = ?"
        params = (status_filter,)
    task_rows = _rows(
        connection,
        f"SELECT * FROM tasks {where} ORDER BY created_at, task_id",
        params,
    )
    tasks = []
    for task in task_rows:
        task_id = task["task_id"]
        active = _active_claim(connection, task_id)
        tasks.append(
            {
                "task_id": task_id,
                "current_status": task["current_status"],
                "work_type": task["work_type"],
                "study_ref": task["study_ref"],
                "contract_ref": task["contract_ref"],
                "task_doc_path": task["task_doc_path"],
                "created_by": task["created_by"],
                "created_at": task["created_at"],
                "updated_at": task["updated_at"],
                "terminal_at": task["terminal_at"],
                "active_claim": active,
                "required_refs": _required_ref_summary(connection, task_id),
                "artifact_count": connection.execute(
                    "SELECT COUNT(*) FROM task_artifacts WHERE task_id = ?",
                    (task_id,),
                ).fetchone()[0],
                "event_count": connection.execute(
                    "SELECT COUNT(*) FROM task_events WHERE task_id = ?",
                    (task_id,),
                ).fetchone()[0],
            }
        )
    by_status = Counter(task["current_status"] for task in tasks)
    return {
        "report_version": REPORT_VERSION,
        "report_kind": "local_task_status",
        "scope": "local_task_index",
        "scope_note": SCOPE_NOTE,
        "filters": {"status": status_filter or "all"},
        "summary": {
            "task_count": len(tasks),
            "by_status": dict(sorted(by_status.items())),
        },
        "tasks": tasks,
    }


def build_task_report(connection: sqlite3.Connection, task_id: str) -> dict:
    """Full read-only view of one local task index record."""

    task = _task_row(connection, task_id)
    sections = {
        "document_refs": ("task_document_refs", "document_ref_id"),
        "required_refs": ("task_required_refs", "required_ref_id"),
        "links": ("task_links", "link_id"),
        "claims": ("agent_claims", "claim_id"),
        "artifacts": ("task_artifacts", "created_at, artifact_id"),
        "evaluations": ("task_evaluations", "evaluation_id"),
        "storage_targets": ("task_storage_targets", "target_id"),
        "inventory_records": ("task_inventory_records", "inventory_id"),
        "validations": ("task_validations", "validation_id"),
        "deliverables": ("task_deliverables", "deliverable_id"),
        "events": ("task_events", "event_id"),
    }
    detail = {
        "report_version": REPORT_VERSION,
        "report_kind": "local_task_detail",
        "scope": "local_task_index",
        "scope_note": SCOPE_NOTE,
        "task": task,
    }
    for section, (table, ordering) in sections.items():
        if section == "links":
            query = (
                "SELECT * FROM task_links WHERE from_task_id = ? OR to_task_id = ? "
                "ORDER BY link_id"
            )
            detail[section] = _rows(connection, query, (task_id, task_id))
        else:
            detail[section] = _rows(
                connection,
                f"SELECT * FROM {table} WHERE task_id = ? ORDER BY {ordering}",
                (task_id,),
            )
    return detail
