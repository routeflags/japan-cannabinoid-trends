"""Deterministic builder for the next topic × source coverage-expansion cycle.

The cycle plan is a derived disposition inventory over the committed topic ×
platform coverage matrix.  It reads the same committed metadata as the matrix
builder only and never opens raw payload, result or timeseries contents.

Every matrix cell in a reconciliation or gap state receives exactly one
disposition entry.  The entry preserves the cell's original progress state,
source outcomes, adoption states, units, retention states and evidence
references.  It never promotes unresolved evidence to adopted coverage and
never converts ``NO_DATA``, ``NO_VIDEOS``, ``HTTP_429`` or an unperformed query
to ``observed_zero``; collecting or publishing remains a separate action.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from validation.core import validate_document
from validation.reporting import dump_json
from validation.schema_registry import get_schema
from validation.schemas.coverage_expansion import (
    COVERAGE_CYCLE_DISPOSITIONS,
    COVERAGE_CYCLE_PLANNING_STATES,
    COVERAGE_EXPANSION_CYCLE_SCHEMA_ID,
    COVERAGE_EXPANSION_CYCLE_SCHEMA_VERSION,
    COVERAGE_GAP_PROGRESS_STATES,
)
from validation.topic_coverage import (
    DEFAULT_AS_OF_DATE,
    DEFAULT_MATRIX_PATH,
    QUERY_DESIGN_REF,
    QUERY_REGISTRY_REF,
    STUDY_ID,
    TAXONOMY_REF,
    build_topic_platform_coverage_matrix,
    load_coverage_source_designs,
)

__all__ = [
    "DEFAULT_CYCLE_ID",
    "DEFAULT_CYCLE_PATH",
    "build_coverage_expansion_cycle",
    "write_coverage_expansion_cycle",
]

DEFAULT_CYCLE_ID = "20261222-next-coverage-expansion"
DEFAULT_CYCLE_PATH = (
    f"datasets/{STUDY_ID}/metadata/plans/"
    "coverage-expansion-cycle-20261222.json"
)

_BASELINE_KEYS = (
    "covered",
    "partial",
    "reconciliation_required",
    "reinvestigation_needed",
    "unperformed",
    "not_applicable",
)
_NO_RESULT_OUTCOMES = {"NO_DATA", "NO_VIDEOS"}
_REQUEST_FAILURE_OUTCOMES = {"HTTP_429", "collection_failed"}


def _sorted_unique(values) -> list[str]:
    return sorted({value for value in values if value})


def _classify(cell: dict) -> tuple[str, str, str, str, str]:
    """Return (disposition, triage_phase, planning_state, reason, next)."""

    state = cell["progress_state"]
    attempts = cell["attempts"]
    outcomes = {attempt["source_outcome"] for attempt in attempts}
    adoptions = {attempt["adoption_state"] for attempt in attempts}

    if state == "unperformed":
        return (
            "unperformed_in_scope",
            "phase_4_plan_unperformed_gaps",
            "unplanned",
            "no_recorded_attempt",
            "prepare_source_specific_plan_after_policy_check",
        )

    if state == "reinvestigation_needed":
        if outcomes & _NO_RESULT_OUTCOMES:
            return (
                "no_result_review_required",
                "phase_4_review_no_result_and_request_failures",
                "review_required",
                "no_result_outcome_retained",
                "review_query_window_and_attempt_history",
            )
        if outcomes & _REQUEST_FAILURE_OUTCOMES:
            return (
                "request_failure_unresolved",
                "phase_4_review_no_result_and_request_failures",
                "review_required",
                "request_failure_not_no_result",
                "review_query_window_and_decide_successor_attempt",
            )
        return (
            "unresolved_requires_review",
            "phase_4_review_no_result_and_request_failures",
            "review_required",
            "unclassified_evidence_requires_review",
            "manual_evidence_review",
        )

    if state == "reconciliation_required":
        if "source_recorded_unverified" in adoptions:
            return (
                "source_record_unverified",
                "phase_1_reconcile_existing_evidence",
                "review_required",
                "documented_source_record_without_machine_readable_run",
                "establish_machine_readable_run_provenance_and_review",
            )
        if "raw_only_legacy" in adoptions:
            return (
                "candidate_evidence_unresolved",
                "phase_1_reconcile_existing_evidence",
                "review_required",
                "legacy_run_requires_lineage_reconciliation",
                "reconcile_lineage_through_normal_adoption_workflow",
            )
        if outcomes & _REQUEST_FAILURE_OUTCOMES:
            return (
                "request_failure_unresolved",
                "phase_1_reconcile_existing_evidence",
                "review_required",
                "request_failure_not_no_result",
                "review_query_window_and_decide_successor_attempt",
            )
        return (
            "unresolved_requires_review",
            "phase_1_reconcile_existing_evidence",
            "review_required",
            "unclassified_evidence_requires_review",
            "manual_evidence_review",
        )

    raise ValueError(
        f"coverage cycle cannot classify progress_state: {state!r}"
    )


def _disposition_record(cell: dict) -> dict:
    attempts = cell["attempts"]
    (
        disposition,
        triage_phase,
        planning_state,
        reason_code,
        next_action,
    ) = _classify(cell)
    return {
        "compound_id": cell["compound_id"],
        "source_id": cell["source_id"],
        "attribute_id": cell["attribute_id"],
        "query_id": cell["query_id"],
        "matrix_progress_state": cell["progress_state"],
        "disposition": disposition,
        "resolution": "unresolved",
        "triage_phase": triage_phase,
        "planning_state": planning_state,
        "reason_code": reason_code,
        "next_action": next_action,
        "source_outcomes": _sorted_unique(
            attempt["source_outcome"] for attempt in attempts
        ),
        "adoption_states": _sorted_unique(
            attempt["adoption_state"] for attempt in attempts
        ),
        "observation_units": _sorted_unique(
            attempt["observation_unit"] for attempt in attempts
        ),
        "retention_states": _sorted_unique(
            attempt["retention_state"] for attempt in attempts
        ),
        "evidence_refs": _sorted_unique(
            list(cell["evidence_refs"])
            + [attempt["evidence_ref"] for attempt in attempts]
        ),
    }


def build_coverage_expansion_cycle(
    repo_root: str | Path = ".",
    *,
    study_id: str = STUDY_ID,
    cycle_id: str = DEFAULT_CYCLE_ID,
    as_of_date: str = DEFAULT_AS_OF_DATE,
) -> dict:
    """Build the deterministic coverage-expansion cycle disposition plan."""

    if study_id != STUDY_ID:
        raise ValueError(
            f"coverage cycle builder currently supports only {STUDY_ID!r}"
        )
    if not isinstance(cycle_id, str) or not cycle_id:
        raise ValueError("cycle_id must be a non-empty string")

    repo_root = Path(repo_root)
    matrix = build_topic_platform_coverage_matrix(
        repo_root, study_id=study_id, as_of_date=as_of_date
    )
    query_design = json.loads(
        (repo_root / QUERY_DESIGN_REF).read_text(encoding="utf-8")
    )
    active_designs = [
        design
        for design in load_coverage_source_designs(query_design)
        if design["status"] == "active"
    ]

    progress_counts = Counter(
        cell["progress_state"] for cell in matrix["cells"]
    )
    baseline = {"cell_count": len(matrix["cells"])}
    for key in _BASELINE_KEYS:
        baseline[key] = progress_counts.get(key, 0)
    baseline["gap_cell_count"] = sum(
        progress_counts.get(state, 0)
        for state in COVERAGE_GAP_PROGRESS_STATES
    )

    allowed_states = set(_BASELINE_KEYS) | set(COVERAGE_GAP_PROGRESS_STATES)
    dispositions: list[dict] = []
    for cell in matrix["cells"]:
        state = cell["progress_state"]
        if state not in allowed_states:
            raise ValueError(
                f"matrix cell has unknown progress_state: {state!r}"
            )
        if state not in COVERAGE_GAP_PROGRESS_STATES:
            continue
        dispositions.append(_disposition_record(cell))

    disposition_counts = Counter(
        record["disposition"] for record in dispositions
    )
    planning_counts = Counter(
        record["planning_state"] for record in dispositions
    )
    summary = {
        "disposition_counts": {
            key: disposition_counts.get(key, 0)
            for key in COVERAGE_CYCLE_DISPOSITIONS
        },
        "planning_state_counts": {
            key: planning_counts.get(key, 0)
            for key in COVERAGE_CYCLE_PLANNING_STATES
        },
    }

    cycle = {
        "schema_id": COVERAGE_EXPANSION_CYCLE_SCHEMA_ID,
        "schema_version": COVERAGE_EXPANSION_CYCLE_SCHEMA_VERSION,
        "study_id": study_id,
        "cycle_id": cycle_id,
        "as_of_date": as_of_date,
        "matrix_ref": DEFAULT_MATRIX_PATH,
        "query_registry_ref": QUERY_REGISTRY_REF,
        "taxonomy_ref": TAXONOMY_REF,
        "source_design_ref": QUERY_DESIGN_REF,
        "source_design_ids": [
            design["design_id"] for design in active_designs
        ],
        "baseline": baseline,
        "summary": summary,
        "dispositions": dispositions,
    }
    result = validate_document(
        cycle, get_schema(COVERAGE_EXPANSION_CYCLE_SCHEMA_ID)
    )
    if not result.valid:
        raise ValueError(
            "coverage expansion cycle failed schema validation: "
            f"{result.errors}"
        )
    return cycle


def write_coverage_expansion_cycle(
    repo_root: str | Path = ".",
    *,
    output: str | Path = DEFAULT_CYCLE_PATH,
    study_id: str = STUDY_ID,
    cycle_id: str = DEFAULT_CYCLE_ID,
    as_of_date: str = DEFAULT_AS_OF_DATE,
) -> Path:
    """Build and write the deterministic cycle plan; returns its path."""

    repo_root = Path(repo_root)
    cycle = build_coverage_expansion_cycle(
        repo_root,
        study_id=study_id,
        cycle_id=cycle_id,
        as_of_date=as_of_date,
    )
    target = Path(output)
    if not target.is_absolute():
        target = repo_root / target
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dump_json(cycle), encoding="utf-8")
    return target
