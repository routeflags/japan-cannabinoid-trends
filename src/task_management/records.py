"""Structural validation and input-safety guards for task index records.

Responsibilities
----------------
1. **Structural** — call the registered Cerberus schema through
   ``validation.core.validate_document`` (the only Cerberus entry point).
2. **Safety** — reject secret-like values, multi-line prose/body text,
   control characters and over-long strings before any database write.

Domain transition / gate rules are deliberately *not* here: they live in
``task_management.domain`` and are evaluated separately from Cerberus.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import PurePosixPath
from typing import Any

from validation.core import validate_document
from validation.reporting import normalize_cerberus_errors
from validation.schema_registry import get_schema, get_schema_version

from task_management.errors import (
    InputRejected,
    SchemaValidationError,
)

MAX_TEXT_LENGTH = 512

_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "private_key",
        re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    ),
    (
        "bearer_token",
        re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    ),
    (
        "github_token",
        re.compile(
            r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"
        ),
    ),
    (
        "openai_key",
        re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    ),
    (
        "slack_token",
        re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    ),
    (
        "aws_access_key",
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ),
    (
        "google_api_key",
        re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    ),
    (
        "credential_assignment",
        re.compile(
            r"(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token|"
            r"auth[_-]?token|token)\s*[:=]\s*\S+"
        ),
    ),
    (
        "url_credentials",
        re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@"),
    ),
)


def validate_record(
    document: Any, schema_id: str
) -> tuple[bool, list[dict]]:
    """Run Cerberus structural validation via the registered schema.

    Returns ``(valid, issues)`` where ``issues`` are normalized Issue dicts
    (stable codes and fixed messages, never raw Cerberus interpolation).
    """

    schema = get_schema(schema_id)  # unknown ID -> ValueError (exit 2)
    version = get_schema_version(schema_id)
    result = validate_document(document, schema)
    issues = [
        issue.to_dict()
        for issue in normalize_cerberus_errors(
            result.errors, schema_version=version
        )
    ]
    return result.valid, issues


def ensure_structural(document: Any, schema_id: str) -> None:
    valid, issues = validate_record(document, schema_id)
    if not valid:
        raise SchemaValidationError(schema_id, issues)


def _check_text(field: str, value: str) -> None:
    if len(value) > MAX_TEXT_LENGTH:
        raise InputRejected(
            f"{field}: text exceeds {MAX_TEXT_LENGTH} characters "
            "(task/issue prose belongs in Markdown, not the index)"
        )
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise InputRejected(
            f"{field}: control characters/newlines are not allowed "
            "(task/issue prose belongs in Markdown, not the index)"
        )
    for label, pattern in _SECRET_PATTERNS:
        if pattern.search(value):
            # Never echo the offending value.
            raise InputRejected(
                f"{field}: secret-like value rejected ({label})"
            )


def ensure_input_safety(record: Any) -> None:
    """Reject secrets, body text, control characters and over-long values.

    Applies to every string in the record; records are flat because the index
    stores only short references/enums/hashes/timestamps.
    """

    if not isinstance(record, dict):
        raise InputRejected("record must be a mapping")
    for field, value in record.items():
        if isinstance(value, str):
            _check_text(str(field), value)
        elif isinstance(value, (bytes, bytearray)):
            raise InputRejected(f"{field}: binary content is not stored in the index")
        elif isinstance(value, (dict, list, tuple, set)):
            raise InputRejected(
                f"{field}: nested content is not stored in the index"
            )


def ensure_record(record: dict, schema_id: str) -> None:
    """Structural Cerberus validation then the safety guard (separate steps).

    Structure is checked first so schema errors report stable structural
    failure codes; secret-like free values are then rejected by the safety
    guard without echoing the value.
    """

    ensure_structural(record, schema_id)
    ensure_input_safety(record)


def derive_task_id(task_doc_path: str) -> str:
    """Derive the local task ID from the task document file stem.

    The design's example pairs ``task_20261016_0001`` with
    ``.agents/task-manager/tasks/task_20261016_0001.md``; the stem makes the
    mapping deterministic and reproducible without a clock-dependent counter.
    """

    if not isinstance(task_doc_path, str):
        raise InputRejected("task_doc_path must be a string")
    stem = PurePosixPath(task_doc_path).stem
    if not stem:
        raise InputRejected("task_doc_path has no file stem for task_id")
    return stem


def derive_record_id(prefix: str, *parts: str) -> str:
    """Deterministic short record ID derived from the unique key parts."""

    for part in parts:
        if not isinstance(part, str):
            raise InputRejected("record key parts must be strings")
    joined = "\x1f".join(parts)
    digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:24]
    return f"{prefix}_{digest}"
