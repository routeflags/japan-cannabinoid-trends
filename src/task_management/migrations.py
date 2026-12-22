"""Reproducible SQL migrations for the local task-management SQLite index.

Migrations are tracked SQL files under ``src/task_management/migrations/``
(plan §7.2).  ``apply_migrations`` never edits an applied migration: it
records each file's SHA-256 in ``schema_migrations`` and refuses to run when
the recorded checksum differs from the file on disk (plan Step 2).

The facade never repairs a suspicious database; corruption is reported by
``task_management.audit`` for owner review (plan §3.4).
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from task_management.errors import MigrationError

MIGRATIONS_DIR = Path(__file__).with_name("migrations")
_MIGRATION_FILE = re.compile(r"^(\d{4})_([A-Za-z0-9_-]+)\.sql$")


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    path: Path
    sql: str
    checksum: str
    foreign_keys_off: bool = False


def _read_migration(path: Path, version: int, name: str) -> Migration:
    try:
        data = path.read_bytes()
    except OSError as error:
        raise MigrationError(f"cannot read migration {path}: {error}") from None
    try:
        sql = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise MigrationError(f"migration {path} is not UTF-8: {error}") from None
    return Migration(
        version=version,
        name=name,
        path=path,
        sql=sql,
        checksum=hashlib.sha256(data).hexdigest(),
        foreign_keys_off="-- migration-requires: foreign-keys-off" in "\n".join(
            sql.splitlines()[:5]
        ),
    )


def load_migrations(directory: Path | str = MIGRATIONS_DIR) -> list[Migration]:
    """Return tracked migrations sorted by numeric version."""

    root = Path(directory)
    if not root.is_dir():
        raise MigrationError(f"migration directory is missing: {root}")
    migrations = []
    versions: set[int] = set()
    for path in sorted(root.iterdir()):
        if not path.is_file():
            continue
        match = _MIGRATION_FILE.match(path.name)
        if not match:
            if path.suffix == ".sql":
                raise MigrationError(f"migration filename has no version: {path.name}")
            continue
        version = int(match.group(1))
        if version in versions:
            raise MigrationError(f"duplicate migration version: {version}")
        versions.add(version)
        migrations.append(_read_migration(path, version, match.group(2)))
    if not migrations:
        raise MigrationError(f"no migration SQL files found in {root}")
    migrations.sort(key=lambda item: item.version)
    return migrations


def split_sql_statements(sql: str) -> list[str]:
    """Split a SQL script with ``sqlite3.complete_statement``.

    ``complete_statement`` understands ``CREATE TRIGGER ... BEGIN ... END;``
    blocks, unlike splitting on semicolons.  Comments before a statement stay
    attached; SQLite accepts them.
    """

    statements: list[str] = []
    buffer = ""
    for line in sql.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            statement = buffer.strip()
            if statement:
                statements.append(statement)
            buffer = ""
    trailing = buffer.strip()
    if trailing and not all(
        line.lstrip().startswith("--") or not line.strip()
        for line in trailing.splitlines()
    ):
        raise MigrationError("migration SQL has an incomplete trailing statement")
    return statements


def _table_exists(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def _applied_checksums(connection: sqlite3.Connection) -> dict[int, str]:
    if not _table_exists(connection, "schema_migrations"):
        return {}
    rows = connection.execute(
        "SELECT version, checksum FROM schema_migrations ORDER BY version"
    ).fetchall()
    return {int(row[0]): str(row[1]) for row in rows}


def apply_migrations(
    connection: sqlite3.Connection, directory: Path | str = MIGRATIONS_DIR
) -> list[int]:
    """Apply pending migrations and verify already-applied checksums.

    Returns the list of versions applied by this call.  Raises
    ``MigrationError`` on checksum mismatch, missing applied file or SQL error.
    The connection should be in autocommit mode (``isolation_level=None``);
    each migration runs in its own savepoint so DDL and the checksum row are
    recorded atomically.
    """

    migrations = load_migrations(directory)
    applied = _applied_checksums(connection)
    known = {migration.version for migration in migrations}
    orphaned = sorted(set(applied) - known)
    if orphaned:
        raise MigrationError(
            "database has applied migration versions missing from disk: "
            + ", ".join(str(version) for version in orphaned)
        )
    applied_now: list[int] = []
    for migration in migrations:
        if migration.version in applied:
            if applied[migration.version] != migration.checksum:
                raise MigrationError(
                    f"migration checksum mismatch for version {migration.version} "
                    f"({migration.path.name})"
                )
            continue
        savepoint = f"task_manager_migration_{migration.version}"
        foreign_keys_enabled = bool(
            connection.execute("PRAGMA foreign_keys").fetchone()[0]
        )
        if migration.foreign_keys_off and foreign_keys_enabled:
            connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute(f"SAVEPOINT {savepoint}")
        try:
            for statement in split_sql_statements(migration.sql):
                connection.execute(statement)
            if migration.foreign_keys_off:
                violations = connection.execute("PRAGMA foreign_key_check").fetchall()
                if violations:
                    raise MigrationError(
                        f"migration {migration.version} would violate foreign keys"
                    )
            connection.execute(
                "INSERT INTO schema_migrations(version, checksum) VALUES (?, ?)",
                (migration.version, migration.checksum),
            )
        except (sqlite3.Error, MigrationError) as error:
            connection.execute(f"ROLLBACK TO {savepoint}")
            connection.execute(f"RELEASE {savepoint}")
            if isinstance(error, MigrationError):
                raise
            raise MigrationError(
                f"migration {migration.version} failed: {error}"
            ) from None
        else:
            connection.execute(f"RELEASE {savepoint}")
            applied_now.append(migration.version)
        finally:
            if migration.foreign_keys_off and foreign_keys_enabled:
                connection.execute("PRAGMA foreign_keys = ON")
    return applied_now


REQUIRED_TABLES = (
    "schema_migrations",
    "tasks",
    "task_document_refs",
    "allowed_status_transitions",
    "task_events",
    "task_required_refs",
    "task_links",
    "agent_claims",
    "task_artifacts",
    "task_evaluations",
    "task_storage_targets",
    "task_inventory_records",
    "task_validations",
    "task_deliverables",
)


def verify_schema_present(connection: sqlite3.Connection) -> None:
    """Fail closed when the expected tables/triggers are not present.

    This never repairs a database: it only reports that initialization or
    migrations are missing/corrupt.
    """

    missing = [
        table
        for table in REQUIRED_TABLES
        if not _table_exists(connection, table)
    ]
    if missing:
        raise MigrationError(
            "task-manager database is not initialized (missing: "
            + ", ".join(missing)
            + ")"
        )
    triggers = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='trigger'"
        ).fetchall()
    }
    required_triggers = {
        "task_status_transition_guard",
        "task_status_transition_apply",
        "task_events_append_only_update",
        "task_events_append_only_delete",
    }
    missing_triggers = sorted(required_triggers - triggers)
    if missing_triggers:
        raise MigrationError(
            "task-manager database is missing required triggers: "
            + ", ".join(missing_triggers)
        )
