"""Aggregate a declared batch of adopted YouTube search-result runs.

The approved HHBD aggregate (:mod:`processing.youtube_monthly_aggregate`) is
pinned to one CSV run by design.  The other adopted YouTube runs use the
declared JSON schema ``youtube-search-result-list-v1``, so this module applies
the same monthly rule to a **selection declared in committed
``staging-declaration-v1`` documents** and keeps every run and query separate.

Rules
-----
- Selection comes from the declaration files, never from a directory scan.  A
  raw directory that no declaration names is not aggregated.
- Each run is checked against three independent records: its declaration, its
  ``run_metadata.json`` and its ``artifact-manifest.json`` (study / source /
  run / query identity, SHA-256, and record count).  The payload is read only
  after all three agree.
- ``date`` is the video publication timestamp (methodology §2.3).  It must be
  ISO-8601 with an explicit timezone; it is converted to UTC before the
  calendar month is assigned.
- Distinct ``id`` values are counted once **within** a run.  The same video in
  two runs is counted in both: runs are separate samples and are never merged.
- Months with no returned records get no row.  A run that returned no records
  is recorded in the run index as ``observed_zero``; missing is never zero.
- A partial run keeps ``status=partial`` on its monthly rows and
  ``completeness=partial`` in the run index.  A failed or still-running run is
  refused.
- Output is aggregate-only: no video IDs, titles, channels, descriptions, URLs
  or per-video engagement values.

Batches
-------
This module serves explicit, separate selections, each with its own output
directory:

- the 19 adopted 2026-11-15 candidate-form runs
  (``CANDIDATE_FORM_DECLARATION_GLOB``), and
- the 8 adopted 2026-12-06 liquid-batch runs
  (``BATCH_20261206_DECLARATION_GLOB``).

Neither is the full primary liquid coverage; adding another batch means another
selection and output, never folding the batches together.  The 2026-12-06
batch attempted 15 queries: the 7 ``NO_VIDEOS`` queries have no declaration,
adoption, or window and are not aggregated (they are not zero observations).
The 2026-12-06 output is a local candidate only; publication review is pending.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path

from processing.youtube_monthly_aggregate import (
    OUTPUT_COLUMNS,
    YouTubeAggregationError,
    aggregate_youtube_rows,
)
from validation.integrity import sha256_file

__all__ = [
    "BATCH_20261206_DECLARATION_GLOB",
    "BATCH_20261206_MONTHLY_ARTIFACT_PATH",
    "BATCH_20261206_OUTPUT_DIRECTORY",
    "BATCH_20261206_RUN_INDEX_ARTIFACT_PATH",
    "CANDIDATE_FORM_DECLARATION_GLOB",
    "DECLARATIONS_DIRECTORY",
    "MONTHLY_ARTIFACT_PATH",
    "MONTHLY_COLUMNS",
    "MONTHLY_FILENAME",
    "MissingRawRuns",
    "MultiRunAggregate",
    "OUTPUT_DIRECTORY",
    "RAW_YOUTUBE_DIRECTORY",
    "RUN_INDEX_ARTIFACT_PATH",
    "RUN_INDEX_COLUMNS",
    "RUN_INDEX_FILENAME",
    "SCHEMA_ID",
    "SOURCE_ID",
    "STUDY_DIRECTORY",
    "STUDY_ID",
    "DeclaredYouTubeRun",
    "YouTubeMultiRunAggregationError",
    "build_multi_run_aggregate",
    "derive_batch_20261206_aggregate",
    "derive_candidate_form_aggregate",
    "derive_declared_aggregate",
    "load_declared_runs",
    "write_multi_run_aggregate",
]

STUDY_ID = "cannabinoid-raw-collection"
SOURCE_ID = "youtube"
SCHEMA_ID = "youtube-search-result-list-v1"
DECLARATION_VERSION = "staging-declaration-v1"

#: The 2026-11-15 candidate-form batch: 19 declarations, one adopted JSON run
#: each.  The glob is a batch selector, not a wildcard over every YouTube run.
CANDIDATE_FORM_DECLARATION_GLOB = (
    "20261115-youtube-candidate-form-*-cannabinoid-raw-collection.json"
)

#: The 2026-12-06 liquid batch: 8 declarations, one adopted JSON run each.
#: The seven ``NO_VIDEOS`` queries of the same 15-query batch have no
#: declaration at all, so they cannot enter this selection.
BATCH_20261206_DECLARATION_GLOB = (
    "20261206T*-youtube-cannabinoid-raw-collection-*.json"
)

DECLARATIONS_DIRECTORY = "metadata/provenance/declarations"
STUDY_DIRECTORY = "datasets/cannabinoid-raw-collection"
RAW_YOUTUBE_DIRECTORY = f"{STUDY_DIRECTORY}/data/raw/youtube"
OUTPUT_DIRECTORY = (
    f"{STUDY_DIRECTORY}/data/processed/youtube_candidate_forms_20261115"
)
MONTHLY_FILENAME = "monthly_counts.csv"
RUN_INDEX_FILENAME = "run_index.csv"
MONTHLY_ARTIFACT_PATH = f"{OUTPUT_DIRECTORY}/{MONTHLY_FILENAME}"
RUN_INDEX_ARTIFACT_PATH = f"{OUTPUT_DIRECTORY}/{RUN_INDEX_FILENAME}"
BATCH_20261206_OUTPUT_DIRECTORY = (
    f"{STUDY_DIRECTORY}/data/processed/youtube_20261206_batch"
)
BATCH_20261206_MONTHLY_ARTIFACT_PATH = (
    f"{BATCH_20261206_OUTPUT_DIRECTORY}/{MONTHLY_FILENAME}"
)
BATCH_20261206_RUN_INDEX_ARTIFACT_PATH = (
    f"{BATCH_20261206_OUTPUT_DIRECTORY}/{RUN_INDEX_FILENAME}"
)

#: Same observation schema as the approved HHBD artifact, so a consumer reads
#: one metric definition for both.  The only extra value is ``status=partial``
#: for a run whose source is incomplete.
MONTHLY_COLUMNS = OUTPUT_COLUMNS

#: One row per run, including runs that returned no records.  The index is the
#: place where ``observed_zero`` and ``partial`` are distinguishable from a
#: month that simply had no returned videos.
RUN_INDEX_COLUMNS = (
    "source",
    "run_id",
    "query_id",
    "query_text",
    "completeness",
    "status",
    "raw_record_count",
    "distinct_video_count",
    "duplicates_removed",
    "month_count",
    "input_sha256",
)

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_COMPLETENESS = frozenset({"complete", "partial"})
_EXECUTION_STATUSES = frozenset({"success", "partial"})


class YouTubeMultiRunAggregationError(ValueError):
    """A declared run cannot be aggregated under the documented rules."""


class MissingRawRuns(YouTubeMultiRunAggregationError):
    """Selected runs have no readable local raw payload.

    The raw layer is machine-local and deliberately untracked, so an absent
    run is an expected state in a clone or partial checkout.  It is never
    converted into a zero count.  Callers that must distinguish "not here"
    from "here and broken" catch this subclass.
    """

    def __init__(self, reasons: dict[str, str]):
        self.reasons = dict(sorted(reasons.items()))
        detail = "; ".join(
            f"{run_id} ({reason})" for run_id, reason in self.reasons.items()
        )
        super().__init__(
            f"{len(self.reasons)} selected raw run(s) are unavailable: {detail}"
        )


@dataclass(frozen=True)
class DeclaredYouTubeRun:
    """The facts a declaration fixes for one run, before any raw is read."""

    run_id: str
    query_id: str
    query_text: str
    declaration: str
    artifact_path: str
    artifact_sha256: str | None
    record_count: int
    completeness: str
    execution_status: str


@dataclass(frozen=True)
class MultiRunAggregate:
    """Aggregate tables plus workload diagnostics (never a cross-run total)."""

    monthly_rows: list[dict[str, str]]
    run_index_rows: list[dict[str, str]]
    diagnostics: dict[str, int]


class _UnavailableRun(Exception):
    """Internal: one selected run has no local raw files (missing is not zero)."""

    def __init__(self, run_id: str, reason: str):
        self.run_id = run_id
        self.reason = reason
        super().__init__(f"{run_id}: {reason}")


def _read_json(path: Path, *, label: str):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as error:
        raise YouTubeMultiRunAggregationError(
            f"{label} could not be read ({error.__class__.__name__})"
        ) from error
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise YouTubeMultiRunAggregationError(f"{label} is not valid JSON") from error


def _text(value, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise YouTubeMultiRunAggregationError(f"{field} must be a non-empty string")
    return value


def _single_component(value, field: str) -> str:
    value = _text(value, field)
    if value in {".", ".."} or "/" in value or "\\" in value or "\x00" in value:
        raise YouTubeMultiRunAggregationError(
            f"{field} must be a single path-safe component"
        )
    return value


def _relative_artifact_path(value, field: str) -> str:
    value = _text(value, field)
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value or "\x00" in value:
        raise YouTubeMultiRunAggregationError(
            f"{field} must be a relative path inside the run directory"
        )
    return value


def _sha256_value(value, field: str) -> str:
    if not isinstance(value, str) or not _SHA256.match(value):
        raise YouTubeMultiRunAggregationError(
            f"{field} must be a lowercase SHA-256 hex digest"
        )
    return value


def _declared_run(run: dict, declaration: str, study_id: str, index: int):
    prefix = f"{declaration}: runs[{index}]"
    run_id = _single_component(run.get("run_id"), f"{prefix}.run_id")
    if run.get("study_id") != study_id:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: study_id {run.get('study_id')!r} does not match {study_id!r}"
        )
    if run.get("source_id") != SOURCE_ID:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: source_id must be {SOURCE_ID!r}"
        )

    query = run.get("query")
    if not isinstance(query, dict):
        raise YouTubeMultiRunAggregationError(f"{run_id}: query block is missing")
    query_id = _text(query.get("query_id"), f"{run_id}: query.query_id")
    query_text = _text(query.get("keyword"), f"{run_id}: query.keyword")

    artifacts = run.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) != 1:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: exactly one raw artifact must be declared"
        )
    artifact = artifacts[0]
    if not isinstance(artifact, dict):
        raise YouTubeMultiRunAggregationError(f"{run_id}: artifact is not an object")
    artifact_path = _relative_artifact_path(
        artifact.get("path"), f"{run_id}: artifact.path"
    )
    if artifact.get("artifact_type") != "raw_records":
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: artifact.artifact_type must be 'raw_records'"
        )
    if artifact.get("format") != "json":
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: artifact.format must be 'json'"
        )
    if artifact.get("schema_id") != SCHEMA_ID:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: artifact.schema_id must be {SCHEMA_ID!r}"
        )
    completeness = artifact.get("completeness")
    if completeness not in _COMPLETENESS:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: artifact.completeness must be one of {sorted(_COMPLETENESS)}"
        )
    record_count = artifact.get("record_count")
    if (
        not isinstance(record_count, int)
        or isinstance(record_count, bool)
        or record_count < 0
    ):
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: artifact.record_count must be a non-negative integer"
        )

    execution = run.get("execution")
    if not isinstance(execution, dict):
        raise YouTubeMultiRunAggregationError(f"{run_id}: execution block is missing")
    execution_status = execution.get("status")
    if execution_status not in _EXECUTION_STATUSES:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: execution.status must be one of {sorted(_EXECUTION_STATUSES)}"
        )
    returned_count = execution.get("returned_count")
    if returned_count != record_count:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: execution.returned_count {returned_count!r} does not match "
            f"artifact.record_count {record_count!r}"
        )

    environment = run.get("environment")
    payload_sha256 = None
    if isinstance(environment, dict) and environment.get("payload_sha256") is not None:
        payload_sha256 = _sha256_value(
            environment["payload_sha256"], f"{run_id}: environment.payload_sha256"
        )

    return DeclaredYouTubeRun(
        run_id=run_id,
        query_id=query_id,
        query_text=query_text,
        declaration=declaration,
        artifact_path=artifact_path,
        artifact_sha256=payload_sha256,
        record_count=record_count,
        completeness=completeness,
        execution_status=execution_status,
    )


def load_declared_runs(
    declarations_dir,
    *,
    glob_pattern: str = CANDIDATE_FORM_DECLARATION_GLOB,
    study_id: str = STUDY_ID,
) -> tuple[DeclaredYouTubeRun, ...]:
    """Return the runs declared by the matching ``staging-declaration-v1`` files.

    The selection is committed metadata, so the same command selects the same
    run IDs in every checkout.  A multi-run declaration is flattened; each run
    is still an independent sample.  Duplicate run IDs are refused rather than
    silently taking one declaration's version.
    """
    directory = Path(declarations_dir)
    if not directory.is_dir():
        raise YouTubeMultiRunAggregationError(
            f"declarations directory is missing: {directory}"
        )
    paths = sorted(directory.glob(glob_pattern))
    if not paths:
        raise YouTubeMultiRunAggregationError(
            f"no declarations matched {glob_pattern!r} in {directory}"
        )

    selected: list[DeclaredYouTubeRun] = []
    seen: dict[str, str] = {}
    for path in paths:
        document = _read_json(path, label=path.name)
        if not isinstance(document, dict):
            raise YouTubeMultiRunAggregationError(
                f"{path.name}: declaration is not a JSON object"
            )
        if document.get("declaration_version") != DECLARATION_VERSION:
            raise YouTubeMultiRunAggregationError(
                f"{path.name}: declaration_version must be {DECLARATION_VERSION!r}"
            )
        runs = document.get("runs")
        if not isinstance(runs, list) or not runs:
            raise YouTubeMultiRunAggregationError(
                f"{path.name}: declaration has no runs"
            )
        for index, run in enumerate(runs):
            if not isinstance(run, dict):
                raise YouTubeMultiRunAggregationError(
                    f"{path.name}: runs[{index}] is not an object"
                )
            spec = _declared_run(run, path.name, study_id, index)
            if spec.run_id in seen:
                raise YouTubeMultiRunAggregationError(
                    f"{spec.run_id}: declared by both {seen[spec.run_id]} and "
                    f"{path.name}; refusing an ambiguous selection"
                )
            seen[spec.run_id] = path.name
            selected.append(spec)

    selected.sort(key=lambda spec: spec.run_id)
    return tuple(selected)


def _payload_records(path: Path, run_id: str) -> list[dict]:
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: payload could not be read ({error.__class__.__name__})"
        ) from error
    except json.JSONDecodeError as error:
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: payload is not valid JSON"
        ) from error
    if not isinstance(document, list):
        raise YouTubeMultiRunAggregationError(
            f"{run_id}: payload must be a JSON array of records"
        )
    for index, record in enumerate(document):
        if not isinstance(record, dict):
            raise YouTubeMultiRunAggregationError(
                f"{run_id}: payload record {index} is not an object"
            )
        for field in ("id", "date", "input"):
            if not isinstance(record.get(field), str):
                raise YouTubeMultiRunAggregationError(
                    f"{run_id}: payload record {index} has no string {field!r}"
                )
        if record.get("type") not in (None, "video"):
            raise YouTubeMultiRunAggregationError(
                f"{run_id}: payload record {index} is not a video row"
            )
    return document


def _aggregate_run(
    study_dir: Path, spec: DeclaredYouTubeRun
) -> tuple[list[dict[str, str]], dict[str, str]]:
    raw_root = (study_dir / "data" / "raw" / "youtube").resolve()
    run_dir = (raw_root / spec.run_id).resolve()
    if run_dir != raw_root and raw_root not in run_dir.parents:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: run directory escapes the study raw layer"
        )
    if not run_dir.is_dir():
        raise _UnavailableRun(spec.run_id, "run directory is not present")

    metadata_path = run_dir / "run_metadata.json"
    manifest_path = run_dir / "artifact-manifest.json"
    if not metadata_path.is_file():
        raise _UnavailableRun(spec.run_id, "run_metadata.json is not present")
    if not manifest_path.is_file():
        raise _UnavailableRun(spec.run_id, "artifact-manifest.json is not present")
    metadata = _read_json(metadata_path, label=f"{spec.run_id}/run_metadata.json")
    manifest = _read_json(
        manifest_path, label=f"{spec.run_id}/artifact-manifest.json"
    )
    if not isinstance(metadata, dict) or not isinstance(manifest, dict):
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: run provenance is not a JSON object"
        )

    if metadata.get("run_id") != spec.run_id:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: run_metadata.run_id does not match the declaration"
        )
    if metadata.get("study_id") != STUDY_ID or metadata.get("source_id") != SOURCE_ID:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: run metadata does not identify this study and source"
        )
    query = metadata.get("query_provenance")
    if not isinstance(query, dict):
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: query_provenance is missing"
        )
    if query.get("query_id") != spec.query_id:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: query_id does not match the declaration"
        )
    if query.get("submitted_query") != spec.query_text:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: submitted_query does not match the declared query"
        )

    execution = metadata.get("execution")
    if not isinstance(execution, dict):
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: execution block is missing"
        )
    if execution.get("status") != spec.execution_status:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: execution.status does not match the declaration"
        )
    if execution.get("returned_count") != spec.record_count:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: returned_count does not match the declaration"
        )

    if manifest.get("run_id") != spec.run_id:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: artifact-manifest.run_id does not match the declaration"
        )
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) != 1:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: artifact manifest must name exactly one raw artifact"
        )
    artifact = artifacts[0]
    if not isinstance(artifact, dict):
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: manifest artifact is not an object"
        )
    expected = {
        "path": spec.artifact_path,
        "artifact_type": "raw_records",
        "format": "json",
        "schema_id": SCHEMA_ID,
        "layer": "raw",
        "completeness": spec.completeness,
        "record_count": spec.record_count,
    }
    for field, value in expected.items():
        if artifact.get(field) != value:
            raise YouTubeMultiRunAggregationError(
                f"{spec.run_id}: manifest {field} {artifact.get(field)!r} does not "
                f"match the declaration value {value!r}"
            )
    manifest_sha256 = _sha256_value(
        artifact.get("sha256"), f"{spec.run_id}: manifest sha256"
    )
    if spec.artifact_sha256 is not None and manifest_sha256 != spec.artifact_sha256:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: manifest sha256 does not match the declared payload_sha256"
        )

    payload = (run_dir / spec.artifact_path).resolve()
    if run_dir not in payload.parents:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: declared payload path escapes the run directory"
        )
    if not payload.is_file():
        raise _UnavailableRun(spec.run_id, "declared payload is not present")
    try:
        actual_sha256 = sha256_file(payload)
    except OSError as error:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: payload could not be hashed ({error.__class__.__name__})"
        ) from error
    if actual_sha256 != manifest_sha256:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: payload SHA-256 does not match its manifest"
        )

    records = _payload_records(payload, spec.run_id)
    if len(records) != spec.record_count:
        raise YouTubeMultiRunAggregationError(
            f"{spec.run_id}: payload has {len(records)} records but provenance "
            f"declares {spec.record_count}"
        )

    partial = spec.completeness == "partial" or spec.execution_status == "partial"
    if partial:
        run_status = "partial"
    elif not records:
        run_status = "observed_zero"
    else:
        run_status = "observed_nonzero"

    try:
        monthly, diagnostics = aggregate_youtube_rows(
            records,
            run_id=spec.run_id,
            query_id=spec.query_id,
            query_text=spec.query_text,
            # An observed_zero run has no monthly rows at all; the period
            # statuses remain the two that can label a count.
            status="partial" if partial else "observed_nonzero",
        )
    except YouTubeAggregationError as error:
        raise YouTubeMultiRunAggregationError(f"{spec.run_id}: {error}") from error

    index_row = {
        "source": SOURCE_ID,
        "run_id": spec.run_id,
        "query_id": spec.query_id,
        "query_text": spec.query_text,
        "completeness": "partial" if partial else "complete",
        "status": run_status,
        "raw_record_count": str(diagnostics["raw_record_count"]),
        "distinct_video_count": str(diagnostics["distinct_video_count"]),
        "duplicates_removed": str(diagnostics["duplicates_removed"]),
        "month_count": str(diagnostics["month_count"]),
        "input_sha256": actual_sha256,
    }
    return monthly, index_row


def build_multi_run_aggregate(study_dir, runs) -> MultiRunAggregate:
    """Validate every selected run, then return per-run monthly and index rows.

    A selected run with no local payload is reported after all runs have been
    checked, and nothing is returned: a partial checkout cannot produce a
    shorter artifact that reads as complete.
    """
    selected = tuple(runs)
    if not selected:
        raise YouTubeMultiRunAggregationError("no runs were selected")
    run_ids = [spec.run_id for spec in selected]
    if len(set(run_ids)) != len(run_ids):
        raise YouTubeMultiRunAggregationError(
            "the selection contains duplicate run IDs"
        )

    study = Path(study_dir)
    monthly_rows: list[dict[str, str]] = []
    index_rows: list[dict[str, str]] = []
    missing: dict[str, str] = {}
    for spec in sorted(selected, key=lambda item: item.run_id):
        try:
            run_monthly, index_row = _aggregate_run(study, spec)
        except _UnavailableRun as error:
            missing[error.run_id] = error.reason
            continue
        monthly_rows.extend(run_monthly)
        index_rows.append(index_row)

    if missing:
        raise MissingRawRuns(missing)

    monthly_rows.sort(key=lambda row: (row["run_id"], row["period_start"]))
    diagnostics = {
        "run_count": len(index_rows),
        "raw_record_count": sum(
            int(row["raw_record_count"]) for row in index_rows
        ),
        "distinct_video_occurrences": sum(
            int(row["distinct_video_count"]) for row in index_rows
        ),
        "duplicates_removed": sum(
            int(row["duplicates_removed"]) for row in index_rows
        ),
        "monthly_row_count": len(monthly_rows),
        "partial_run_count": sum(
            1 for row in index_rows if row["completeness"] == "partial"
        ),
        "observed_zero_run_count": sum(
            1 for row in index_rows if row["status"] == "observed_zero"
        ),
    }
    return MultiRunAggregate(
        monthly_rows=monthly_rows,
        run_index_rows=index_rows,
        diagnostics=diagnostics,
    )


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[dict[str, str]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(columns), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    return path


def write_multi_run_aggregate(
    result: MultiRunAggregate, output_dir
) -> tuple[Path, Path]:
    """Write ``monthly_counts.csv`` and ``run_index.csv``; return both paths."""
    output = Path(output_dir)
    monthly_path = _write_csv(
        output / MONTHLY_FILENAME, MONTHLY_COLUMNS, result.monthly_rows
    )
    index_path = _write_csv(
        output / RUN_INDEX_FILENAME, RUN_INDEX_COLUMNS, result.run_index_rows
    )
    return monthly_path, index_path


def derive_declared_aggregate(
    repo_root, *, glob_pattern: str
) -> MultiRunAggregate:
    """Re-derive a declared batch from the declarations under ``repo_root``."""
    root = Path(repo_root)
    runs = load_declared_runs(
        root / DECLARATIONS_DIRECTORY, glob_pattern=glob_pattern
    )
    return build_multi_run_aggregate(root / STUDY_DIRECTORY, runs)


def derive_candidate_form_aggregate(repo_root) -> MultiRunAggregate:
    """Re-derive the 2026-11-15 candidate-form artifact from a repository root."""
    return derive_declared_aggregate(
        repo_root, glob_pattern=CANDIDATE_FORM_DECLARATION_GLOB
    )


def derive_batch_20261206_aggregate(repo_root) -> MultiRunAggregate:
    """Re-derive the 2026-12-06 eight-run batch artifact from a repository root."""
    return derive_declared_aggregate(
        repo_root, glob_pattern=BATCH_20261206_DECLARATION_GLOB
    )
