"""Cerberus contracts for the topic × source coverage matrix.

The matrix is a derived status inventory, not raw evidence and not a task
manager record.  Each cell describes one study/topic/source attribute; every
run or legacy/source-side record remains separately referenced in ``attempts``.

The schema is structural only.  Cross-field rules (for example, an
``unperformed`` cell having no attempts, or a ``reinvestigation_needed`` cell
having a NO_DATA/NO_VIDEOS attempt) belong to a future coverage evaluator.
"""

from __future__ import annotations

__all__ = [
    "TOPIC_PLATFORM_COVERAGE_SCHEMA_ID",
    "TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID",
    "TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_VERSION",
    "TOPIC_PLATFORM_COVERAGE_CELL_SCHEMA",
    "TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA",
    "COVERAGE_DESIGN_STATES",
    "COVERAGE_PROGRESS_STATES",
    "COVERAGE_SOURCE_OUTCOMES",
    "COVERAGE_ADOPTION_STATES",
    "COVERAGE_STUDY_RELATIONS",
    "COVERAGE_DESIGN_MATCHES",
    "COVERAGE_RETENTION_STATES",
]

TOPIC_PLATFORM_COVERAGE_SCHEMA_ID = "topic-platform-coverage-v1"
TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID = "topic-platform-coverage-matrix-v1"
TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_VERSION = "1.0.0"

COVERAGE_DESIGN_STATES = ["in_scope", "out_of_scope", "not_designed"]
COVERAGE_PROGRESS_STATES = [
    "covered",
    "partial",
    "reinvestigation_needed",
    "unperformed",
    "reconciliation_required",
    "not_applicable",
]
COVERAGE_SOURCE_OUTCOMES = [
    "observed_nonzero",
    "observed_zero",
    "NO_DATA",
    "NO_VIDEOS",
    "HTTP_429",
    "collection_failed",
    "unknown",
]
COVERAGE_ADOPTION_STATES = [
    "adopted",
    "adopted_partial",
    "not_adopted",
    "source_recorded_unverified",
    "raw_only_legacy",
    "not_assessed",
]
COVERAGE_STUDY_RELATIONS = ["current_study", "cross_study_candidate"]
COVERAGE_DESIGN_MATCHES = ["matches", "different_design", "unknown"]
COVERAGE_RETENTION_STATES = [
    "git_tracked",
    "git_untracked",
    "local_only_present",
    "not_repository_retained",
    "unknown",
    "not_applicable",
]

_ID_PATTERN = r"^[a-z0-9][a-z0-9._-]*$"
_COMPOUND_ID_PATTERN = r"^compound_[a-z0-9_]+$"
_DATE_PATTERN = r"^\d{4}-\d{2}-\d{2}$"

_COVERAGE_ATTEMPT_SCHEMA = {
    "source_study_id": {
        "type": "string",
        "required": True,
        "empty": False,
    },
    "run_id": {
        "type": "string",
        "required": True,
        "nullable": True,
        "empty": False,
    },
    "source_outcome": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_SOURCE_OUTCOMES,
    },
    "adoption_state": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_ADOPTION_STATES,
    },
    "source_status_raw": {
        "type": "string",
        "required": True,
        "nullable": True,
        "empty": False,
    },
    "study_relation": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_STUDY_RELATIONS,
    },
    "design_match": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_DESIGN_MATCHES,
    },
    "window_id": {
        "type": "string",
        "required": True,
        "nullable": True,
        "empty": False,
    },
    "observation_unit": {
        "type": "string",
        "required": True,
        "nullable": True,
        "empty": False,
    },
    "retention_state": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_RETENTION_STATES,
    },
    "evidence_ref": {
        "type": "string",
        "required": True,
        "empty": False,
    },
}

TOPIC_PLATFORM_COVERAGE_CELL_SCHEMA = {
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
    "design_state": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_DESIGN_STATES,
    },
    "progress_state": {
        "type": "string",
        "required": True,
        "allowed": COVERAGE_PROGRESS_STATES,
    },
    "query_id": {
        "type": "string",
        "required": True,
        "nullable": True,
        "regex": _ID_PATTERN,
    },
    "attempts": {
        "type": "list",
        "required": True,
        "schema": {
            "type": "dict",
            "schema": _COVERAGE_ATTEMPT_SCHEMA,
        },
    },
    "evidence_refs": {
        "type": "list",
        "required": True,
        "schema": {
            "type": "string",
            "empty": False,
        },
    },
}

_SOURCE_DESIGN_REF_SCHEMA = {
    "source_id": {
        "type": "string",
        "required": True,
        "regex": _ID_PATTERN,
    },
    "ref": {
        "type": "string",
        "required": True,
        "empty": False,
    },
}

TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA = {
    "schema_id": {
        "type": "string",
        "required": True,
        "allowed": [TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID],
    },
    "schema_version": {
        "type": "string",
        "required": True,
        "allowed": [TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_VERSION],
    },
    "study_id": {
        "type": "string",
        "required": True,
        "empty": False,
    },
    "as_of_date": {
        "type": "string",
        "required": True,
        "regex": _DATE_PATTERN,
    },
    "query_registry_ref": {
        "type": "string",
        "required": True,
        "empty": False,
    },
    "taxonomy_ref": {
        "type": "string",
        "required": True,
        "empty": False,
    },
    "source_design_refs": {
        "type": "list",
        "required": True,
        "schema": {
            "type": "dict",
            "schema": _SOURCE_DESIGN_REF_SCHEMA,
        },
    },
    "cells": {
        "type": "list",
        "required": True,
        "minlength": 1,
        "schema": {
            "type": "dict",
            "schema": TOPIC_PLATFORM_COVERAGE_CELL_SCHEMA,
        },
    },
}
