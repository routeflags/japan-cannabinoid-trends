"""Contract tests for the task-management record schemas (structural only).

Each schema validates one serialized index record; domain transition/gate
semantics live in ``task_management.domain`` and are tested separately.
"""

from __future__ import annotations

import json

from validation.core import validate_document
from validation.schema_registry import SCHEMA_REGISTRY, get_schema
from task_management.records import validate_record

TASK_SCHEMA_IDS = (
    "task-record-v1",
    "task-document-ref-v1",
    "task-required-ref-v1",
    "task-event-v1",
    "task-link-v1",
    "task-claim-v1",
    "task-artifact-v1",
    "task-evaluation-v1",
    "task-storage-target-v1",
    "task-inventory-record-v1",
    "task-validation-v1",
    "task-deliverable-v1",
)

NOW = "2026-10-16T12:00:00.000Z"
SHA = "a" * 64


def _fixtures():
    return {
        "task-record-v1": {
            "task_id": "task_20261016_0001",
            "task_doc_path": ".agents/task-manager/tasks/task_20261016_0001.md",
            "task_doc_sha256": None,
            "work_type": "production",
            "contract_ref": "contract-ledger:demo",
            "study_ref": "datasets/demo",
            "current_status": "open",
            "created_by": "AGENT",
            "created_at": NOW,
            "updated_at": NOW,
            "terminal_at": None,
        },
        "task-document-ref-v1": {
            "document_ref_id": 1,
            "task_id": "task_20261016_0001",
            "doc_role": "plan",
            "doc_path": "docs/plan.md",
            "doc_sha256": None,
            "content_stored_in_db": 0,
            "recorded_at": NOW,
        },
        "task-required-ref-v1": {
            "required_ref_id": 1,
            "task_id": "task_20261016_0001",
            "kind": "acceptance",
            "ref": "C:condition-1",
            "source_doc_path": "docs/contract.md",
            "source_doc_sha256": None,
            "status": "pending",
            "waived_by": None,
            "waiver_reason_ref": None,
            "waived_at": None,
            "resolved_at": None,
        },
        "task-event-v1": {
            "event_id": 1,
            "task_id": "task_20261016_0001",
            "event_type": "created",
            "from_status": None,
            "to_status": None,
            "actor": "AGENT",
            "reason_ref": None,
            "occurred_at": NOW,
        },
        "task-link-v1": {
            "link_id": 1,
            "from_task_id": "task_new",
            "to_task_id": "task_old",
            "link_type": "supersedes",
            "reason_ref": "docs/owner-approval.md",
            "created_by": "AGENT",
            "created_at": NOW,
        },
        "task-claim-v1": {
            "claim_id": 1,
            "task_id": "task_20261016_0001",
            "agent_id": "AGENT",
            "claimed_at": NOW,
            "expires_at": "2026-10-16T13:00:00.000Z",
            "released_at": None,
        },
        "task-artifact-v1": {
            "artifact_id": "artifact_abcdef1234567890abcdef12",
            "task_id": "task_20261016_0001",
            "artifact_role": "artifact",
            "artifact_ref": "datasets/demo/data/processed/out.csv",
            "data_layer": "processed",
            "sensitivity": "public_candidate",
            "content_stored_in_db": 0,
            "created_at": NOW,
        },
        "task-evaluation-v1": {
            "evaluation_id": 1,
            "task_id": "task_20261016_0001",
            "artifact_id": "artifact_abcdef1234567890abcdef12",
            "condition_ref": "C:condition-1",
            "validation_item_ref": None,
            "result": "pass",
            "evaluator": "AGENT",
            "evidence_ref": "docs/evidence/e1.md",
            "evaluated_at": NOW,
        },
        "task-storage-target-v1": {
            "target_id": "target_abcdef1234567890abcdef12",
            "task_id": "task_20261016_0001",
            "storage_condition_ref": "S:condition-1",
            "target_kind": "repository",
            "target_ref": "datasets/demo/data/processed/out.csv",
            "resolved_result": "pass",
            "evidence_ref": "docs/evidence/s1.md",
        },
        "task-inventory-record-v1": {
            "inventory_id": "inventory_abcdef1234567890abcdef12",
            "task_id": "task_20261016_0001",
            "artifact_id": "artifact_abcdef1234567890abcdef12",
            "target_id": "target_abcdef1234567890abcdef12",
            "location_ref": "datasets/demo/data/processed/out.csv",
            "sha256": SHA,
            "size_bytes": 12,
            "format": "csv",
            "tracking_state": "tracked",
            "recorded_by": "AGENT",
            "recorded_at": NOW,
        },
        "task-validation-v1": {
            "validation_id": 1,
            "task_id": "task_20261016_0001",
            "artifact_id": "artifact_abcdef1234567890abcdef12",
            "inventory_id": "inventory_abcdef1234567890abcdef12",
            "validation_item_ref": "V:item-1",
            "storage_condition_ref": "S:condition-1",
            "mode": "automated",
            "result": "pass",
            "evidence_ref": "docs/evidence/v1.md",
            "validated_by": "AGENT",
            "validated_at": NOW,
        },
        "task-deliverable-v1": {
            "deliverable_id": "deliverable_abcdef1234567890abcdef12",
            "task_id": "task_20261016_0001",
            "artifact_id": "artifact_abcdef1234567890abcdef12",
            "validation_id": 1,
            "version_ref": "v0.1.0",
            "release_candidate_ref": None,
            "release_ref": None,
            "status": "candidate",
            "marked_by": "AGENT",
            "marked_at": NOW,
        },
    }


def test_all_task_schemas_are_registered():
    for schema_id in TASK_SCHEMA_IDS:
        assert schema_id in SCHEMA_REGISTRY
        assert get_schema(schema_id) is SCHEMA_REGISTRY[schema_id]


def test_valid_record_fixtures_pass_each_schema():
    fixtures = _fixtures()
    assert set(fixtures) == set(TASK_SCHEMA_IDS)
    for schema_id, record in fixtures.items():
        valid, issues = validate_record(record, schema_id)
        assert valid, (schema_id, issues)


def test_unknown_fields_are_rejected():
    valid, issues = validate_record(
        {"task_id": "task_1", "content": "body text"}, "task-record-v1"
    )
    assert not valid
    assert any(issue["code"] == "REQUIRED_FIELD_MISSING" for issue in issues)
    assert any(issue["code"] == "UNKNOWN_FIELD" for issue in issues)


def test_absolute_and_multiline_paths_are_rejected_structurally():
    base = _fixtures()["task-artifact-v1"]
    for bad in ("/absolute/out.csv", "docs/a\nb", "~home/out.csv"):
        record = dict(base, artifact_ref=bad)
        valid, issues = validate_record(record, "task-artifact-v1")
        assert not valid, bad
        assert any(issue["code"] == "PATTERN_MISMATCH" for issue in issues)


def test_bad_hash_and_enum_are_rejected_structurally():
    base = _fixtures()["task-inventory-record-v1"]
    bad_hash = dict(base, sha256="A" * 64)
    valid, issues = validate_record(bad_hash, "task-inventory-record-v1")
    assert not valid and any(i["code"] == "PATTERN_MISMATCH" for i in issues)
    bad_enum = dict(base, tracking_state="staged")
    valid, issues = validate_record(bad_enum, "task-inventory-record-v1")
    assert not valid and any(i["code"] == "UNALLOWED_VALUE" for i in issues)


def test_removed_lifecycle_states_are_rejected():
    for status in ("proposed", "planned", "claimed", "awaiting_evaluation"):
        record = dict(_fixtures()["task-record-v1"], current_status=status)
        valid, issues = validate_record(record, "task-record-v1")
        assert not valid, status
        assert any(issue["code"] == "UNALLOWED_VALUE" for issue in issues), status


def test_content_storage_flag_is_structurally_zero():
    record = dict(_fixtures()["task-artifact-v1"], content_stored_in_db=1)
    valid, issues = validate_record(record, "task-artifact-v1")
    assert not valid
    assert any(issue["code"] == "UNALLOWED_VALUE" for issue in issues)


def test_structural_layer_does_not_enforce_state_machine_semantics():
    # An open task carrying a shipped status is structurally valid (enum)
    # but semantically impossible; the transition layer owns that decision.
    record = dict(_fixtures()["task-record-v1"], current_status="shipped")
    result = validate_document(record, get_schema("task-record-v1"))
    assert result.valid is True


def test_event_schema_is_json_serializable_structural_only():
    # from/to pairing is a domain rule (domain.py/facade), not Cerberus.
    record = dict(_fixtures()["task-event-v1"], event_type="status_changed")
    valid, _issues = validate_record(record, "task-event-v1")
    assert valid is True
    assert json.dumps(record)
