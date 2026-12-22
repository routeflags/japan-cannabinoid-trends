"""Local SQLite task-status management layer.

See ``docs/specs/task-management.md`` and
``docs/plan/20261016-task-management-sqlite-design.md``.  The layer is a
local work-management facade, not a research-data source of truth: Markdown
task/issue documents stay canonical and the SQLite index stores references,
statuses, timestamps, short enums and hashes only.
"""

from task_management.errors import (
    InputRejected,
    InvariantViolation,
    MigrationError,
    SchemaValidationError,
    TaskManagerError,
    TaskNotFound,
    TransitionRejected,
)
from task_management.facade import DEFAULT_DB_PATH, DEFAULT_WORK_TYPE, TaskManager

__all__ = [
    "DEFAULT_DB_PATH",
    "DEFAULT_WORK_TYPE",
    "InputRejected",
    "InvariantViolation",
    "MigrationError",
    "SchemaValidationError",
    "TaskManager",
    "TaskManagerError",
    "TaskNotFound",
    "TransitionRejected",
]
