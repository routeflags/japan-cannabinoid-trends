"""Contract tests for the topic × platform coverage schemas."""

from __future__ import annotations

from validation.core import validate_document
from validation.schema_registry import get_schema
from validation.schemas.topic_coverage import (
    TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID,
    TOPIC_PLATFORM_COVERAGE_SCHEMA_ID,
)

AS_OF = "2026-12-21"


def test_registered_schema_ids_are_stable():
    assert TOPIC_PLATFORM_COVERAGE_SCHEMA_ID == "topic-platform-coverage-v1"
    assert (
        TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID
        == "topic-platform-coverage-matrix-v1"
    )


def _attempt(**overrides):
    attempt = {
        "source_study_id": "cannabinoid-raw-collection",
        "run_id": "20261205T075500Z-google-trends-cannabinoid-raw-collection",
        "source_outcome": "NO_DATA",
        "adoption_state": "not_adopted",
        "source_status_raw": "NO_DATA",
        "study_relation": "current_study",
        "design_match": "matches",
        "window_id": "2025-11-30_2026-11-29",
        "observation_unit": "weekly-relative-index",
        "retention_state": "git_untracked",
        "evidence_ref": "datasets/cannabinoid-raw-collection/methodology.md#L286",
    }
    attempt.update(overrides)
    return attempt


def _cell(**overrides):
    cell = {
        "compound_id": "compound_thc",
        "source_id": "google-trends",
        "attribute_id": "google-trends-12m",
        "design_state": "in_scope",
        "progress_state": "reinvestigation_needed",
        "query_id": "thc-general-ja",
        "attempts": [_attempt()],
        "evidence_refs": ["datasets/cannabinoid-raw-collection/README.md#L233"],
    }
    cell.update(overrides)
    return cell


def _matrix(cells=None):
    return {
        "schema_id": TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID,
        "schema_version": "1.0.0",
        "study_id": "cannabinoid-raw-collection",
        "as_of_date": AS_OF,
        "query_registry_ref": "metadata/queries/query-registry.json",
        "taxonomy_ref": "metadata/taxonomy/compound-taxonomy.skos.jsonld",
        "source_design_refs": [
            {
                "source_id": "google-trends",
                "ref": "datasets/cannabinoid-raw-collection/metadata/query-design.json",
            }
        ],
        "cells": [_cell()] if cells is None else cells,
    }


def test_coverage_cell_and_matrix_validate():
    cell = _cell()
    cell_result = validate_document(
        cell, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID)
    )
    assert cell_result.valid is True, cell_result.errors

    matrix = _matrix([cell])
    matrix_result = validate_document(
        matrix, get_schema(TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID)
    )
    assert matrix_result.valid is True, matrix_result.errors


def test_no_data_keeps_source_outcome_and_reinvestigation_state_separate():
    cell = _cell(
        progress_state="reinvestigation_needed",
        attempts=[_attempt(source_outcome="NO_DATA", source_status_raw="NO_DATA")],
    )
    result = validate_document(cell, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID))
    assert result.valid is True, result.errors
    assert cell["progress_state"] == "reinvestigation_needed"
    assert cell["attempts"][0]["source_outcome"] == "NO_DATA"
    assert cell["attempts"][0]["adoption_state"] == "not_adopted"

    no_videos = _cell(
        source_id="youtube",
        attribute_id="youtube-product-liquid",
        query_id="thc-liquid-ja",
        progress_state="reinvestigation_needed",
        attempts=[
            _attempt(
                source_outcome="NO_VIDEOS",
                source_status_raw="NO_VIDEOS",
                evidence_ref="metadata/plans/youtube/20261205-batch.json",
            )
        ],
    )
    result = validate_document(no_videos, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID))
    assert result.valid is True, result.errors


def test_raw_only_cross_study_evidence_requires_reconciliation():
    attempt = _attempt(
        source_study_id="cannabinoid-multi-trends",
        run_id="20261002T063821Z-google-trends-cbd",
        source_outcome="observed_nonzero",
        adoption_state="raw_only_legacy",
        source_status_raw="legacy raw series",
        study_relation="cross_study_candidate",
        design_match="unknown",
        window_id=None,
        observation_unit="weekly-relative-index",
        retention_state="not_repository_retained",
        evidence_ref="docs/audits/g5-legacy-runs.json#L84",
    )
    cell = _cell(
        query_id="cbd-general-ja",
        progress_state="reconciliation_required",
        attempts=[attempt],
    )
    result = validate_document(cell, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID))
    assert result.valid is True, result.errors
    assert cell["attempts"][0]["adoption_state"] == "raw_only_legacy"
    assert cell["progress_state"] == "reconciliation_required"


def test_source_side_record_can_be_unverified_without_a_run_id():
    attempt = _attempt(
        source_study_id="cannabinoid-raw-collection",
        run_id=None,
        source_outcome="unknown",
        adoption_state="source_recorded_unverified",
        source_status_raw="X source-side record",
        study_relation="current_study",
        design_match="unknown",
        window_id=None,
        observation_unit=None,
        retention_state="not_repository_retained",
        evidence_ref="datasets/cannabinoid-raw-collection/README.md#L288",
    )
    cell = _cell(
        source_id="x",
        attribute_id="x-compound-general",
        query_id="cbd-general-ja",
        progress_state="reconciliation_required",
        attempts=[attempt],
    )
    result = validate_document(cell, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID))
    assert result.valid is True, result.errors
    assert cell["attempts"][0]["run_id"] is None


def test_unperformed_in_scope_cell_can_have_no_attempts():
    cell = _cell(
        source_id="x",
        attribute_id="x-compound-general",
        progress_state="unperformed",
        query_id="thc-general-ja",
        attempts=[],
        evidence_refs=["datasets/cannabinoid-raw-collection/methodology.md#L502"],
    )
    result = validate_document(cell, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID))
    assert result.valid is True, result.errors


def test_not_designed_cell_is_distinct_from_unperformed():
    cell = _cell(
        source_id="instagram",
        attribute_id="instagram-search",
        design_state="not_designed",
        progress_state="not_applicable",
        query_id=None,
        attempts=[],
        evidence_refs=["datasets/cannabinoid-raw-collection/README.md#L206"],
    )
    result = validate_document(cell, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID))
    assert result.valid is True, result.errors


def test_invalid_status_and_unknown_fields_are_rejected():
    invalid_status = _cell(progress_state="observed_zero")
    result = validate_document(
        invalid_status, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID)
    )
    assert result.valid is False

    unknown_field = _cell(unreviewed_payload="not allowed")
    result = validate_document(
        unknown_field, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID)
    )
    assert result.valid is False


def test_matrix_requires_its_schema_identity_and_version():
    matrix = _matrix()
    matrix["schema_id"] = "coverage-manifest-v1"
    result = validate_document(
        matrix, get_schema(TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID)
    )
    assert result.valid is False
