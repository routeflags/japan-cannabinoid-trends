"""Task-management exceptions (local workflow index).

Kept separate so callers can distinguish structural input rejection
(``SchemaValidationError`` / ``InputRejected``) from domain/state-transition
rejection (``TransitionRejected``), as required by the plan's separation of
Cerberus structural validation from workflow invariants.
"""

from __future__ import annotations


class TaskManagerError(Exception):
    """Base class for every task-management facade error."""


class MigrationError(TaskManagerError):
    """Migration file missing, checksum mismatch or uninitialized schema."""


class TaskNotFound(TaskManagerError):
    """The requested task or referenced record does not exist."""


class InputRejected(TaskManagerError):
    """Input failed a safety guard (secret-like value, body text, bad path)."""


class SchemaValidationError(InputRejected):
    """Cerberus structural validation rejected an index record.

    The stored ``issues`` are normalized Issue dicts from
    ``validation.reporting.normalize_cerberus_errors``; they do not echo the
    offending input values.
    """

    def __init__(self, schema_id: str, issues: list[dict]):
        self.schema_id = schema_id
        self.issues = issues
        fields = ", ".join(
            sorted({str(issue.get("path") or "/") for issue in issues})
        )
        super().__init__(
            f"structural validation failed for {schema_id}: {fields or 'document'}"
        )


class TransitionRejected(TaskManagerError):
    """A domain transition, gate, claim or invariant rejected the operation."""


#: Backwards-friendly alias used by callers thinking in terms of invariants.
InvariantViolation = TransitionRejected
