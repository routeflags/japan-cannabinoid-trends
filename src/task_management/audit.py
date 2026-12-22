"""Read-only audit of the local task-management SQLite index.

The queries follow the plan §8 audit list plus the plan §11-6 result/cache
consistency check.  Audit never mutates the database and never repairs a
suspicious index: findings are reported for owner judgement.  Expired,
unreleased claims are warnings (the design expects ``claim()`` to auto-release
them when the next claim arrives).

The report is scoped to the local task index only; it does not claim global
research, source-coverage or publication status.
"""

from __future__ import annotations

import sqlite3
from collections import Counter

AUDIT_VERSION = "1.0.0"

SCOPE_NOTE = (
    "Local task-index integrity audit only; not a global research, "
    "source-coverage, milestone or publication-status report."
)

_DELIVERABLE_CLOSED = (
    "(t.current_status = 'closed' AND EXISTS "
    "(SELECT 1 FROM task_deliverables d WHERE d.task_id = t.task_id))"
)


def _rows(connection: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    cursor = connection.execute(sql, params)
    columns = [description[0] for description in cursor.description or ()]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _finding(code: str, *, task_id: str | None = None, **detail) -> dict:
    entry = {"code": code, "severity": "error"}
    if task_id is not None:
        entry["task_id"] = task_id
    entry.update(detail)
    return entry


def _warning(code: str, *, task_id: str | None = None, **detail) -> dict:
    entry = {"code": code, "severity": "warning"}
    if task_id is not None:
        entry["task_id"] = task_id
    entry.update(detail)
    return entry


def _report(findings: list[dict], warnings: list[dict]) -> dict:
    findings = sorted(
        findings,
        key=lambda item: (
            item.get("code", ""),
            str(item.get("task_id", "")),
            str(item.get("field", "")),
            str(item.get("detail", "")),
        ),
    )
    warnings = sorted(
        warnings,
        key=lambda item: (
            item.get("code", ""),
            str(item.get("task_id", "")),
        ),
    )
    findings_by_code = Counter(item["code"] for item in findings)
    warnings_by_code = Counter(item["code"] for item in warnings)
    return {
        "audit_version": AUDIT_VERSION,
        "scope": "local_task_index",
        "scope_note": SCOPE_NOTE,
        "findings": findings,
        "warnings": warnings,
        "summary": {
            "finding_count": len(findings),
            "warning_count": len(warnings),
            "findings_by_code": dict(sorted(findings_by_code.items())),
            "warnings_by_code": dict(sorted(warnings_by_code.items())),
            "clean": not findings,
        },
    }


def run_audit(connection: sqlite3.Connection) -> dict:
    """Run every audit query and return the stable report dictionary."""

    findings: list[dict] = []
    warnings: list[dict] = []

    # 1. current_status vs last status_changed event.
    for row in _rows(
        connection,
        """
        SELECT t.task_id, t.current_status,
               COALESCE((
                 SELECT e.to_status FROM task_events e
                 WHERE e.task_id = t.task_id AND e.event_type = 'status_changed'
                 ORDER BY e.event_id DESC LIMIT 1
               ), 'open') AS last_event_status
        FROM tasks t
        WHERE COALESCE((
                 SELECT e.to_status FROM task_events e
                 WHERE e.task_id = t.task_id AND e.event_type = 'status_changed'
                 ORDER BY e.event_id DESC LIMIT 1
               ), 'open') <> t.current_status
        """,
    ):
        findings.append(
            _finding(
                "status_event_mismatch",
                task_id=row["task_id"],
                detail=(
                    f"current_status={row['current_status']} "
                    f"last_event={row['last_event_status']}"
                ),
            )
        )

    # 2. duplicate active claims.
    for row in _rows(
        connection,
        """
        SELECT task_id, COUNT(*) AS active_claims
        FROM agent_claims
        WHERE released_at IS NULL
        GROUP BY task_id
        HAVING COUNT(*) > 1
        """,
    ):
        findings.append(
            _finding(
                "duplicate_active_claims",
                task_id=row["task_id"],
                detail=f"active_claims={row['active_claims']}",
            )
        )

    # 3. accepted/shipping onward without any pass acceptance evaluation.
    for row in _rows(
        connection,
        f"""
        SELECT t.task_id, t.current_status
        FROM tasks t
        WHERE (
            t.current_status IN (
              'accepted', 'shipping_ready', 'shipped', 'inventoried',
              'validating', 'validated', 'deliverable_ready'
            )
            OR {_DELIVERABLE_CLOSED}
        )
        AND NOT EXISTS (
            SELECT 1 FROM task_evaluations e
            WHERE e.task_id = t.task_id AND e.result = 'pass'
        )
        AND NOT EXISTS (
            SELECT 1 FROM task_required_refs r
            WHERE r.task_id = t.task_id
              AND r.kind = 'acceptance'
              AND r.status = 'waived'
              AND r.waived_by IS NOT NULL AND r.waived_by <> ''
              AND r.waiver_reason_ref IS NOT NULL AND r.waiver_reason_ref <> ''
              AND r.waived_at IS NOT NULL AND r.waived_at <> ''
        )
        """,
    ):
        findings.append(
            _finding(
                "accepted_without_pass_evaluation",
                task_id=row["task_id"],
                detail=f"status={row['current_status']}",
            )
        )

    # 4. shipped onward with an unresolved storage target.
    for row in _rows(
        connection,
        f"""
        SELECT DISTINCT t.task_id, t.current_status
        FROM tasks t
        JOIN task_storage_targets st ON st.task_id = t.task_id
        WHERE (
            t.current_status IN (
              'shipping_ready', 'shipped', 'inventoried', 'validating',
              'validated', 'deliverable_ready'
            )
            OR {_DELIVERABLE_CLOSED}
        )
        AND st.resolved_result <> 'pass'
        """,
    ):
        findings.append(
            _finding(
                "shipping_target_not_resolved",
                task_id=row["task_id"],
                detail=f"status={row['current_status']}",
            )
        )

    # 5. validated/deliverable without an inventory record.
    for row in _rows(
        connection,
        f"""
        SELECT t.task_id, t.current_status
        FROM tasks t
        WHERE (
            t.current_status IN ('validated', 'deliverable_ready')
            OR {_DELIVERABLE_CLOSED}
        )
        AND NOT EXISTS (
            SELECT 1 FROM task_inventory_records i WHERE i.task_id = t.task_id
        )
        """,
    ):
        findings.append(
            _finding(
                "validated_without_inventory",
                task_id=row["task_id"],
                detail=f"status={row['current_status']}",
            )
        )

    # 6. deliverable linked to a non-pass validation result.
    for row in _rows(
        connection,
        """
        SELECT d.deliverable_id, d.task_id, v.result
        FROM task_deliverables d
        JOIN task_validations v ON v.validation_id = d.validation_id
        WHERE v.result <> 'pass'
        """,
    ):
        findings.append(
            _finding(
                "deliverable_without_pass_validation",
                task_id=row["task_id"],
                detail=f"deliverable={row['deliverable_id']} result={row['result']}",
            )
        )

    # 7. Required Condition Set gates: all refs pass/waived, never "one pass".
    def _unsatisfied_refs(kind: str, status_condition: str, code: str) -> None:
        for row in _rows(
            connection,
            f"""
            SELECT DISTINCT t.task_id, t.current_status
            FROM tasks t
            JOIN task_required_refs r ON r.task_id = t.task_id
            WHERE r.kind = '{kind}'
              AND ({status_condition})
              AND (
                t.current_status IN (
                  'accepted', 'shipping_ready', 'shipped', 'inventoried',
                  'validating', 'validated', 'deliverable_ready'
                )
                OR {_DELIVERABLE_CLOSED}
              )
              AND (
                r.status NOT IN ('pass', 'waived')
                OR (
                  r.status = 'waived' AND (
                    r.waived_by IS NULL OR r.waived_by = '' OR
                    r.waiver_reason_ref IS NULL OR r.waiver_reason_ref = '' OR
                    r.waived_at IS NULL OR r.waived_at = ''
                  )
                )
              )
            """,
        ):
            findings.append(
                _finding(
                    code,
                    task_id=row["task_id"],
                    detail=(
                        f"status={row['current_status']} kind={kind}"
                    ),
                )
            )

    _unsatisfied_refs("acceptance", "1=1", "acceptance_required_refs_unsatisfied")

    # validation gate applies from validated onward
    for row in _rows(
        connection,
        f"""
        SELECT DISTINCT t.task_id, t.current_status
        FROM tasks t
        JOIN task_required_refs r ON r.task_id = t.task_id
        WHERE r.kind = 'validation'
          AND (
            t.current_status IN ('validated', 'deliverable_ready')
            OR {_DELIVERABLE_CLOSED}
          )
          AND (
            r.status NOT IN ('pass', 'waived')
            OR (
              r.status = 'waived' AND (
                r.waived_by IS NULL OR r.waived_by = '' OR
                r.waiver_reason_ref IS NULL OR r.waiver_reason_ref = '' OR
                r.waived_at IS NULL OR r.waived_at = ''
              )
            )
          )
        """,
    ):
        findings.append(
            _finding(
                "validation_required_refs_unsatisfied",
                task_id=row["task_id"],
                detail=f"status={row['current_status']} kind=validation",
            )
        )

    for row in _rows(
        connection,
        f"""
        SELECT DISTINCT t.task_id, t.current_status
        FROM tasks t
        JOIN task_required_refs r ON r.task_id = t.task_id
        WHERE r.kind = 'storage'
          AND (
            t.current_status IN (
              'shipping_ready', 'shipped', 'inventoried', 'validating',
              'validated', 'deliverable_ready'
            )
            OR {_DELIVERABLE_CLOSED}
          )
          AND (
            r.status NOT IN ('pass', 'waived')
            OR (
              r.status = 'waived' AND (
                r.waived_by IS NULL OR r.waived_by = '' OR
                r.waiver_reason_ref IS NULL OR r.waiver_reason_ref = '' OR
                r.waived_at IS NULL OR r.waived_at = ''
              )
            )
          )
        """,
    ):
        findings.append(
            _finding(
                "storage_required_refs_unsatisfied",
                task_id=row["task_id"],
                detail=f"status={row['current_status']} kind=storage",
            )
        )

    # 8. Required kinds missing for the stage reached.
    _stage_kinds = (
        (
            "acceptance",
            f"t.current_status IN ('accepted','shipping_ready','shipped','inventoried','validating','validated','deliverable_ready') OR {_DELIVERABLE_CLOSED}",
        ),
        (
            "storage",
            f"t.current_status IN ('shipping_ready','shipped','inventoried','validating','validated','deliverable_ready') OR {_DELIVERABLE_CLOSED}",
        ),
        (
            "validation",
            f"t.current_status IN ('validated','deliverable_ready') OR {_DELIVERABLE_CLOSED}",
        ),
    )
    for kind, condition in _stage_kinds:
        for row in _rows(
            connection,
            f"""
            SELECT t.task_id, t.current_status
            FROM tasks t
            WHERE ({condition})
              AND NOT EXISTS (
                SELECT 1 FROM task_required_refs r
                WHERE r.task_id = t.task_id AND r.kind = '{kind}'
              )
            """,
        ):
            findings.append(
                _finding(
                    "required_refs_missing_for_stage",
                    task_id=row["task_id"],
                    detail=f"status={row['current_status']} missing_kind={kind}",
                )
            )

    # 9. Waiver completeness (owner + reason ref + time).
    for row in _rows(
        connection,
        """
        SELECT required_ref_id, task_id
        FROM task_required_refs
        WHERE status = 'waived'
          AND (
            waived_by IS NULL OR waived_by = '' OR
            waiver_reason_ref IS NULL OR waiver_reason_ref = '' OR
            waived_at IS NULL OR waived_at = ''
          )
        """,
    ):
        findings.append(
            _finding(
                "waiver_incomplete",
                task_id=row["task_id"],
                detail=f"required_ref_id={row['required_ref_id']}",
            )
        )

    # 10. Progress after quarantine.
    for row in _rows(
        connection,
        """
        WITH quarantine AS (
          SELECT task_id, MAX(occurred_at) AS quarantined_at
          FROM task_events
          WHERE event_type = 'status_changed' AND to_status = 'quarantined'
          GROUP BY task_id
        )
        SELECT t.task_id, t.current_status
        FROM tasks t
        JOIN quarantine q ON q.task_id = t.task_id
        WHERE t.current_status = 'quarantined'
          AND (
            EXISTS (
              SELECT 1 FROM task_events e
              WHERE e.task_id = t.task_id
                AND e.occurred_at > q.quarantined_at
                AND e.event_type IN (
                  'shipping_prepared', 'shipped', 'inventory_recorded',
                  'validation_recorded', 'deliverable_marked'
                )
            )
            OR EXISTS (
              SELECT 1 FROM task_deliverables d
              WHERE d.task_id = t.task_id
                AND d.marked_at > q.quarantined_at
            )
            OR EXISTS (
              SELECT 1 FROM task_validations v
              WHERE v.task_id = t.task_id
                AND v.validated_at > q.quarantined_at
            )
            OR EXISTS (
              SELECT 1 FROM task_inventory_records i
              WHERE i.task_id = t.task_id
                AND i.recorded_at > q.quarantined_at
            )
          )
        """,
    ):
        findings.append(
            _finding(
                "quarantined_progress_after_quarantine",
                task_id=row["task_id"],
                detail=f"status={row['current_status']}",
            )
        )

    # 11. Replan lineage: supersedes target must be failed/quarantined.
    for row in _rows(
        connection,
        """
        SELECT l.link_id, l.from_task_id, l.to_task_id, t.current_status
        FROM task_links l
        JOIN tasks t ON t.task_id = l.to_task_id
        WHERE l.link_type = 'supersedes'
          AND t.current_status NOT IN ('failed', 'quarantined')
        """,
    ):
        findings.append(
            _finding(
                "replan_target_not_failed_or_quarantined",
                task_id=row["to_task_id"],
                detail=(
                    f"link_id={row['link_id']} from={row['from_task_id']} "
                    f"old_status={row['current_status']}"
                ),
            )
        )

    # 12. Content storage flags (defensive double-check).
    for row in _rows(
        connection,
        "SELECT task_id, artifact_id FROM task_artifacts WHERE content_stored_in_db <> 0",
    ):
        findings.append(
            _finding(
                "content_flag_violation",
                task_id=row["task_id"],
                detail=f"artifact_id={row['artifact_id']}",
            )
        )
    for row in _rows(
        connection,
        "SELECT task_id, document_ref_id FROM task_document_refs WHERE content_stored_in_db <> 0",
    ):
        findings.append(
            _finding(
                "content_flag_violation",
                task_id=row["task_id"],
                detail=f"document_ref_id={row['document_ref_id']}",
            )
        )

    # 13. Absolute / multiline path refs across index tables.
    _path_columns = (
        ("tasks", "task_id", "task_doc_path"),
        ("task_document_refs", "task_id", "doc_path"),
        ("task_required_refs", "task_id", "ref"),
        ("task_required_refs", "task_id", "source_doc_path"),
        ("task_artifacts", "task_id", "artifact_ref"),
        ("task_evaluations", "task_id", "condition_ref"),
        ("task_evaluations", "task_id", "validation_item_ref"),
        ("task_evaluations", "task_id", "evidence_ref"),
        ("task_storage_targets", "task_id", "storage_condition_ref"),
        ("task_storage_targets", "task_id", "target_ref"),
        ("task_storage_targets", "task_id", "evidence_ref"),
        ("task_inventory_records", "task_id", "location_ref"),
        ("task_validations", "task_id", "validation_item_ref"),
        ("task_validations", "task_id", "storage_condition_ref"),
        ("task_validations", "task_id", "evidence_ref"),
        ("task_deliverables", "task_id", "version_ref"),
        ("task_deliverables", "task_id", "release_candidate_ref"),
        ("task_deliverables", "task_id", "release_ref"),
        ("task_links", "from_task_id", "reason_ref"),
    )
    for table, task_column, column in _path_columns:
        for row in _rows(
            connection,
            f"""
            SELECT {task_column} AS task_id, {column} AS value
            FROM {table}
            WHERE {column} IS NOT NULL
              AND (
                {column} LIKE '/%'
                OR instr({column}, char(10)) > 0
                OR instr({column}, char(13)) > 0
              )
            """,
        ):
            findings.append(
                _finding(
                    "absolute_or_multiline_path",
                    task_id=row["task_id"],
                    field=f"{table}.{column}",
                )
            )

    # 14. Suspiciously long refs (possible prose/body smuggled into a path).
    for table, task_column, column in _path_columns:
        for row in _rows(
            connection,
            f"""
            SELECT {task_column} AS task_id, length({column}) AS length
            FROM {table}
            WHERE {column} IS NOT NULL AND length({column}) > 512
            """,
        ):
            findings.append(
                _finding(
                    "suspicious_long_ref",
                    task_id=row["task_id"],
                    field=f"{table}.{column}",
                    length=row["length"],
                )
            )

    # 15. Required-ref cache vs result tables (plan §11-6).
    for row in _rows(
        connection,
        """
        SELECT r.task_id, r.required_ref_id, r.kind
        FROM task_required_refs r
        WHERE r.status = 'pass'
          AND (
            (r.kind = 'acceptance' AND NOT EXISTS (
              SELECT 1 FROM task_evaluations e
              WHERE e.task_id = r.task_id
                AND e.condition_ref = r.ref
                AND e.result = 'pass'
            ))
            OR (r.kind = 'validation' AND NOT EXISTS (
              SELECT 1 FROM task_validations v
              WHERE v.task_id = r.task_id
                AND v.validation_item_ref = r.ref
                AND v.result = 'pass'
            ))
            OR (r.kind = 'storage' AND NOT EXISTS (
              SELECT 1 FROM task_storage_targets st
              WHERE st.task_id = r.task_id
                AND st.storage_condition_ref = r.ref
                AND st.resolved_result = 'pass'
            ) AND NOT EXISTS (
              SELECT 1 FROM task_validations v
              WHERE v.task_id = r.task_id
                AND v.storage_condition_ref = r.ref
                AND v.result = 'pass'
            ))
          )
        """,
    ):
        findings.append(
            _finding(
                "required_ref_without_pass_result",
                task_id=row["task_id"],
                detail=(
                    f"required_ref_id={row['required_ref_id']} "
                    f"kind={row['kind']}"
                ),
            )
        )

    for row in _rows(
        connection,
        """
        SELECT DISTINCT r.task_id, r.required_ref_id, r.kind
        FROM task_required_refs r
        WHERE r.status NOT IN ('pass', 'waived')
          AND (
            (r.kind = 'acceptance' AND EXISTS (
              SELECT 1 FROM task_evaluations e
              WHERE e.task_id = r.task_id
                AND e.condition_ref = r.ref
                AND e.result = 'pass'
            ))
            OR (r.kind = 'validation' AND EXISTS (
              SELECT 1 FROM task_validations v
              WHERE v.task_id = r.task_id
                AND v.validation_item_ref = r.ref
                AND v.result = 'pass'
            ))
            OR (r.kind = 'storage' AND (
              EXISTS (
                SELECT 1 FROM task_storage_targets st
                WHERE st.task_id = r.task_id
                  AND st.storage_condition_ref = r.ref
                  AND st.resolved_result = 'pass'
              ) OR EXISTS (
                SELECT 1 FROM task_validations v
                WHERE v.task_id = r.task_id
                  AND v.storage_condition_ref = r.ref
                  AND v.result = 'pass'
              )
            ))
          )
        """,
    ):
        findings.append(
            _finding(
                "required_ref_cache_stale",
                task_id=row["task_id"],
                detail=(
                    f"required_ref_id={row['required_ref_id']} "
                    f"kind={row['kind']}"
                ),
            )
        )

    # Warnings: expired unreleased claims.
    for row in _rows(
        connection,
        """
        SELECT claim_id, task_id, agent_id, expires_at
        FROM agent_claims
        WHERE released_at IS NULL
          AND expires_at < strftime('%Y-%m-%dT%H:%M:%fZ','now')
        """,
    ):
        warnings.append(
            _warning(
                "expired_active_claim",
                task_id=row["task_id"],
                detail=(
                    f"claim_id={row['claim_id']} agent={row['agent_id']} "
                    f"expires_at={row['expires_at']}"
                ),
            )
        )

    return _report(findings, warnings)
