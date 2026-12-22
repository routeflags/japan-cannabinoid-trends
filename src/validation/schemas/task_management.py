"""Task-management record schemas (local workflow index).

Contract source
---------------
- ``docs/plan/20261016-task-management-sqlite-design.md`` (§3.2 API, §4.2
  DDL, §5 state machine): the local SQLite task-status index.
- ``docs/specs/task-management.md``: implemented operational contract.

Scope
-----
**Structural validation only.**  Each schema validates the shape of one
index record (field presence, type, enum membership, path/ref/hash syntax,
unknown-field rejection).  It does **not** own domain verdicts or workflow
semantics:

- status transitions, required-condition gates, claim expiry, quarantine
  blocking, waiver completion and replan rules live in
  ``task_management.domain`` / ``task_management.facade``;
- audit/integrity findings live in ``task_management.audit``;
- research-data contract validation remains in the G1-G7 schemas.

Registering these schemas through ``validation.schema_registry`` keeps one
Cerberus entry point (``validation.core``) and one schema coverage test.
The records never carry task/issue/evaluation/validation prose: every text
column is an identifier, a relative reference, a short enum or a hash.

Interpretations recorded for review
-----------------------------------
- Records are the serialized rows of the plan's §4.2 DDL tables.  Server
  generated columns are declared because the facade validates the complete
  record before INSERT; this avoids Cerberus silently accepting an invalid
  persisted row.
- ``task_id`` is the local task identifier derived from the task document
  file stem (plan §4.2 example ``task_20261016_0001``).  It is restricted to
  a short single-line ASCII token so it can be used safely in references.
- Relative refs reject a leading ``/``, ``~``-prefixed home paths, Windows
  drive paths and embedded newlines (plan §4.1/§4.2, AGENTS.md raw/path
  rules).  References that are not filesystem paths (for example
  ``contract-ledger:...`` or ``C:...``) are accepted by the same pattern as
  long as they do not look like an absolute path.
- ``content_stored_in_db`` is structurally fixed to ``0``: the database is an
  index, never a payload/content store (plan §1.2, §6-9).
"""

from __future__ import annotations

#: Local task lifecycle states (docs/specs/task-management.md §5).
TASK_STATUSES = [
    "open",
    "in_progress",
    "accepted",
    "shipping_ready",
    "shipped",
    "inventoried",
    "validating",
    "validated",
    "deliverable_ready",
    "closed",
    "failed",
    "quarantined",
]

TERMINAL_TASK_STATUSES = ["closed", "failed", "quarantined"]

#: Task work categories (plan §4.2 CHECK).
WORK_TYPES = [
    "contract",
    "study",
    "production",
    "shipping",
    "storage",
    "inventory",
    "validation",
    "deliverable",
    "release_candidate",
    "documentation",
]

DOCUMENT_ROLES = [
    "task_body",
    "issue_body",
    "plan",
    "reason",
    "evidence",
    "summary",
]

REQUIRED_REF_KINDS = ["acceptance", "validation", "storage"]

REQUIRED_REF_STATUSES = [
    "pending",
    "pass",
    "fail",
    "unknown",
    "partial",
    "collection_failed",
    "observed_zero",
    "missing",
    "waived",
]

EVENT_TYPES = [
    "created",
    "status_changed",
    "claimed",
    "claim_released",
    "artifact_recorded",
    "required_ref_recorded",
    "waiver_recorded",
    "evaluation_recorded",
    "shipping_prepared",
    "shipped",
    "inventory_recorded",
    "validation_recorded",
    "deliverable_marked",
    "replanned",
    "correction",
]

LINK_TYPES = ["supersedes", "superseded-by", "related"]

ARTIFACT_ROLES = [
    "input_ref",
    "intermediate_artifact",
    "artifact",
    "deliverable_candidate",
]

DATA_LAYERS = [
    "raw",
    "interim",
    "processed",
    "analysis",
    "publication",
    "metadata",
    "unknown",
]

SENSITIVITIES = [
    "public_candidate",
    "restricted",
    "private",
    "unknown",
]

EVALUATION_RESULTS = [
    "pass",
    "fail",
    "unknown",
    "partial",
    "collection_failed",
    "observed_zero",
    "missing",
    "waived",
]

VALIDATION_RESULTS = [
    "pass",
    "fail",
    "unknown",
    "partial",
    "missing",
    "waived",
]

STORAGE_TARGET_KINDS = ["local", "repository", "remote"]

STORAGE_RESULT_VALUES = ["pass", "fail", "unknown"]

#: G6 git-tracking vocabulary (plan §4.2 note; same as
#: ``validation.g6_inventory``).
TRACKING_STATES = ["tracked", "ignored", "untracked_unignored", "absent"]

DELIVERABLE_STATUSES = ["candidate", "ready", "rejected"]

VALIDATION_MODES = ["automated", "manual"]

#: Relative reference / path pattern.  Rejects a leading ``/``, ``~`` home
#: paths, Windows drive-qualified paths and embedded CR/LF/NUL.  Length is
#: capped at 512 so a long prose body cannot be smuggled into a ref column.
RELATIVE_REF_PATTERN = r"^(?!/)(?!~)(?![A-Za-z]:[\\/])(?=.*\S)(?!.*[\r\n\x00]).{1,512}\Z"

#: Short identifier pattern (task ids, generated record ids).
ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z"

#: Single-line actor / agent identifier.
ACTOR_PATTERN = r"^(?=.*\S)[^\r\n\x00]{1,128}\Z"

#: Short format token (``json`` / ``csv`` / ...).
FORMAT_PATTERN = r"^(?=.*\S)[^\r\n\x00]{1,64}\Z"

SHA256_PATTERN = r"^[0-9a-f]{64}$"


def _ref(*, nullable: bool = False, required: bool = True) -> dict:
    return {
        "type": "string",
        "required": required,
        "empty": False,
        "regex": RELATIVE_REF_PATTERN,
        "nullable": nullable,
    }


def _sha(*, required: bool = False) -> dict:
    return {
        "type": "string",
        "required": required,
        "empty": False,
        "regex": SHA256_PATTERN,
        "nullable": True,
    }


def _status(*, required: bool = False) -> dict:
    return {
        "type": "string",
        "required": required,
        "allowed": TASK_STATUSES,
        "nullable": True,
    }


_TASK_RECORD = {
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "task_doc_path": _ref(),
    "task_doc_sha256": _sha(),
    "work_type": {
        "type": "string",
        "required": True,
        "allowed": WORK_TYPES,
    },
    "contract_ref": _ref(),
    "study_ref": _ref(nullable=True, required=False),
    "current_status": {
        "type": "string",
        "required": True,
        "allowed": TASK_STATUSES,
    },
    "created_by": {
        "type": "string",
        "required": True,
        "regex": ACTOR_PATTERN,
    },
    "created_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
    "updated_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
    "terminal_at": {
        "type": "string",
        "required": False,
        "empty": False,
        "iso_datetime": True,
        "nullable": True,
    },
}

_DOCUMENT_REF = {
    "document_ref_id": {
        "type": "integer",
        "required": True,
        "min": 1,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "doc_role": {
        "type": "string",
        "required": True,
        "allowed": DOCUMENT_ROLES,
    },
    "doc_path": _ref(),
    "doc_sha256": _sha(),
    "content_stored_in_db": {
        "type": "integer",
        "required": True,
        "allowed": [0],
    },
    "recorded_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
}

_REQUIRED_REF = {
    "required_ref_id": {
        "type": "integer",
        "required": True,
        "min": 1,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "kind": {
        "type": "string",
        "required": True,
        "allowed": REQUIRED_REF_KINDS,
    },
    "ref": _ref(),
    "source_doc_path": _ref(),
    "source_doc_sha256": _sha(),
    "status": {
        "type": "string",
        "required": True,
        "allowed": REQUIRED_REF_STATUSES,
    },
    "waived_by": {
        "type": "string",
        "required": False,
        "regex": ACTOR_PATTERN,
        "nullable": True,
    },
    "waiver_reason_ref": _ref(nullable=True, required=False),
    "waived_at": {
        "type": "string",
        "required": False,
        "empty": False,
        "iso_datetime": True,
        "nullable": True,
    },
    "resolved_at": {
        "type": "string",
        "required": False,
        "empty": False,
        "iso_datetime": True,
        "nullable": True,
    },
}

_EVENT = {
    "event_id": {
        "type": "integer",
        "required": True,
        "min": 1,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "event_type": {
        "type": "string",
        "required": True,
        "allowed": EVENT_TYPES,
    },
    "from_status": _status(),
    "to_status": _status(),
    "actor": {
        "type": "string",
        "required": True,
        "regex": ACTOR_PATTERN,
    },
    "reason_ref": _ref(nullable=True, required=False),
    "occurred_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
}

_LINK = {
    "link_id": {
        "type": "integer",
        "required": True,
        "min": 1,
    },
    "from_task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "to_task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "link_type": {
        "type": "string",
        "required": True,
        "allowed": LINK_TYPES,
    },
    "reason_ref": _ref(),
    "created_by": {
        "type": "string",
        "required": True,
        "regex": ACTOR_PATTERN,
    },
    "created_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
}

_CLAIM = {
    "claim_id": {
        "type": "integer",
        "required": True,
        "min": 1,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "agent_id": {
        "type": "string",
        "required": True,
        "regex": ACTOR_PATTERN,
    },
    "claimed_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
    "expires_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
    "released_at": {
        "type": "string",
        "required": False,
        "empty": False,
        "iso_datetime": True,
        "nullable": True,
    },
}

_ARTIFACT = {
    "artifact_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "artifact_role": {
        "type": "string",
        "required": True,
        "allowed": ARTIFACT_ROLES,
    },
    "artifact_ref": _ref(),
    "data_layer": {
        "type": "string",
        "required": True,
        "allowed": DATA_LAYERS,
    },
    "sensitivity": {
        "type": "string",
        "required": True,
        "allowed": SENSITIVITIES,
    },
    "content_stored_in_db": {
        "type": "integer",
        "required": True,
        "allowed": [0],
    },
    "created_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
}

_EVALUATION = {
    "evaluation_id": {
        "type": "integer",
        "required": True,
        "min": 1,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "artifact_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "condition_ref": _ref(),
    "validation_item_ref": _ref(nullable=True, required=False),
    "result": {
        "type": "string",
        "required": True,
        "allowed": EVALUATION_RESULTS,
    },
    "evaluator": {
        "type": "string",
        "required": True,
        "regex": ACTOR_PATTERN,
    },
    "evidence_ref": _ref(),
    "evaluated_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
}

_STORAGE_TARGET = {
    "target_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "storage_condition_ref": _ref(),
    "target_kind": {
        "type": "string",
        "required": True,
        "allowed": STORAGE_TARGET_KINDS,
    },
    "target_ref": _ref(),
    "resolved_result": {
        "type": "string",
        "required": True,
        "allowed": STORAGE_RESULT_VALUES,
    },
    "evidence_ref": _ref(),
}

_INVENTORY = {
    "inventory_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "artifact_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "target_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "location_ref": _ref(),
    "sha256": _sha(),
    "size_bytes": {
        "type": "integer",
        "required": False,
        "min": 0,
        "nullable": True,
    },
    "format": {
        "type": "string",
        "required": True,
        "regex": FORMAT_PATTERN,
    },
    "tracking_state": {
        "type": "string",
        "required": True,
        "allowed": TRACKING_STATES,
    },
    "recorded_by": {
        "type": "string",
        "required": True,
        "regex": ACTOR_PATTERN,
    },
    "recorded_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
}

_VALIDATION = {
    "validation_id": {
        "type": "integer",
        "required": True,
        "min": 1,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "artifact_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "inventory_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "validation_item_ref": _ref(),
    "storage_condition_ref": _ref(nullable=True, required=False),
    "mode": {
        "type": "string",
        "required": True,
        "allowed": VALIDATION_MODES,
    },
    "result": {
        "type": "string",
        "required": True,
        "allowed": VALIDATION_RESULTS,
    },
    "evidence_ref": _ref(),
    "validated_by": {
        "type": "string",
        "required": True,
        "regex": ACTOR_PATTERN,
    },
    "validated_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
}

_DELIVERABLE = {
    "deliverable_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "task_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "artifact_id": {
        "type": "string",
        "required": True,
        "regex": ID_PATTERN,
    },
    "validation_id": {
        "type": "integer",
        "required": True,
        "min": 1,
    },
    "version_ref": _ref(),
    "release_candidate_ref": _ref(nullable=True, required=False),
    "release_ref": _ref(nullable=True, required=False),
    "status": {
        "type": "string",
        "required": True,
        "allowed": DELIVERABLE_STATUSES,
    },
    "marked_by": {
        "type": "string",
        "required": True,
        "regex": ACTOR_PATTERN,
    },
    "marked_at": {
        "type": "string",
        "required": True,
        "empty": False,
        "iso_datetime": True,
    },
}

TASK_RECORD_SCHEMA = _TASK_RECORD
TASK_DOCUMENT_REF_SCHEMA = _DOCUMENT_REF
TASK_REQUIRED_REF_SCHEMA = _REQUIRED_REF
TASK_EVENT_SCHEMA = _EVENT
TASK_LINK_SCHEMA = _LINK
TASK_CLAIM_SCHEMA = _CLAIM
TASK_ARTIFACT_SCHEMA = _ARTIFACT
TASK_EVALUATION_SCHEMA = _EVALUATION
TASK_STORAGE_TARGET_SCHEMA = _STORAGE_TARGET
TASK_INVENTORY_RECORD_SCHEMA = _INVENTORY
TASK_VALIDATION_SCHEMA = _VALIDATION
TASK_DELIVERABLE_SCHEMA = _DELIVERABLE
