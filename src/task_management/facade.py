"""Python facade for the local SQLite task-management index.

This is the single Python entry point for status/index writes (plan §3.1–
§3.4).  Task and issue documents remain Markdown files; the database stores
only paths, refs, statuses, timestamps, hashes and short enums.

Layer separation
----------------
- ``task_management.records`` — Cerberus structural validation + safety guards
- ``task_management.domain`` — semantic gate / state-machine rules
- ``task_management.facade`` — transactions, allowed transitions, event log,
  required-ref cache synchronization and operation-owned guardrails
- ``task_management.audit`` — read-only integrity audit

No method edits Markdown task/issue docs, research data, publication files,
release metadata, milestones or remote services.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping

from validation.schemas.task_management import (
    REQUIRED_REF_KINDS,
    TASK_STATUSES,
)

from task_management.audit import run_audit
from task_management.domain import (
    GATE_KINDS,
    claim_is_active,
    evaluate_gate,
    is_terminal,
    transition_owned_by_operation,
)
from task_management.errors import (
    InputRejected,
    MigrationError,
    TaskNotFound,
    TransitionRejected,
)
from task_management.migrations import (
    apply_migrations,
    verify_schema_present,
)
from task_management.records import (
    derive_record_id,
    derive_task_id,
    ensure_record,
)
from task_management.reports import build_status_report, build_task_report

DEFAULT_DB_PATH = ".agents/task-manager/task-manager.db"
DEFAULT_WORK_TYPE = "production"
DEFAULT_OWNER_ACTORS = ("owner",)

_INT_TABLES = {
    "document_refs": ("task_document_refs", "document_ref_id"),
    "required_refs": ("task_required_refs", "required_ref_id"),
    "events": ("task_events", "event_id"),
    "links": ("task_links", "link_id"),
    "claims": ("agent_claims", "claim_id"),
    "evaluations": ("task_evaluations", "evaluation_id"),
    "validations": ("task_validations", "validation_id"),
}

_TABLE_COLUMNS = {
    "tasks": (
        "task_id", "task_doc_path", "task_doc_sha256", "work_type",
        "contract_ref", "study_ref", "current_status", "created_by",
        "created_at", "updated_at", "terminal_at",
    ),
    "task_document_refs": (
        "document_ref_id", "task_id", "doc_role", "doc_path",
        "doc_sha256", "content_stored_in_db", "recorded_at",
    ),
    "task_events": (
        "event_id", "task_id", "event_type", "from_status", "to_status",
        "actor", "reason_ref", "occurred_at",
    ),
    "task_required_refs": (
        "required_ref_id", "task_id", "kind", "ref", "source_doc_path",
        "source_doc_sha256", "status", "waived_by", "waiver_reason_ref",
        "waived_at", "resolved_at",
    ),
    "task_links": (
        "link_id", "from_task_id", "to_task_id", "link_type",
        "reason_ref", "created_by", "created_at",
    ),
    "agent_claims": (
        "claim_id", "task_id", "agent_id", "claimed_at", "expires_at",
        "released_at",
    ),
    "task_artifacts": (
        "artifact_id", "task_id", "artifact_role", "artifact_ref",
        "data_layer", "sensitivity", "content_stored_in_db", "created_at",
    ),
    "task_evaluations": (
        "evaluation_id", "task_id", "artifact_id", "condition_ref",
        "validation_item_ref", "result", "evaluator", "evidence_ref",
        "evaluated_at",
    ),
    "task_storage_targets": (
        "target_id", "task_id", "storage_condition_ref", "target_kind",
        "target_ref", "resolved_result", "evidence_ref",
    ),
    "task_inventory_records": (
        "inventory_id", "task_id", "artifact_id", "target_id",
        "location_ref", "sha256", "size_bytes", "format", "tracking_state",
        "recorded_by", "recorded_at",
    ),
    "task_validations": (
        "validation_id", "task_id", "artifact_id", "inventory_id",
        "validation_item_ref", "storage_condition_ref", "mode", "result",
        "evidence_ref", "validated_by", "validated_at",
    ),
    "task_deliverables": (
        "deliverable_id", "task_id", "artifact_id", "validation_id",
        "version_ref", "release_candidate_ref", "release_ref", "status",
        "marked_by", "marked_at",
    ),
}


def _iso_now_plus_minutes(now: str, minutes: float) -> str:
    parsed = datetime.fromisoformat(now.replace("Z", "+00:00"))
    target = parsed + timedelta(minutes=minutes)
    target = target.astimezone(timezone.utc)
    millis = target.microsecond // 1000
    return target.strftime("%Y-%m-%dT%H:%M:%S") + f".{millis:03d}Z"


class TaskManager:
    """Facade over one local SQLite task-index database."""

    def __init__(
        self,
        db_path: str | Path = DEFAULT_DB_PATH,
        *,
        repo_root: str | Path | None = None,
        auto_init: bool = True,
        owner_actors: Iterable[str] = DEFAULT_OWNER_ACTORS,
    ) -> None:
        if repo_root is not None and str(db_path) != ":memory:":
            candidate = Path(db_path)
            if not candidate.is_absolute():
                db_path = Path(repo_root) / candidate
        self.db_path: str | Path = (
            ":memory:" if str(db_path) == ":memory:" else Path(db_path)
        )
        self.repo_root = Path(repo_root) if repo_root is not None else Path.cwd()
        self.owner_actors = tuple(str(actor) for actor in owner_actors)
        self._memory_connection: sqlite3.Connection | None = None
        if auto_init:
            self.initialize()

    # ------------------------------------------------------------------
    # Connections and migrations
    # ------------------------------------------------------------------

    def _is_memory(self) -> bool:
        return self.db_path == ":memory:"

    def _open_file_connection(self, *, readonly: bool) -> sqlite3.Connection:
        connection = sqlite3.connect(
            str(self.db_path), timeout=5.0, isolation_level=None
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        if readonly:
            connection.execute("PRAGMA query_only = ON")
        else:
            connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _memory_connection_or_create(self) -> sqlite3.Connection:
        if self._memory_connection is None:
            connection = sqlite3.connect(":memory:", isolation_level=None)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("PRAGMA busy_timeout = 5000")
            self._memory_connection = connection
        return self._memory_connection

    def initialize(self) -> list[int]:
        """Create the parent directory and apply pending tracked migrations.

        Idempotent; verifies applied migration checksums and required schema
        objects.  It never repairs a corrupt database.
        """

        if self._is_memory():
            connection = self._memory_connection_or_create()
            connection.execute("PRAGMA foreign_keys = ON")
            applied = apply_migrations(connection)
            verify_schema_present(connection)
            return applied
        assert isinstance(self.db_path, Path)
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            connection = self._open_file_connection(readonly=False)
        except (OSError, sqlite3.Error) as error:
            raise MigrationError(f"cannot open task database: {error}") from None
        try:
            applied = apply_migrations(connection)
            verify_schema_present(connection)
            return applied
        except sqlite3.Error as error:
            raise MigrationError(f"task database initialization failed: {error}") from None
        finally:
            connection.close()

    #: Convenience aliases referenced by the plan/CLI.
    def init_db(self) -> list[int]:
        return self.initialize()

    def migrate(self) -> list[int]:
        return self.initialize()

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        if self._is_memory():
            connection = self._memory_connection_or_create()
            connection.execute("BEGIN IMMEDIATE")
            try:
                yield connection
            except BaseException:
                connection.execute("ROLLBACK")
                raise
            else:
                connection.execute("COMMIT")
        else:
            connection = self._open_file_connection(readonly=False)
            try:
                connection.execute("BEGIN IMMEDIATE")
                try:
                    yield connection
                except BaseException:
                    connection.execute("ROLLBACK")
                    raise
                else:
                    connection.execute("COMMIT")
            finally:
                connection.close()

    @contextmanager
    def _read_connection(self) -> Iterator[sqlite3.Connection]:
        if self._is_memory():
            connection = self._memory_connection_or_create()
            connection.execute("PRAGMA query_only = ON")
            try:
                yield connection
            finally:
                connection.execute("PRAGMA query_only = OFF")
        else:
            connection = self._open_file_connection(readonly=True)
            try:
                yield connection
            finally:
                connection.close()

    # ------------------------------------------------------------------
    # Low level helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _now(connection: sqlite3.Connection) -> str:
        return str(
            connection.execute(
                "SELECT strftime('%Y-%m-%dT%H:%M:%fZ','now')"
            ).fetchone()[0]
        )

    @staticmethod
    def _next_int_id(
        connection: sqlite3.Connection, key: str
    ) -> int:
        table, column = _INT_TABLES[key]
        return int(
            connection.execute(
                f"SELECT COALESCE(MAX({column}), 0) + 1 FROM {table}"
            ).fetchone()[0]
        )

    @staticmethod
    def _insert_row(
        connection: sqlite3.Connection, table: str, row: Mapping[str, Any]
    ) -> None:
        columns = _TABLE_COLUMNS[table]
        missing = set(columns) - set(row)
        extra = set(row) - set(columns)
        if missing or extra:
            raise RuntimeError(
                f"internal row/table mismatch for {table}: "
                f"missing={sorted(missing)} extra={sorted(extra)}"
            )
        placeholders = ", ".join("?" for _ in columns)
        connection.execute(
            f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
            tuple(row[column] for column in columns),
        )

    @staticmethod
    def _validate(row: dict, schema_id: str) -> None:
        ensure_record(row, schema_id)

    @staticmethod
    def _task(connection: sqlite3.Connection, task_id: str) -> dict:
        if not isinstance(task_id, str) or not task_id:
            raise InputRejected("task_id must be a non-empty string")
        row = connection.execute(
            "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if row is None:
            raise TaskNotFound(f"task not found: {task_id}")
        return dict(row)

    @staticmethod
    def _require_non_terminal(task: dict, operation: str) -> None:
        if is_terminal(task["current_status"]):
            raise TransitionRejected(
                f"{operation}: task is terminal ({task['current_status']})"
            )

    @staticmethod
    def _require_status(task: dict, expected: str | tuple[str, ...], operation: str) -> None:
        allowed = (expected,) if isinstance(expected, str) else expected
        if task["current_status"] not in allowed:
            raise TransitionRejected(
                f"{operation}: requires status in {allowed}, "
                f"found {task['current_status']}"
            )

    @staticmethod
    def _edge_allowed(
        connection: sqlite3.Connection, from_status: str, to_status: str
    ) -> bool:
        row = connection.execute(
            """
            SELECT 1 FROM allowed_status_transitions
            WHERE from_status = ? AND to_status = ?
            """,
            (from_status, to_status),
        ).fetchone()
        return row is not None

    def _append_event(
        self,
        connection: sqlite3.Connection,
        task_id: str,
        event_type: str,
        actor: str,
        *,
        from_status: str | None = None,
        to_status: str | None = None,
        reason_ref: str | None = None,
    ) -> int:
        event_id = self._next_int_id(connection, "events")
        row = {
            "event_id": event_id,
            "task_id": task_id,
            "event_type": event_type,
            "from_status": from_status,
            "to_status": to_status,
            "actor": actor,
            "reason_ref": reason_ref,
            "occurred_at": self._now(connection),
        }
        if event_type == "status_changed":
            if from_status is None or to_status is None:
                raise TransitionRejected(
                    "status_changed requires from_status and to_status"
                )
        elif to_status is not None:
            raise TransitionRejected("annotation events must not carry to_status")
        self._validate(row, "task-event-v1")
        self._insert_row(connection, "task_events", row)
        return event_id

    def _transition(
        self,
        connection: sqlite3.Connection,
        task_id: str,
        actor: str,
        to_status: str,
        reason_ref: str | None,
    ) -> None:
        task = self._task(connection, task_id)
        from_status = task["current_status"]
        if not self._edge_allowed(connection, from_status, to_status):
            raise TransitionRejected(
                f"transition {from_status} -> {to_status} is not allowed"
            )
        self._append_event(
            connection,
            task_id,
            "status_changed",
            actor,
            from_status=from_status,
            to_status=to_status,
            reason_ref=reason_ref,
        )

    @staticmethod
    def _rows(connection: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
        cursor = connection.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]

    def _required_refs(self, connection: sqlite3.Connection, task_id: str) -> list[dict]:
        return self._rows(
            connection,
            "SELECT * FROM task_required_refs WHERE task_id = ? ORDER BY required_ref_id",
            (task_id,),
        )

    def _require_gate(
        self,
        connection: sqlite3.Connection,
        task_id: str,
        gate: str,
        operation: str,
    ) -> None:
        kinds = GATE_KINDS[gate]
        result = evaluate_gate(self._required_refs(connection, task_id), kinds)
        if not result.satisfied:
            raise TransitionRejected(
                f"{operation}: required condition gate '{gate}' not satisfied "
                f"({result.safe_summary()})"
            )

    def _sync_required_ref(
        self,
        connection: sqlite3.Connection,
        task_id: str,
        kind: str,
        ref: str,
        status: str,
        now: str,
    ) -> None:
        row = connection.execute(
            """
            SELECT * FROM task_required_refs
            WHERE task_id = ? AND kind = ? AND ref = ?
            """,
            (task_id, kind, ref),
        ).fetchone()
        if row is None:
            return
        current = dict(row)
        if current["status"] == "waived":
            return
        if status == "waived":
            return
        current["status"] = status
        current["resolved_at"] = now
        self._validate(current, "task-required-ref-v1")
        connection.execute(
            """
            UPDATE task_required_refs
            SET status = ?, resolved_at = ?
            WHERE required_ref_id = ?
            """,
            (status, now, current["required_ref_id"]),
        )

    def _record_document_ref(
        self,
        connection: sqlite3.Connection,
        task_id: str,
        doc_role: str,
        doc_path: str,
        doc_sha256: str | None = None,
    ) -> int:
        if not isinstance(doc_path, str):
            raise InputRejected("document path must be a string")
        existing = connection.execute(
            """
            SELECT document_ref_id, doc_sha256 FROM task_document_refs
            WHERE task_id = ? AND doc_role = ? AND doc_path = ?
            """,
            (task_id, doc_role, doc_path),
        ).fetchone()
        if existing is not None:
            existing_row = dict(existing)
            if doc_sha256 is not None and existing_row["doc_sha256"] not in (
                None,
                doc_sha256,
            ):
                raise TransitionRejected(
                    "document reference already recorded with a different sha256"
                )
            return int(existing_row["document_ref_id"])
        row = {
            "document_ref_id": self._next_int_id(connection, "document_refs"),
            "task_id": task_id,
            "doc_role": doc_role,
            "doc_path": doc_path,
            "doc_sha256": doc_sha256,
            "content_stored_in_db": 0,
            "recorded_at": self._now(connection),
        }
        self._validate(row, "task-document-ref-v1")
        self._insert_row(connection, "task_document_refs", row)
        return int(row["document_ref_id"])

    def _artifact(self, connection: sqlite3.Connection, task_id: str, artifact_ref: str) -> dict:
        if not isinstance(artifact_ref, str):
            raise InputRejected("artifact reference must be a string")
        row = connection.execute(
            """
            SELECT * FROM task_artifacts
            WHERE task_id = ? AND (artifact_ref = ? OR artifact_id = ?)
            """,
            (task_id, artifact_ref, artifact_ref),
        ).fetchone()
        if row is None:
            raise TransitionRejected(f"unknown artifact reference: {artifact_ref}")
        return dict(row)

    def _resolve_storage_target(
        self, connection: sqlite3.Connection, task_id: str, reference: str
    ) -> dict:
        if not isinstance(reference, str) or not reference:
            raise InputRejected("storage target reference must be a non-empty string")
        rows = self._rows(
            connection,
            "SELECT * FROM task_storage_targets WHERE task_id = ?",
            (task_id,),
        )
        exact_id = [row for row in rows if row["target_id"] == reference]
        if len(exact_id) == 1:
            return exact_id[0]
        exact_ref = [row for row in rows if row["target_ref"] == reference]
        if len(exact_ref) == 1:
            return exact_ref[0]
        composite = [
            row
            for row in rows
            if f"{row['target_kind']}:{row['target_ref']}" == reference
        ]
        if len(composite) == 1:
            return composite[0]
        by_condition = [
            row for row in rows if row["storage_condition_ref"] == reference
        ]
        if len(by_condition) == 1:
            return by_condition[0]
        if len(exact_ref) > 1 or len(composite) > 1 or len(by_condition) > 1:
            raise TransitionRejected("storage target reference is ambiguous")
        raise TransitionRejected(f"unknown storage target: {reference}")

    def _inventory(
        self,
        connection: sqlite3.Connection,
        task_id: str,
        artifact_id: str,
        target_id: str | None,
        reference: str,
    ) -> dict:
        if not isinstance(reference, str):
            raise InputRejected("inventory reference must be a string")
        rows = self._rows(
            connection,
            """
            SELECT * FROM task_inventory_records
            WHERE task_id = ? AND artifact_id = ?
            """,
            (task_id, artifact_id),
        )
        if target_id is not None:
            rows = [row for row in rows if row["target_id"] == target_id]
        exact_id = [row for row in rows if row["inventory_id"] == reference]
        if len(exact_id) == 1:
            return exact_id[0]
        exact_location = [row for row in rows if row["location_ref"] == reference]
        if len(exact_location) == 1:
            return exact_location[0]
        if len(exact_location) > 1:
            raise TransitionRejected("inventory reference is ambiguous")
        raise TransitionRejected(f"unknown inventory reference: {reference}")

    # ------------------------------------------------------------------
    # Task lifecycle operations (plan §3.2)
    # ------------------------------------------------------------------

    def create(
        self,
        task_doc_path: str,
        contract_ref: str,
        created_by: str,
        study_ref: str | None = None,
        work_type: str = DEFAULT_WORK_TYPE,
        task_doc_sha256: str | None = None,
    ) -> str:
        task_id = derive_task_id(task_doc_path)
        with self._transaction() as connection:
            if connection.execute(
                "SELECT 1 FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone():
                raise TransitionRejected(f"task already exists: {task_id}")
            now = self._now(connection)
            row = {
                "task_id": task_id,
                "task_doc_path": task_doc_path,
                "task_doc_sha256": task_doc_sha256,
                "work_type": work_type,
                "contract_ref": contract_ref,
                "study_ref": study_ref,
                "current_status": "open",
                "created_by": created_by,
                "created_at": now,
                "updated_at": now,
                "terminal_at": None,
            }
            self._validate(row, "task-record-v1")
            self._insert_row(connection, "tasks", row)
            self._append_event(connection, task_id, "created", created_by)
            return task_id

    @staticmethod
    def _normalize_required_refs(
        plan_ref: str, required_refs: Iterable[Any] | Mapping[str, Any] | None
    ) -> list[dict]:
        if required_refs is None:
            return []
        if isinstance(required_refs, Mapping):
            items: list[Any] = [required_refs]
        elif isinstance(required_refs, (str, bytes)):
            items = [required_refs]
        else:
            items = list(required_refs)
        normalized = []
        for item in items:
            if isinstance(item, Mapping):
                kind = item.get("kind")
                ref = item.get("ref")
                source = item.get("source_doc_path", plan_ref)
                sha = item.get("source_doc_sha256")
            elif isinstance(item, (tuple, list)):
                if not 2 <= len(item) <= 4:
                    raise InputRejected("required ref tuple must have 2-4 items")
                kind = item[0]
                ref = item[1]
                source = item[2] if len(item) >= 3 and item[2] else plan_ref
                sha = item[3] if len(item) == 4 else None
            elif isinstance(item, str):
                if ":" not in item:
                    raise InputRejected("required ref string must be KIND:REF")
                kind, ref = item.split(":", 1)
                source = plan_ref
                sha = None
            else:
                raise InputRejected("unsupported required ref definition")
            if not isinstance(kind, str) or not isinstance(ref, str):
                raise InputRejected("required ref kind/ref must be strings")
            if not isinstance(source, str):
                raise InputRejected("required ref source_doc_path must be a string")
            if sha is not None and not isinstance(sha, str):
                raise InputRejected("required ref source_doc_sha256 must be a string")
            normalized.append(
                {
                    "kind": kind,
                    "ref": ref,
                    "source_doc_path": source,
                    "source_doc_sha256": sha,
                }
            )
        return normalized

    def _required_ref_row(
        self,
        connection: sqlite3.Connection,
        task_id: str,
        *,
        kind: str,
        ref: str,
        source_doc_path: str,
        source_doc_sha256: str | None,
        status: str = "pending",
    ) -> dict:
        return {
            "required_ref_id": self._next_int_id(connection, "required_refs"),
            "task_id": task_id,
            "kind": kind,
            "ref": ref,
            "source_doc_path": source_doc_path,
            "source_doc_sha256": source_doc_sha256,
            "status": status,
            "waived_by": None,
            "waiver_reason_ref": None,
            "waived_at": None,
            "resolved_at": None,
        }

    def plan(
        self,
        task_id: str,
        actor: str,
        plan_ref: str,
        required_refs: Iterable[Any] | Mapping[str, Any] | None,
    ) -> None:
        specs = self._normalize_required_refs(plan_ref, required_refs)
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "plan")
            self._require_status(task, "open", "plan")
            if connection.execute(
                "SELECT 1 FROM task_document_refs "
                "WHERE task_id = ? AND doc_role = 'plan' LIMIT 1",
                (task_id,),
            ).fetchone():
                raise TransitionRejected("plan is already recorded for task")
            self._record_document_ref(connection, task_id, "plan", plan_ref, None)
            seen: set[tuple[str, str]] = set()
            for spec in specs:
                kind = spec["kind"]
                ref = spec["ref"]
                if kind not in REQUIRED_REF_KINDS:
                    raise InputRejected(f"unknown required ref kind: {kind}")
                key = (kind, ref)
                if key in seen:
                    raise TransitionRejected("duplicate required ref in plan request")
                seen.add(key)
                if connection.execute(
                    """
                    SELECT 1 FROM task_required_refs
                    WHERE task_id = ? AND kind = ? AND ref = ?
                    """,
                    (task_id, kind, ref),
                ).fetchone():
                    raise TransitionRejected("required ref already registered for task")
                row = self._required_ref_row(
                    connection,
                    task_id,
                    kind=kind,
                    ref=ref,
                    source_doc_path=spec["source_doc_path"],
                    source_doc_sha256=spec["source_doc_sha256"],
                )
                self._validate(row, "task-required-ref-v1")
                self._insert_row(connection, "task_required_refs", row)
                self._append_event(
                    connection,
                    task_id,
                    "required_ref_recorded",
                    actor,
                    reason_ref=spec["source_doc_path"],
                )

    def record_required_ref(
        self,
        task_id: str,
        actor: str,
        kind: str,
        ref: str,
        source_doc_path: str,
        source_doc_sha256: str | None = None,
    ) -> int:
        for field_name, value in (
            ("kind", kind),
            ("ref", ref),
            ("source_doc_path", source_doc_path),
        ):
            if not isinstance(value, str):
                raise InputRejected(f"{field_name} must be a string")
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "record_required_ref")
            if kind not in REQUIRED_REF_KINDS:
                raise InputRejected(f"unknown required ref kind: {kind}")
            if connection.execute(
                """
                SELECT 1 FROM task_required_refs
                WHERE task_id = ? AND kind = ? AND ref = ?
                """,
                (task_id, kind, ref),
            ).fetchone():
                raise TransitionRejected("required ref already registered for task")
            row = self._required_ref_row(
                connection,
                task_id,
                kind=kind,
                ref=ref,
                source_doc_path=source_doc_path,
                source_doc_sha256=source_doc_sha256,
            )
            self._validate(row, "task-required-ref-v1")
            self._insert_row(connection, "task_required_refs", row)
            self._append_event(
                connection,
                task_id,
                "required_ref_recorded",
                actor,
                reason_ref=source_doc_path,
            )
            return int(row["required_ref_id"])

    def record_waiver(
        self,
        task_id: str,
        actor: str,
        required_ref_id: int,
        owner: str,
        reason_ref: str,
        waived_at: str | None = None,
    ) -> None:
        if isinstance(required_ref_id, bool) or not isinstance(required_ref_id, int):
            raise InputRejected("required_ref_id must be an integer")
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "record_waiver")
            row = connection.execute(
                """
                SELECT * FROM task_required_refs
                WHERE required_ref_id = ? AND task_id = ?
                """,
                (required_ref_id, task_id),
            ).fetchone()
            if row is None:
                raise TaskNotFound(f"required ref not found: {required_ref_id}")
            current = dict(row)
            now = self._now(connection)
            if owner is None or not str(owner).strip():
                raise InputRejected("waiver owner is required")
            if reason_ref is None or not str(reason_ref).strip():
                raise InputRejected("waiver reason_ref is required")
            if waived_at is None:
                waived_at = now
            elif not str(waived_at).strip():
                raise InputRejected("waiver waived_at must not be empty")
            current["status"] = "waived"
            current["waived_by"] = owner
            current["waiver_reason_ref"] = reason_ref
            current["waived_at"] = waived_at
            current["resolved_at"] = now
            self._validate(current, "task-required-ref-v1")
            connection.execute(
                """
                UPDATE task_required_refs
                SET status = 'waived', waived_by = ?, waiver_reason_ref = ?,
                    waived_at = ?, resolved_at = ?
                WHERE required_ref_id = ?
                """,
                (owner, reason_ref, waived_at, now, required_ref_id),
            )
            self._append_event(
                connection,
                task_id,
                "waiver_recorded",
                actor,
                reason_ref=reason_ref,
            )
            if task["current_status"] == "in_progress":
                gate = evaluate_gate(
                    self._required_refs(connection, task_id),
                    GATE_KINDS["accepted"],
                )
                if gate.satisfied:
                    self._transition(
                        connection, task_id, actor, "accepted", reason_ref
                    )

    def claim(self, task_id: str, agent_id: str, ttl_minutes: int | float) -> int:
        if isinstance(ttl_minutes, bool) or not isinstance(ttl_minutes, (int, float)):
            raise InputRejected("ttl_minutes must be a positive number")
        if ttl_minutes <= 0:
            raise InputRejected("ttl_minutes must be positive")
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "claim")
            self._require_status(task, "open", "claim")
            if not connection.execute(
                "SELECT 1 FROM task_document_refs "
                "WHERE task_id = ? AND doc_role = 'plan' LIMIT 1",
                (task_id,),
            ).fetchone():
                raise TransitionRejected("claim requires a recorded plan reference")
            now = self._now(connection)
            active = connection.execute(
                """
                SELECT * FROM agent_claims
                WHERE task_id = ? AND released_at IS NULL
                ORDER BY claim_id DESC
                """,
                (task_id,),
            ).fetchone()
            if active is not None:
                active_row = dict(active)
                if active_row["expires_at"] > now:
                    raise TransitionRejected(
                        f"active claim held by {active_row['agent_id']} "
                        f"until {active_row['expires_at']}"
                    )
                updated = dict(active_row)
                updated["released_at"] = now
                self._validate(updated, "task-claim-v1")
                connection.execute(
                    "UPDATE agent_claims SET released_at = ? WHERE claim_id = ?",
                    (now, active_row["claim_id"]),
                )
                self._append_event(
                    connection,
                    task_id,
                    "claim_released",
                    agent_id,
                    reason_ref=f"claim_expired:{active_row['claim_id']}",
                )
            claim_id = self._next_int_id(connection, "claims")
            row = {
                "claim_id": claim_id,
                "task_id": task_id,
                "agent_id": agent_id,
                "claimed_at": now,
                "expires_at": _iso_now_plus_minutes(now, float(ttl_minutes)),
                "released_at": None,
            }
            self._validate(row, "task-claim-v1")
            self._insert_row(connection, "agent_claims", row)
            self._append_event(
                connection,
                task_id,
                "claimed",
                agent_id,
                reason_ref=f"claim:{claim_id}",
            )
            return claim_id

    def _is_owner_actor(self, agent_id: str) -> bool:
        folded = str(agent_id).casefold()
        return any(
            folded == actor.casefold() for actor in self.owner_actors
        )

    def release_claim(self, task_id: str, agent_id: str) -> None:
        with self._transaction() as connection:
            self._task(connection, task_id)
            active = connection.execute(
                """
                SELECT * FROM agent_claims
                WHERE task_id = ? AND released_at IS NULL
                ORDER BY claim_id DESC LIMIT 1
                """,
                (task_id,),
            ).fetchone()
            if active is None:
                raise TransitionRejected("no active claim to release")
            active_row = dict(active)
            if agent_id != active_row["agent_id"] and not self._is_owner_actor(agent_id):
                raise TransitionRejected(
                    "only the claim holder or owner can release a claim"
                )
            now = self._now(connection)
            updated = dict(active_row)
            updated["released_at"] = now
            self._validate(updated, "task-claim-v1")
            connection.execute(
                "UPDATE agent_claims SET released_at = ? WHERE claim_id = ?",
                (now, active_row["claim_id"]),
            )
            self._append_event(
                connection,
                task_id,
                "claim_released",
                agent_id,
                reason_ref=f"claim:{active_row['claim_id']}",
            )

    def start(self, task_id: str, agent_id: str) -> None:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "start")
            self._require_status(task, "open", "start")
            now = self._now(connection)
            active = connection.execute(
                """
                SELECT * FROM agent_claims
                WHERE task_id = ? AND released_at IS NULL
                ORDER BY claim_id DESC LIMIT 1
                """,
                (task_id,),
            ).fetchone()
            if active is None:
                raise TransitionRejected("start requires an active claim")
            claim_row = dict(active)
            if not claim_is_active(claim_row, now):
                raise TransitionRejected("claim has expired; claim again first")
            if claim_row["agent_id"] != agent_id:
                raise TransitionRejected("only the active claim holder can start")
            self._transition(
                connection,
                task_id,
                agent_id,
                "in_progress",
                f"claim:{claim_row['claim_id']}",
            )

    def record_artifact(
        self,
        task_id: str,
        actor: str,
        artifact_ref: str,
        artifact_role: str,
        data_layer: str,
        sensitivity: str,
    ) -> str:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "record_artifact")
            self._require_status(task, "in_progress", "record_artifact")
            artifact_id = derive_record_id("artifact", task_id, artifact_ref)
            if connection.execute(
                "SELECT 1 FROM task_artifacts WHERE task_id = ? AND artifact_ref = ?",
                (task_id, artifact_ref),
            ).fetchone():
                raise TransitionRejected("artifact reference already recorded for task")
            row = {
                "artifact_id": artifact_id,
                "task_id": task_id,
                "artifact_role": artifact_role,
                "artifact_ref": artifact_ref,
                "data_layer": data_layer,
                "sensitivity": sensitivity,
                "content_stored_in_db": 0,
                "created_at": self._now(connection),
            }
            self._validate(row, "task-artifact-v1")
            self._insert_row(connection, "task_artifacts", row)
            self._append_event(
                connection,
                task_id,
                "artifact_recorded",
                actor,
                reason_ref=artifact_ref,
            )
            return artifact_id

    def record_evaluation(
        self,
        task_id: str,
        actor: str,
        artifact_ref: str,
        condition_ref: str,
        result: str,
        evaluator: str,
        evidence_ref: str,
        validation_item_ref: str | None = None,
    ) -> int:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "record_evaluation")
            self._require_status(task, "in_progress", "record_evaluation")
            artifact = self._artifact(connection, task_id, artifact_ref)
            now = self._now(connection)
            if connection.execute(
                """
                SELECT 1 FROM task_evaluations
                WHERE task_id = ? AND artifact_id = ?
                  AND condition_ref = ? AND COALESCE(validation_item_ref, '') = ?
                """,
                (
                    task_id,
                    artifact["artifact_id"],
                    condition_ref,
                    validation_item_ref or "",
                ),
            ).fetchone():
                raise TransitionRejected("evaluation already recorded for this item")
            row = {
                "evaluation_id": self._next_int_id(connection, "evaluations"),
                "task_id": task_id,
                "artifact_id": artifact["artifact_id"],
                "condition_ref": condition_ref,
                "validation_item_ref": validation_item_ref,
                "result": result,
                "evaluator": evaluator,
                "evidence_ref": evidence_ref,
                "evaluated_at": now,
            }
            self._validate(row, "task-evaluation-v1")
            self._insert_row(connection, "task_evaluations", row)
            self._append_event(
                connection,
                task_id,
                "evaluation_recorded",
                actor,
                reason_ref=evidence_ref,
            )
            self._sync_required_ref(
                connection, task_id, "acceptance", condition_ref, result, now
            )
            gate = evaluate_gate(
                self._required_refs(connection, task_id),
                GATE_KINDS["accepted"],
            )
            if gate.satisfied:
                self._transition(
                    connection, task_id, actor, "accepted", evidence_ref
                )
            return int(row["evaluation_id"])

    def resolve_storage_target(
        self,
        task_id: str,
        actor: str,
        storage_condition_ref: str,
        target_kind: str,
        target_ref: str,
        resolved_result: str,
        evidence_ref: str,
    ) -> str:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "resolve_storage_target")
            self._require_status(
                task, ("accepted", "shipping_ready"), "resolve_storage_target"
            )
            if connection.execute(
                """
                SELECT 1 FROM task_storage_targets
                WHERE task_id = ? AND storage_condition_ref = ? AND target_ref = ?
                """,
                (task_id, storage_condition_ref, target_ref),
            ).fetchone():
                raise TransitionRejected("storage target already recorded for condition")
            target_id = derive_record_id(
                "target", task_id, storage_condition_ref, target_ref
            )
            row = {
                "target_id": target_id,
                "task_id": task_id,
                "storage_condition_ref": storage_condition_ref,
                "target_kind": target_kind,
                "target_ref": target_ref,
                "resolved_result": resolved_result,
                "evidence_ref": evidence_ref,
            }
            self._validate(row, "task-storage-target-v1")
            self._insert_row(connection, "task_storage_targets", row)
            self._sync_required_ref(
                connection,
                task_id,
                "storage",
                storage_condition_ref,
                resolved_result,
                self._now(connection),
            )
            return target_id

    def prepare_shipping(
        self,
        task_id: str,
        actor: str,
        artifact_ref: str,
        storage_target_ref: str,
    ) -> None:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "prepare_shipping")
            self._require_status(task, "accepted", "prepare_shipping")
            self._artifact(connection, task_id, artifact_ref)
            target = self._resolve_storage_target(
                connection, task_id, storage_target_ref
            )
            if target["resolved_result"] != "pass":
                raise TransitionRejected(
                    "prepare_shipping requires a pass storage target"
                )
            self._require_gate(connection, task_id, "shipping", "prepare_shipping")
            self._transition(
                connection, task_id, actor, "shipping_ready", target["target_ref"]
            )
            self._append_event(
                connection,
                task_id,
                "shipping_prepared",
                actor,
                reason_ref=target["target_ref"],
            )

    def record_inventory(
        self,
        task_id: str,
        actor: str,
        artifact_ref: str,
        target_id: str,
        location_ref: str,
        format: str,
        tracking_state: str,
        recorded_by: str,
        sha256: str | None = None,
        size_bytes: int | None = None,
    ) -> str:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "record_inventory")
            self._require_status(
                task,
                ("shipping_ready", "shipped", "inventoried"),
                "record_inventory",
            )
            artifact = self._artifact(connection, task_id, artifact_ref)
            target = self._resolve_storage_target(connection, task_id, target_id)
            inventory_id = derive_record_id(
                "inventory",
                artifact["artifact_id"],
                target["target_id"],
                location_ref,
            )
            if connection.execute(
                """
                SELECT 1 FROM task_inventory_records
                WHERE artifact_id = ? AND target_id = ? AND location_ref = ?
                """,
                (artifact["artifact_id"], target["target_id"], location_ref),
            ).fetchone():
                raise TransitionRejected("inventory record already exists")
            row = {
                "inventory_id": inventory_id,
                "task_id": task_id,
                "artifact_id": artifact["artifact_id"],
                "target_id": target["target_id"],
                "location_ref": location_ref,
                "sha256": sha256,
                "size_bytes": size_bytes,
                "format": format,
                "tracking_state": tracking_state,
                "recorded_by": recorded_by,
                "recorded_at": self._now(connection),
            }
            self._validate(row, "task-inventory-record-v1")
            self._insert_row(connection, "task_inventory_records", row)
            self._append_event(
                connection,
                task_id,
                "inventory_recorded",
                actor,
                reason_ref=location_ref,
            )
            if task["current_status"] == "shipped":
                self._transition(
                    connection, task_id, actor, "inventoried", location_ref
                )
            return inventory_id

    def mark_shipped(
        self,
        task_id: str,
        actor: str,
        artifact_ref: str,
        storage_target_ref: str,
        inventory_ref: str,
    ) -> None:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "mark_shipped")
            self._require_status(task, "shipping_ready", "mark_shipped")
            artifact = self._artifact(connection, task_id, artifact_ref)
            target = self._resolve_storage_target(
                connection, task_id, storage_target_ref
            )
            if target["resolved_result"] != "pass":
                raise TransitionRejected("mark_shipped requires a pass storage target")
            self._require_gate(connection, task_id, "shipping", "mark_shipped")
            inventory = self._inventory(
                connection,
                task_id,
                artifact["artifact_id"],
                target["target_id"],
                inventory_ref,
            )
            if not inventory["location_ref"] or not inventory["sha256"]:
                raise TransitionRejected(
                    "mark_shipped requires inventory location and sha256"
                )
            self._transition(
                connection, task_id, actor, "shipped", inventory["inventory_id"]
            )
            self._append_event(
                connection,
                task_id,
                "shipped",
                actor,
                reason_ref=inventory["inventory_id"],
            )
            self._transition(
                connection, task_id, actor, "inventoried", inventory["inventory_id"]
            )

    def record_validation(
        self,
        task_id: str,
        actor: str,
        artifact_ref: str,
        inventory_id: str,
        validation_item_ref: str,
        result: str,
        mode: str,
        validated_by: str,
        evidence_ref: str,
        storage_condition_ref: str | None = None,
    ) -> int:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "record_validation")
            self._require_status(
                task,
                ("shipped", "inventoried", "validating"),
                "record_validation",
            )
            artifact = self._artifact(connection, task_id, artifact_ref)
            inventory = self._inventory(
                connection,
                task_id,
                artifact["artifact_id"],
                None,
                inventory_id,
            )
            if inventory["artifact_id"] != artifact["artifact_id"]:
                raise TransitionRejected("inventory does not belong to artifact")
            now = self._now(connection)
            if connection.execute(
                """
                SELECT 1 FROM task_validations
                WHERE task_id = ? AND artifact_id = ? AND inventory_id = ?
                  AND validation_item_ref = ?
                """,
                (
                    task_id,
                    artifact["artifact_id"],
                    inventory["inventory_id"],
                    validation_item_ref,
                ),
            ).fetchone():
                raise TransitionRejected("validation result already recorded")
            row = {
                "validation_id": self._next_int_id(connection, "validations"),
                "task_id": task_id,
                "artifact_id": artifact["artifact_id"],
                "inventory_id": inventory["inventory_id"],
                "validation_item_ref": validation_item_ref,
                "storage_condition_ref": storage_condition_ref,
                "mode": mode,
                "result": result,
                "evidence_ref": evidence_ref,
                "validated_by": validated_by,
                "validated_at": now,
            }
            self._validate(row, "task-validation-v1")
            self._insert_row(connection, "task_validations", row)
            self._append_event(
                connection,
                task_id,
                "validation_recorded",
                actor,
                reason_ref=evidence_ref,
            )
            self._sync_required_ref(
                connection, task_id, "validation", validation_item_ref, result, now
            )
            if storage_condition_ref:
                self._sync_required_ref(
                    connection, task_id, "storage", storage_condition_ref, result, now
                )
            if task["current_status"] == "shipped":
                self._transition(
                    connection, task_id, actor, "inventoried", evidence_ref
                )
                task = self._task(connection, task_id)
            if task["current_status"] == "inventoried":
                self._transition(
                    connection, task_id, actor, "validating", evidence_ref
                )
            gate = evaluate_gate(
                self._required_refs(connection, task_id),
                GATE_KINDS["validated"],
            )
            if gate.satisfied:
                self._transition(
                    connection, task_id, actor, "validated", evidence_ref
                )
            return int(row["validation_id"])

    def mark_deliverable(
        self,
        task_id: str,
        actor: str,
        artifact_ref: str,
        validation_id: int,
        version_ref: str,
        release_candidate_ref: str | None = None,
    ) -> str:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "mark_deliverable")
            self._require_status(task, "validated", "mark_deliverable")
            artifact = self._artifact(connection, task_id, artifact_ref)
            validation = connection.execute(
                """
                SELECT * FROM task_validations
                WHERE validation_id = ? AND task_id = ? AND artifact_id = ?
                """,
                (validation_id, task_id, artifact["artifact_id"]),
            ).fetchone()
            if validation is None:
                raise TaskNotFound(f"validation not found: {validation_id}")
            if dict(validation)["result"] != "pass":
                raise TransitionRejected(
                    "mark_deliverable requires a pass validation result"
                )
            self._require_gate(
                connection, task_id, "deliverable", "mark_deliverable"
            )
            has_target = connection.execute(
                """
                SELECT 1 FROM task_storage_targets
                WHERE task_id = ? AND resolved_result = 'pass' LIMIT 1
                """,
                (task_id,),
            ).fetchone()
            has_inventory = connection.execute(
                "SELECT 1 FROM task_inventory_records WHERE task_id = ? LIMIT 1",
                (task_id,),
            ).fetchone()
            if not has_target or not has_inventory:
                raise TransitionRejected(
                    "mark_deliverable requires resolved storage and inventory"
                )
            if connection.execute(
                """
                SELECT 1 FROM task_deliverables
                WHERE task_id = ? AND artifact_id = ? AND version_ref = ?
                """,
                (task_id, artifact["artifact_id"], version_ref),
            ).fetchone():
                raise TransitionRejected("deliverable already marked for version")
            deliverable_id = derive_record_id(
                "deliverable", task_id, artifact["artifact_id"], version_ref
            )
            row = {
                "deliverable_id": deliverable_id,
                "task_id": task_id,
                "artifact_id": artifact["artifact_id"],
                "validation_id": validation_id,
                "version_ref": version_ref,
                "release_candidate_ref": release_candidate_ref,
                "release_ref": None,
                "status": "candidate",
                "marked_by": actor,
                "marked_at": self._now(connection),
            }
            self._validate(row, "task-deliverable-v1")
            self._insert_row(connection, "task_deliverables", row)
            self._append_event(
                connection,
                task_id,
                "deliverable_marked",
                actor,
                reason_ref=version_ref,
            )
            self._transition(
                connection, task_id, actor, "deliverable_ready", version_ref
            )
            return deliverable_id

    def close(
        self,
        task_id: str,
        actor: str,
        summary_ref: str,
        outcome: str,
        non_deliverable_reason_ref: str | None = None,
    ) -> None:
        if outcome not in ("deliverable", "non_deliverable"):
            raise InputRejected("outcome must be 'deliverable' or 'non_deliverable'")
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "close")
            if outcome == "deliverable":
                if non_deliverable_reason_ref is not None:
                    raise InputRejected(
                        "non_deliverable_reason_ref is only valid for non_deliverable close"
                    )
                self._require_status(task, "deliverable_ready", "close deliverable")
                has_deliverable = connection.execute(
                    "SELECT 1 FROM task_deliverables WHERE task_id = ? LIMIT 1",
                    (task_id,),
                ).fetchone()
                if not has_deliverable:
                    raise TransitionRejected(
                        "deliverable close requires a marked deliverable"
                    )
                self._record_document_ref(
                    connection, task_id, "summary", summary_ref, None
                )
                self._transition(
                    connection, task_id, actor, "closed", summary_ref
                )
                return
            if non_deliverable_reason_ref is None or not str(
                non_deliverable_reason_ref
            ).strip():
                raise InputRejected(
                    "non_deliverable close requires non_deliverable_reason_ref"
                )
            if connection.execute(
                "SELECT 1 FROM task_deliverables WHERE task_id = ? LIMIT 1",
                (task_id,),
            ).fetchone():
                raise TransitionRejected(
                    "task with a deliverable cannot close as non_deliverable"
                )
            self._record_document_ref(
                connection, task_id, "summary", summary_ref, None
            )
            self._record_document_ref(
                connection,
                task_id,
                "reason",
                non_deliverable_reason_ref,
                None,
            )
            self._transition(
                connection,
                task_id,
                actor,
                "closed",
                non_deliverable_reason_ref,
            )

    def fail(self, task_id: str, actor: str, reason_ref: str) -> None:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "fail")
            if not isinstance(reason_ref, str) or not reason_ref.strip():
                raise InputRejected("fail requires reason_ref")
            self._transition(connection, task_id, actor, "failed", reason_ref)

    def quarantine(
        self,
        task_id: str,
        actor: str,
        reason_ref: str,
        quarantine_ref: str | None = None,
    ) -> None:
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "quarantine")
            if not isinstance(reason_ref, str) or not reason_ref.strip():
                raise InputRejected("quarantine requires reason_ref")
            self._record_document_ref(connection, task_id, "reason", reason_ref, None)
            if quarantine_ref is not None:
                self._record_document_ref(
                    connection, task_id, "evidence", quarantine_ref, None
                )
            self._transition(
                connection, task_id, actor, "quarantined", reason_ref
            )

    def replan(
        self,
        task_id: str,
        actor: str,
        new_task_doc_path: str,
        reason_ref: str,
        created_by: str,
    ) -> str:
        with self._transaction() as connection:
            old_task = self._task(connection, task_id)
            if old_task["current_status"] not in ("failed", "quarantined"):
                raise TransitionRejected(
                    "replan is only allowed for failed or quarantined tasks"
                )
            if not isinstance(reason_ref, str) or not reason_ref.strip():
                raise InputRejected("replan requires reason_ref (owner approval)")
            new_task_id = derive_task_id(new_task_doc_path)
            if new_task_id == task_id:
                raise InputRejected("replan must create a new task document")
            if connection.execute(
                "SELECT 1 FROM tasks WHERE task_id = ?", (new_task_id,)
            ).fetchone():
                raise TransitionRejected(f"task already exists: {new_task_id}")
            now = self._now(connection)
            new_task = {
                "task_id": new_task_id,
                "task_doc_path": new_task_doc_path,
                "task_doc_sha256": None,
                "work_type": old_task["work_type"],
                "contract_ref": old_task["contract_ref"],
                "study_ref": old_task["study_ref"],
                "current_status": "open",
                "created_by": created_by,
                "created_at": now,
                "updated_at": now,
                "terminal_at": None,
            }
            self._validate(new_task, "task-record-v1")
            self._insert_row(connection, "tasks", new_task)
            self._append_event(connection, new_task_id, "created", created_by)
            for from_id, to_id, link_type in (
                (new_task_id, task_id, "supersedes"),
                (task_id, new_task_id, "superseded-by"),
            ):
                link = {
                    "link_id": self._next_int_id(connection, "links"),
                    "from_task_id": from_id,
                    "to_task_id": to_id,
                    "link_type": link_type,
                    "reason_ref": reason_ref,
                    "created_by": created_by,
                    "created_at": now,
                }
                self._validate(link, "task-link-v1")
                self._insert_row(connection, "task_links", link)
            self._record_document_ref(
                connection, task_id, "reason", reason_ref, None
            )
            self._append_event(
                connection,
                task_id,
                "replanned",
                actor,
                reason_ref=reason_ref,
            )
            return new_task_id

    def update_status(
        self,
        task_id: str,
        actor: str,
        to_status: str,
        reason_ref: str,
    ) -> None:
        if to_status not in TASK_STATUSES:
            raise InputRejected(f"unknown status: {to_status}")
        if not isinstance(reason_ref, str) or not reason_ref.strip():
            raise InputRejected("update_status requires reason_ref")
        with self._transaction() as connection:
            task = self._task(connection, task_id)
            self._require_non_terminal(task, "update_status")
            current = task["current_status"]
            if transition_owned_by_operation(to_status):
                raise TransitionRejected(
                    f"transition to {to_status} requires its dedicated operation; "
                    "generic update_status is not allowed"
                )
            if not self._edge_allowed(connection, current, to_status):
                raise TransitionRejected(
                    f"transition {current} -> {to_status} is not allowed"
                )
            now = self._now(connection)
            if to_status == "in_progress":
                active = connection.execute(
                    """
                    SELECT * FROM agent_claims
                    WHERE task_id = ? AND released_at IS NULL
                    ORDER BY claim_id DESC LIMIT 1
                    """,
                    (task_id,),
                ).fetchone()
                if active is None or not claim_is_active(dict(active), now):
                    raise TransitionRejected("in_progress requires an active claim")
                if dict(active)["agent_id"] != actor:
                    raise TransitionRejected("only the active claim holder can start")
            elif to_status == "accepted":
                self._require_gate(connection, task_id, "accepted", "update_status")
            elif to_status == "shipping_ready":
                self._require_gate(connection, task_id, "shipping", "update_status")
                has_target = connection.execute(
                    """
                    SELECT 1 FROM task_storage_targets
                    WHERE task_id = ? AND resolved_result = 'pass' LIMIT 1
                    """,
                    (task_id,),
                ).fetchone()
                if not has_target:
                    raise TransitionRejected(
                        "shipping_ready requires a resolved pass storage target"
                    )
            elif to_status == "inventoried":
                if not connection.execute(
                    "SELECT 1 FROM task_inventory_records WHERE task_id = ? LIMIT 1",
                    (task_id,),
                ).fetchone():
                    raise TransitionRejected(
                        "inventoried requires an inventory record"
                    )
            elif to_status == "validating":
                if not connection.execute(
                    "SELECT 1 FROM task_inventory_records WHERE task_id = ? LIMIT 1",
                    (task_id,),
                ).fetchone():
                    raise TransitionRejected(
                        "validating requires an inventory record"
                    )
            elif to_status == "validated":
                if not connection.execute(
                    "SELECT 1 FROM task_inventory_records WHERE task_id = ? LIMIT 1",
                    (task_id,),
                ).fetchone():
                    raise TransitionRejected(
                        "validated requires an inventory record"
                    )
                self._require_gate(connection, task_id, "validated", "update_status")
            self._transition(connection, task_id, actor, to_status, reason_ref)

    # ------------------------------------------------------------------
    # Read-only reports and audit
    # ------------------------------------------------------------------

    def audit(self) -> dict:
        """Read-only audit of the local task index (never mutates/repairs)."""

        with self._read_connection() as connection:
            verify_schema_present(connection)
            return run_audit(connection)

    def status(self, status_filter: str | None = None) -> dict:
        """Read-only local task-index status (not a global coverage report)."""

        if status_filter is not None and status_filter not in TASK_STATUSES:
            raise InputRejected(f"unknown status filter: {status_filter}")
        with self._read_connection() as connection:
            verify_schema_present(connection)
            return build_status_report(connection, status_filter=status_filter)

    def show(self, task_id: str) -> dict:
        """Read-only detailed task record from the local index."""

        with self._read_connection() as connection:
            verify_schema_present(connection)
            return build_task_report(connection, task_id)

    def get_task_record(self, task_id: str) -> dict:
        """Return the serialized ``tasks`` record (validates structure)."""

        report = self.show(task_id)
        record = dict(report["task"])
        self._validate(record, "task-record-v1")
        return record

    def export_task_record(self, task_id: str) -> dict:
        return self.get_task_record(task_id)
