"""Contract and builder tests for the coverage-expansion cycle plan.

The plan is a derived disposition inventory over the topic × platform coverage
matrix for the next coverage-expansion cycle (issue #53).  The tests pin the
query-level gap coverage, the unresolved/no-result distinctions and the
deterministic regeneration.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from validation.cli import main
from validation.core import validate_document
from validation.coverage_expansion import (
    DEFAULT_CYCLE_ID,
    DEFAULT_CYCLE_PATH,
    build_coverage_expansion_cycle,
)
from validation.schema_registry import get_schema
from validation.schemas.coverage_expansion import (
    COVERAGE_CYCLE_DISPOSITIONS,
    COVERAGE_EXPANSION_CYCLE_SCHEMA_ID,
)
from validation.topic_coverage import DEFAULT_MATRIX_PATH

REPO_ROOT = Path(__file__).resolve().parents[2]
GAP_STATES = {
    "reconciliation_required",
    "reinvestigation_needed",
    "unperformed",
}


def _cycle() -> dict:
    return build_coverage_expansion_cycle(REPO_ROOT)


def _committed() -> dict:
    return json.loads(
        (REPO_ROOT / DEFAULT_CYCLE_PATH).read_text(encoding="utf-8")
    )


def _matrix() -> dict:
    return json.loads(
        (REPO_ROOT / DEFAULT_MATRIX_PATH).read_text(encoding="utf-8")
    )


def _cell_key(cell: dict) -> tuple[str, str, str, str]:
    return (
        cell["compound_id"],
        cell["source_id"],
        cell["attribute_id"],
        cell["query_id"],
    )


def _disposition_key(record: dict) -> tuple[str, str, str, str]:
    return (
        record["compound_id"],
        record["source_id"],
        record["attribute_id"],
        record["query_id"],
    )


def test_schema_id_is_stable():
    assert COVERAGE_EXPANSION_CYCLE_SCHEMA_ID == "coverage-expansion-cycle-v1"


def test_committed_cycle_and_rows_validate():
    cycle = _committed()
    assert cycle["schema_id"] == COVERAGE_EXPANSION_CYCLE_SCHEMA_ID
    result = validate_document(
        cycle, get_schema(COVERAGE_EXPANSION_CYCLE_SCHEMA_ID)
    )
    assert result.valid is True, result.errors

    assert cycle["study_id"] == "cannabinoid-raw-collection"
    assert cycle["cycle_id"] == DEFAULT_CYCLE_ID
    assert cycle["as_of_date"] == "2026-12-22"
    assert cycle["matrix_ref"] == DEFAULT_MATRIX_PATH
    assert cycle["source_design_ref"].endswith("metadata/query-design.json")
    assert cycle["source_design_ids"] == [
        "google-trends-general-series",
        "youtube-liquid-only-primary",
        "x-general-topic-target",
    ]


def test_builder_is_deterministic_and_matches_committed_snapshot():
    first = _cycle()
    second = _cycle()
    assert first == second
    assert _committed() == first


def test_baseline_matches_the_committed_matrix():
    cycle = _committed()
    matrix = _matrix()
    counts = Counter(cell["progress_state"] for cell in matrix["cells"])
    baseline = cycle["baseline"]
    assert baseline == {
        "cell_count": len(matrix["cells"]),
        "covered": counts["covered"],
        "partial": counts["partial"],
        "reconciliation_required": counts["reconciliation_required"],
        "reinvestigation_needed": counts["reinvestigation_needed"],
        "unperformed": counts["unperformed"],
        "not_applicable": counts.get("not_applicable", 0),
        "gap_cell_count": sum(counts[state] for state in GAP_STATES),
    }
    assert baseline["cell_count"] == 259
    assert baseline["covered"] == 125
    assert baseline["partial"] == 2
    assert baseline["reconciliation_required"] == 19
    assert baseline["reinvestigation_needed"] == 53
    assert baseline["unperformed"] == 60
    assert baseline["gap_cell_count"] == 132


def test_every_gap_and_reconciliation_cell_gets_one_disposition():
    matrix = _matrix()
    cycle = _committed()
    expected = {
        _cell_key(cell)
        for cell in matrix["cells"]
        if cell["progress_state"] in GAP_STATES
    }
    actual = [_disposition_key(row) for row in cycle["dispositions"]]
    assert len(actual) == len(set(actual)) == 132
    assert set(actual) == expected

    covered_or_partial = {
        _cell_key(cell)
        for cell in matrix["cells"]
        if cell["progress_state"] in {"covered", "partial"}
    }
    assert not (set(actual) & covered_or_partial)

    for row in cycle["dispositions"]:
        cell = next(
            cell
            for cell in matrix["cells"]
            if _cell_key(cell) == _disposition_key(row)
        )
        assert row["matrix_progress_state"] == cell["progress_state"]
        assert row["resolution"] == "unresolved"


def test_reconciliation_dispositions_keep_unresolved_evidence_visible():
    cycle = _committed()
    rows = [
        row
        for row in cycle["dispositions"]
        if row["matrix_progress_state"] == "reconciliation_required"
    ]
    assert len(rows) == 19
    assert Counter(row["disposition"] for row in rows) == {
        "candidate_evidence_unresolved": 10,
        "source_record_unverified": 7,
        "request_failure_unresolved": 2,
    }
    for row in rows:
        assert row["resolution"] == "unresolved"
        assert row["planning_state"] == "review_required"
        assert row["triage_phase"] == "phase_1_reconcile_existing_evidence"
        assert row["matrix_progress_state"] not in {"covered", "partial"}

    by_disposition = {}
    for row in rows:
        by_disposition.setdefault(row["disposition"], []).append(row)

    for row in by_disposition["candidate_evidence_unresolved"]:
        assert row["adoption_states"] == ["raw_only_legacy"]
        assert row["reason_code"] == "legacy_run_requires_lineage_reconciliation"
        assert row["next_action"] == (
            "reconcile_lineage_through_normal_adoption_workflow"
        )
        assert row["retention_states"] == ["git_tracked"]

    for row in by_disposition["source_record_unverified"]:
        assert row["adoption_states"] == ["source_recorded_unverified"]
        assert row["source_outcomes"] == ["unknown"]
        assert row["reason_code"] == (
            "documented_source_record_without_machine_readable_run"
        )

    for row in by_disposition["request_failure_unresolved"]:
        assert row["source_outcomes"] == ["HTTP_429"]
        assert row["adoption_states"] == ["not_adopted"]
        assert row["reason_code"] == "request_failure_not_no_result"
        # A request failure is not a retry authorization.
        assert row["next_action"] == (
            "review_query_window_and_decide_successor_attempt"
        )


def test_no_outcome_is_converted_to_observed_zero():
    cycle = _committed()
    all_outcomes = {
        outcome
        for row in cycle["dispositions"]
        for outcome in row["source_outcomes"]
    }
    assert "observed_zero" not in all_outcomes
    assert {"NO_DATA", "NO_VIDEOS", "HTTP_429"} <= all_outcomes

    reinvestigation = [
        row
        for row in cycle["dispositions"]
        if row["matrix_progress_state"] == "reinvestigation_needed"
    ]
    assert len(reinvestigation) == 53
    assert Counter(
        outcome
        for row in reinvestigation
        for outcome in row["source_outcomes"]
    ) == {"NO_DATA": 46, "NO_VIDEOS": 7}
    for row in reinvestigation:
        assert row["disposition"] == "no_result_review_required"
        assert row["resolution"] == "unresolved"
        assert row["planning_state"] == "review_required"
        assert row["reason_code"] == "no_result_outcome_retained"
        assert row["triage_phase"] == (
            "phase_4_review_no_result_and_request_failures"
        )
        assert "observed_zero" not in row["source_outcomes"]


def test_unperformed_cells_are_documented_but_remain_unplanned():
    cycle = _committed()
    rows = [
        row
        for row in cycle["dispositions"]
        if row["matrix_progress_state"] == "unperformed"
    ]
    assert len(rows) == 60
    for row in rows:
        assert row["disposition"] == "unperformed_in_scope"
        assert row["resolution"] == "unresolved"
        assert row["triage_phase"] == "phase_4_plan_unperformed_gaps"
        assert row["planning_state"] == "unplanned"
        assert row["reason_code"] == "no_recorded_attempt"
        assert row["next_action"] == (
            "prepare_source_specific_plan_after_policy_check"
        )
        assert row["source_outcomes"] == []
        assert row["adoption_states"] == []
        assert row["observation_units"] == []
        assert row["retention_states"] == []
        assert row["evidence_refs"]

    assert Counter(row["source_id"] for row in rows) == {
        "x": 58,
        "google-trends": 2,
    }
    assert len({row["compound_id"] for row in rows if row["source_id"] == "x"}) == 56


def test_summary_counts_match_the_dispositions():
    cycle = _committed()
    dispositions = Counter(
        row["disposition"] for row in cycle["dispositions"]
    )
    planning = Counter(
        row["planning_state"] for row in cycle["dispositions"]
    )
    assert cycle["summary"]["disposition_counts"] == {
        key: dispositions.get(key, 0) for key in COVERAGE_CYCLE_DISPOSITIONS
    }
    assert cycle["summary"]["planning_state_counts"] == {
        "review_required": planning["review_required"],
        "unplanned": planning["unplanned"],
    }
    assert cycle["summary"]["planning_state_counts"] == {
        "review_required": 72,
        "unplanned": 60,
    }


def test_plan_retains_source_native_units_and_evidence_refs_only():
    cycle = _committed()
    forbidden = (
        "payload.json",
        "comparison.json",
        "records_",
        "records.json",
        ".csv",
    )
    units = set()
    refs = set()
    for row in cycle["dispositions"]:
        assert row["evidence_refs"]
        for ref in row["evidence_refs"]:
            assert "\n" not in ref
            assert not any(token in ref for token in forbidden), ref
            base = ref.split("#", 1)[0]
            assert (REPO_ROOT / base).is_file(), ref
            refs.add(ref)
        units.update(row["observation_units"])
    assert "weekly-relative-index" in units
    assert "videos" in units
    assert any(ref.endswith("/run_metadata.json") for ref in refs)


def test_schema_rejects_invalid_promotion_or_unknown_fields():
    cycle = _committed()
    schema = get_schema(COVERAGE_EXPANSION_CYCLE_SCHEMA_ID)

    unknown = json.loads(json.dumps(cycle))
    unknown["publication_approval"] = True
    assert validate_document(unknown, schema).valid is False

    promoted = json.loads(json.dumps(cycle))
    promoted["dispositions"][0]["resolution"] = "adopted"
    assert validate_document(promoted, schema).valid is False

    bad_state = json.loads(json.dumps(cycle))
    bad_state["dispositions"][0]["matrix_progress_state"] = "covered"
    assert validate_document(bad_state, schema).valid is False

    bad_outcome = json.loads(json.dumps(cycle))
    bad_outcome["dispositions"][0]["source_outcomes"] = [
        "not_a_source_outcome"
    ]
    assert validate_document(bad_outcome, schema).valid is False


def test_builder_rejects_an_unsupported_study_id():
    with pytest.raises(ValueError, match="supports only"):
        build_coverage_expansion_cycle(REPO_ROOT, study_id="another-study")


def test_cli_regenerates_the_committed_snapshot(tmp_path):
    snapshot_path = REPO_ROOT / DEFAULT_CYCLE_PATH
    output = tmp_path / "coverage-expansion-cycle.json"
    exit_code = main(
        [
            "build-coverage-expansion-cycle",
            "--repo-root",
            str(REPO_ROOT),
            "--output",
            str(output),
        ]
    )
    assert exit_code == 0
    assert output.read_text(encoding="utf-8") == snapshot_path.read_text(
        encoding="utf-8"
    )
