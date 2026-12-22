"""Schema contract for the topic × source coverage-expansion cycle plan.

The plan is a derived, evidence-linked disposition inventory over the
committed topic × platform coverage matrix.  It records what happens to every
reconciliation/gap cell without promoting unresolved evidence to adopted
coverage, converting no-result/request-failure/unperformed outcomes to
``observed_zero``, or authorizing collection or publication by itself.

Structural validation only.  Cross-field rules (a disposition row exists for
exactly the matrix's gap cells, and its outcomes follow from the matrix
attempts) belong to the builder and its tests.
"""

from __future__ import annotations

from validation.schemas.topic_coverage import (
    COVERAGE_ADOPTION_STATES,
    COVERAGE_RETENTION_STATES,
    COVERAGE_SOURCE_OUTCOMES,
)

__all__ = [
    "COVERAGE_CYCLE_DISPOSITIONS",
    "COVERAGE_CYCLE_NEXT_ACTIONS",
    "COVERAGE_CYCLE_PLANNING_STATES",
    "COVERAGE_CYCLE_REASON_CODES",
    "COVERAGE_CYCLE_RESOLUTION_STATES",
    "COVERAGE_CYCLE_TRIAGE_PHASES",
    "COVERAGE_EXPANSION_CYCLE_SCHEMA_ID",
    "COVERAGE_EXPANSION_CYCLE_SCHEMA_VERSION",
    "COVERAGE_EXPANSION_CYCLE_SCHEMA",
    "COVERAGE_GAP_PROGRESS_STATES",
]

COVERAGE_EXPANSION_CYCLE_SCHEMA_ID = "coverage-expansion-cycle-v1"
COVERAGE_EXPANSION_CYCLE_SCHEMA_VERSION = "1.0.0"

#: Matrix progress states that the cycle plan must document cell by cell.
COVERAGE_GAP_PROGRESS_STATES = [
    "reconciliation_required",
    "reinvestigation_needed",
    "unperformed",
]

COVERAGE_CYCLE_DISPOSITIONS = [
    "candidate_evidence_unresolved",
    "source_record_unverified",
    "request_failure_unresolved",
    "no_result_review_required",
    "unperformed_in_scope",
    "unresolved_requires_review",
]

COVERAGE_CYCLE_REASON_CODES = [
    "legacy_run_requires_lineage_reconciliation",
    "documented_source_record_without_machine_readable_run",
    "request_failure_not_no_result",
    "no_result_outcome_retained",
    "no_recorded_attempt",
    "unclassified_evidence_requires_review",
]

COVERAGE_CYCLE_NEXT_ACTIONS = [
    "reconcile_lineage_through_normal_adoption_workflow",
    "establish_machine_readable_run_provenance_and_review",
    "review_query_window_and_decide_successor_attempt",
    "review_query_window_and_attempt_history",
    "prepare_source_specific_plan_after_policy_check",
    "manual_evidence_review",
]

COVERAGE_CYCLE_TRIAGE_PHASES = [
    "phase_1_reconcile_existing_evidence",
    "phase_4_review_no_result_and_request_failures",
    "phase_4_plan_unperformed_gaps",
]

COVERAGE_CYCLE_PLANNING_STATES = ["review_required", "unplanned"]

#: A cycle plan never resolves a gap; unresolved evidence remains visibly
#: unresolved until normal adoption/provenance work changes the matrix.
COVERAGE_CYCLE_RESOLUTION_STATES = ["unresolved"]

_ID_PATTERN = r"^[a-z0-9][a-z0-9._-]*$"
_COMPOUND_ID_PATTERN = r"^compound_[a-z0-9_]+$"
_DATE_PATTERN = r"^\d{4}-\d{2}-\d{2}$"


def _count_map(keys: list[str]) -> dict:
    return {
        key: {"type": "integer", "required": True, "min": 0}
        for key in keys
    }


_BASELINE_SCHEMA = {
    "cell_count": {"type": "integer", "required": True, "min": 0},
    "covered": {"type": "integer", "required": True, "min": 0},
    "partial": {"type": "integer", "required": True, "min": 0},
    "reconciliation_required": {
        "type": "integer",
        "required": True,
        "min": 0,
    },
    "reinvestigation_needed": {
        "type": "integer",
        "required": True,
        "min": 0,
    },
    "unperformed": {"type": "integer", "required": True, "min": 0},
    "not_applicable": {"type": "integer", "required": True, "min": 0},
    "gap_cell_count": {"type": "integer", "required": True, "min": 0},
}

_SUMMARY_SCHEMA = {
    "disposition_counts": {
        "type": "dict",
        "required": True,
        "schema": _count_map(COVERAGE_CYCLE_DISPOSITIONS),
    },
    "planning_state_counts": {
        "type": "dict",
        "required": True,
        "schema": _count_map(COVERAGE_CYCLE_PLANNING_STATES),
    },
}

_DISPOSITION_SCHEMA = {
    "compound_id": {
        "type": "string",
        "required": True,
        "regex": _COMPOUND_ID_PATTERN,
    },
    "source_id": {
        "type": "string",
        "required": True,
        "regex": _ID_PATTERN,
    },
    "attribute_id": {
        "type": "string",
        "required": True,
        "regex": _ID_PATTERN,
    },
    "query_id": {
        "type": "string",
        "required": True,
        "regex": _ID_PATTERN,
    },
    "matrix_progress_state": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_GAP_PROGRESS_STATES,
    },
    "disposition": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_CYCLE_DISPOSITIONS,
    },
    "resolution": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_CYCLE_RESOLUTION_STATES,
    },
    "triage_phase": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_CYCLE_TRIAGE_PHASES,
    },
    "planning_state": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_CYCLE_PLANNING_STATES,
    },
    "reason_code": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_CYCLE_REASON_CODES,
    },
    "next_action": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_CYCLE_NEXT_ACTIONS,
    },
    "source_outcomes": {
        "type": "list",
        "required": True,
        "schema": {
            "type": "string",
            "allowed": COVERAGE_SOURCE_OUTCOMES,
        },
    },
    "adoption_states": {
        "type": "list",
        "required": True,
        "schema": {
            "type": "string",
            "allowed": COVERAGE_ADOPTION_STATES,
        },
    },
    "observation_units": {
        "type": "list",
        "required": True,
        "schema": {"type": "string", "empty": False},
    },
    "retention_states": {
        "type": "list",
        "required": True,
        "schema": {
            "type": "string",
            "allowed": COVERAGE_RETENTION_STATES,
        },
    },
    "evidence_refs": {
        "type": "list",
        "required": True,
        "schema": {"type": "string", "empty": False},
    },
}

COVERAGE_EXPANSION_CYCLE_SCHEMA = {
    "schema_id": {
        "type": "string",
        "required": True,
        "allowed": [COVERAGE_EXPANSION_CYCLE_SCHEMA_ID],
    },
    "schema_version": {
        "type": "string",
        "required": True,
        "allowed": [COVERAGE_EXPANSION_CYCLE_SCHEMA_VERSION],
    },
    "study_id": {"type": "string", "required": True, "empty": False},
    "cycle_id": {"type": "string", "required": True, "empty": False},
    "as_of_date": {
        "type": "string",
        "required": True,
        "regex": _DATE_PATTERN,
    },
    "matrix_ref": {"type": "string", "required": True, "empty": False},
    "query_registry_ref": {
        "type": "string",
        "required": True,
        "empty": False,
    },
    "taxonomy_ref": {"type": "string", "required": True, "empty": False},
    "source_design_ref": {
        "type": "string",
        "required": True,
        "empty": False,
    },
    "source_design_ids": {
        "type": "list",
        "required": True,
        "minlength": 1,
        "schema": {"type": "string", "empty": False},
    },
    "baseline": {
        "type": "dict",
        "required": True,
        "schema": _BASELINE_SCHEMA,
    },
    "summary": {
        "type": "dict",
        "required": True,
        "schema": _SUMMARY_SCHEMA,
    },
    "dispositions": {
        "type": "list",
        "required": True,
        "minlength": 1,
        "schema": {
            "type": "dict",
            "schema": _DISPOSITION_SCHEMA,
        },
    },
}