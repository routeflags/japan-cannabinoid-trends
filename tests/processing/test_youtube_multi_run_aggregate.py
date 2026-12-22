"""Rules for the multi-run YouTube aggregate (both declared batches).

Contract sources: ``.agents/skills/youtube-search-result-aggregation/SKILL.md``
(aggregation rules and reproduction registration), the study methodology §2.3 /
§3.4 (``date`` is the publication timestamp; runs are separate samples), and
AGENTS.md (raw immutability, missing is not zero, aggregate-only output).

The decisive tests are
:func:`test_monthly_rows_stay_separated_by_run_and_query` (one run never stands
in for another),
:func:`test_a_run_with_no_records_is_observed_zero_not_a_zero_month` (missing
vs zero), and
:func:`test_the_planned_derivation_reproduces_the_generated_artifact` (the
reproduction hook works before the artifacts are committed).
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from processing.reproduce import (
    DERIVATIONS,
    PLANNED_DERIVATIONS,
    STATUS_PRIVATE_INPUT,
    STATUS_REPRODUCIBLE,
    STATUS_UNDECLARED,
    reproduce_artifact,
)
from processing.youtube_multi_run_aggregate import (
    BATCH_20261206_DECLARATION_GLOB,
    BATCH_20261206_MONTHLY_ARTIFACT_PATH,
    BATCH_20261206_OUTPUT_DIRECTORY,
    BATCH_20261206_RUN_INDEX_ARTIFACT_PATH,
    CANDIDATE_FORM_DECLARATION_GLOB,
    DECLARATIONS_DIRECTORY,
    MONTHLY_ARTIFACT_PATH,
    MONTHLY_COLUMNS,
    OUTPUT_DIRECTORY,
    RAW_YOUTUBE_DIRECTORY,
    RUN_INDEX_ARTIFACT_PATH,
    RUN_INDEX_COLUMNS,
    SCHEMA_ID,
    SOURCE_ID,
    STUDY_DIRECTORY,
    STUDY_ID,
    DeclaredYouTubeRun,
    MissingRawRuns,
    YouTubeMultiRunAggregationError,
    build_multi_run_aggregate,
    derive_batch_20261206_aggregate,
    derive_candidate_form_aggregate,
    load_declared_runs,
    write_multi_run_aggregate,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PRIVATE_FIELDS = frozenset(
    {"id", "video_id", "title", "channel", "channel_title", "description", "url"}
)


def _record(video_id: str, date: str, query: str) -> dict:
    return {
        "id": video_id,
        "date": date,
        "input": query,
        "type": "video",
        "title": f"private title {video_id}",
        "channel": f"private channel {video_id}",
        "url": f"https://example.invalid/{video_id}",
    }


def _entry(
    *,
    run_id: str,
    query_id: str,
    query_text: str,
    record_count: int,
    digest: str,
    completeness: str = "complete",
    execution_status: str = "success",
) -> dict:
    return {
        "run_id": run_id,
        "study_id": STUDY_ID,
        "source_id": SOURCE_ID,
        "collector_id": "youtube-apify-scraper",
        "purpose": "fixture",
        "query": {"keyword": query_text, "query_id": query_id},
        "window": {
            "start": "2020-01-01T00:00:00Z",
            "end_exclusive": "2026-01-01T00:00:00Z",
            "granularity": "day",
            "timezone": "UTC",
        },
        "collection_request": {
            "date_filter": "all",
            "reference_time": "2026-11-15T00:00:00Z",
        },
        "temporal": {
            "collector_window_type": "unbounded",
            "boundary_semantics": "fixture",
            "exact_window_match": False,
            "limitations": [],
        },
        "timestamps": {
            "started_at": "2026-11-15T00:00:00Z",
            "finished_at": "2026-11-15T00:00:01Z",
            "basis": "fixture",
        },
        "execution": {
            "status": execution_status,
            "returned_count": record_count,
            "errors": [],
        },
        "artifacts": [
            {
                "source": "fixture",
                "path": "payload.json",
                "artifact_type": "raw_records",
                "format": "json",
                "schema_id": SCHEMA_ID,
                "completeness": completeness,
                "record_count": record_count,
                "media_type": "application/json",
            }
        ],
        "environment": {"payload_sha256": digest},
    }


def _write_declaration(repo_root: Path, name: str, runs: list[dict]) -> Path:
    path = repo_root / DECLARATIONS_DIRECTORY / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "declaration_version": "staging-declaration-v1",
                "description": "fixture",
                "runs": runs,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def _write_run(
    repo_root: Path,
    *,
    slug: str,
    run_id: str,
    query_id: str,
    query_text: str,
    records: list[dict],
    partial: bool = False,
    write_payload: bool = True,
    declaration_name: str | None = None,
) -> tuple[Path, Path]:
    payload = json.dumps(records, ensure_ascii=False).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    completeness = "partial" if partial else "complete"
    execution_status = "partial" if partial else "success"

    run_dir = repo_root / STUDY_DIRECTORY / "data" / "raw" / "youtube" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    if write_payload:
        (run_dir / "payload.json").write_bytes(payload)

    metadata = {
        "schema_version": "1.0.0",
        "run_id": run_id,
        "study_id": STUDY_ID,
        "source_id": SOURCE_ID,
        "query_provenance": {
            "query_id": query_id,
            "submitted_query": query_text,
        },
        "execution": {
            "status": execution_status,
            "returned_count": len(records),
            "errors": [],
        },
        "artifact_manifest": "artifact-manifest.json",
    }
    (run_dir / "run_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    manifest = {
        "schema_version": "1.0.0",
        "run_id": run_id,
        "artifacts": [
            {
                "artifact_id": f"{run_id}-payload-json",
                "path": "payload.json",
                "artifact_type": "raw_records",
                "format": "json",
                "schema_id": SCHEMA_ID,
                "byte_length": len(payload),
                "sha256": digest,
                "layer": "raw",
                "completeness": completeness,
                "record_count": len(records),
            }
        ],
    }
    (run_dir / "artifact-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    name = declaration_name or (
        f"20261115-youtube-candidate-form-{slug}-cannabinoid-raw-collection.json"
    )
    declaration = _write_declaration(
        repo_root,
        name,
        [
            _entry(
                run_id=run_id,
                query_id=query_id,
                query_text=query_text,
                record_count=len(records),
                digest=digest,
                completeness=completeness,
                execution_status=execution_status,
            )
        ],
    )
    return run_dir, declaration


def _headers(path: Path) -> list[str]:
    with path.open(encoding="utf-8", newline="") as handle:
        return next(csv.reader(handle))


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _selected(repo_root: Path) -> tuple[DeclaredYouTubeRun, ...]:
    return load_declared_runs(
        repo_root / DECLARATIONS_DIRECTORY, glob_pattern="*.json"
    )


def _two_run_fixture(tmp_path: Path) -> tuple[Path, Path, Path]:
    first = _write_run(
        tmp_path,
        slug="delta8-thc",
        run_id="20261115T121228Z-youtube-cannabinoid-raw-collection-delta8-thc-liquid-ja",
        query_id="delta8-thc-liquid-ja",
        query_text="Δ8-THC リキッド",
        records=[
            _record("video-secret-a1", "2025-12-31T23:30:00-02:00", "Δ8-THC リキッド"),
            _record("video-secret-a1", "2026-01-05T10:00:00Z", "Δ8-THC リキッド"),
            _record("video-secret-a2", "2026-01-04T10:00:00Z", "Δ8-THC リキッド"),
            _record("video-secret-a3", "2026-02-28T23:00:00Z", "Δ8-THC リキッド"),
        ],
    )
    second = _write_run(
        tmp_path,
        slug="delta9-thc",
        run_id="20261115T121228Z-youtube-cannabinoid-raw-collection-delta9-thc-liquid-ja",
        query_id="delta9-thc-liquid-ja",
        query_text="Δ9-THC リキッド",
        records=[
            # The same video ID as run A: each run owns its own count.
            _record("video-secret-a1", "2026-01-15T10:00:00Z", "Δ9-THC リキッド"),
            _record("video-secret-b1", "2026-02-01T00:00:00Z", "Δ9-THC リキッド"),
        ],
    )
    return first[0], first[1], second[0]


def test_the_committed_candidate_form_selection_is_19_runs() -> None:
    """The batch selector reads the committed declarations, not a directory scan."""

    runs = load_declared_runs(REPO_ROOT / DECLARATIONS_DIRECTORY)

    assert len(runs) == 19
    assert len({run.run_id for run in runs}) == 19
    assert all(run.completeness == "complete" for run in runs)
    assert all(run.execution_status == "success" for run in runs)
    assert all(run.query_id.endswith("-liquid-ja") for run in runs)
    assert all(
        run.declaration.startswith("20261115-youtube-candidate-form-")
        for run in runs
    )
    assert CANDIDATE_FORM_DECLARATION_GLOB.endswith("*-cannabinoid-raw-collection.json")


def test_the_20261206_batch_selection_is_the_eight_adopted_runs() -> None:
    """The 2026-12-06 selection is its own eight declarations, not a directory scan."""

    runs = load_declared_runs(
        REPO_ROOT / DECLARATIONS_DIRECTORY,
        glob_pattern=BATCH_20261206_DECLARATION_GLOB,
    )
    candidate_form_runs = load_declared_runs(REPO_ROOT / DECLARATIONS_DIRECTORY)

    assert len(runs) == 8
    assert len({run.run_id for run in runs}) == 8
    assert all(run.completeness == "complete" for run in runs)
    assert all(run.execution_status == "success" for run in runs)
    assert all(run.query_id.endswith("-liquid-ja") for run in runs)
    assert all(
        run.declaration.startswith("20261206T")
        and "-youtube-cannabinoid-raw-collection-" in run.declaration
        and run.declaration.endswith(".json")
        for run in runs
    )
    assert sum(run.record_count for run in runs) == 1331
    assert {run.query_id for run in runs} == {
        "delta6a-7-thc-liquid-ja",
        "delta8-thca-liquid-ja",
        "delta8-thcb-liquid-ja",
        "delta9-thca-a-liquid-ja",
        "delta9-thcb-liquid-ja",
        "thca-b-liquid-ja",
        "thca-liquid-ja",
        "thcb-o-acetate-liquid-ja",
    }
    assert set(run.run_id for run in runs).isdisjoint(
        run.run_id for run in candidate_form_runs
    )


def test_20261206_batch_output_is_a_distinct_local_candidate() -> None:
    approved_hhbd = (
        "datasets/cannabinoid-raw-collection/data/processed/youtube_monthly_counts.csv"
    )

    assert BATCH_20261206_OUTPUT_DIRECTORY != OUTPUT_DIRECTORY
    assert BATCH_20261206_OUTPUT_DIRECTORY.endswith(
        "/data/processed/youtube_20261206_batch"
    )
    assert BATCH_20261206_MONTHLY_ARTIFACT_PATH.startswith(
        f"{BATCH_20261206_OUTPUT_DIRECTORY}/"
    )
    assert BATCH_20261206_RUN_INDEX_ARTIFACT_PATH.startswith(
        f"{BATCH_20261206_OUTPUT_DIRECTORY}/"
    )
    assert BATCH_20261206_MONTHLY_ARTIFACT_PATH not in {
        approved_hhbd,
        MONTHLY_ARTIFACT_PATH,
    }
    assert BATCH_20261206_RUN_INDEX_ARTIFACT_PATH not in {
        approved_hhbd,
        RUN_INDEX_ARTIFACT_PATH,
    }


RUN_20261206_DELTA6A7 = (
    "20261206T033508Z-youtube-cannabinoid-raw-collection-delta6a-7-thc-liquid-ja"
)
RUN_20261206_DELTA8_THCA = (
    "20261206T033528Z-youtube-cannabinoid-raw-collection-delta8-thca-liquid-ja"
)


def _batch_20261206_fixture(
    repo_root: Path, *, write_delta8_payload: bool = True
) -> None:
    _write_run(
        repo_root,
        slug="delta6a-7-thc",
        run_id=RUN_20261206_DELTA6A7,
        query_id="delta6a-7-thc-liquid-ja",
        query_text="Δ6a(7)-THC リキッド",
        records=[
            _record(
                "video-secret-solo",
                "2025-08-21T14:31:58Z",
                "Δ6a(7)-THC リキッド",
            )
        ],
        declaration_name=f"{RUN_20261206_DELTA6A7}.json",
    )
    _write_run(
        repo_root,
        slug="delta8-thca",
        run_id=RUN_20261206_DELTA8_THCA,
        query_id="delta8-thca-liquid-ja",
        query_text="Δ8-THCA リキッド",
        records=[
            # 2025-12-31T23:30:00-02:00 is 2026-01-01T01:30Z -> 2026-01.
            _record(
                "video-secret-a",
                "2025-12-31T23:30:00-02:00",
                "Δ8-THCA リキッド",
            ),
            _record(
                "video-secret-a",
                "2026-01-05T10:00:00Z",
                "Δ8-THCA リキッド",
            ),
            _record(
                "video-secret-b",
                "2026-02-01T00:00:00Z",
                "Δ8-THCA リキッド",
            ),
        ],
        write_payload=write_delta8_payload,
        declaration_name=f"{RUN_20261206_DELTA8_THCA}.json",
    )


def test_20261206_batch_keeps_batches_separate_and_keeps_single_result_cell(
    tmp_path: Path,
) -> None:
    _batch_20261206_fixture(tmp_path)
    candidate_run = (
        "20261115T121228Z-youtube-cannabinoid-raw-collection-delta8-thc-liquid-ja"
    )
    _write_run(
        tmp_path,
        slug="delta8-thc",
        run_id=candidate_run,
        query_id="delta8-thc-liquid-ja",
        query_text="Δ8-THC リキッド",
        records=[
            _record(
                "video-secret-other",
                "2026-03-01T00:00:00Z",
                "Δ8-THC リキッド",
            )
        ],
    )

    result = derive_batch_20261206_aggregate(tmp_path)

    assert [row["run_id"] for row in result.run_index_rows] == [
        RUN_20261206_DELTA6A7,
        RUN_20261206_DELTA8_THCA,
    ]
    by_run: dict[str, dict[str, int]] = {}
    for row in result.monthly_rows:
        by_run.setdefault(row["run_id"], {})[row["period_start"]] = int(
            row["value"]
        )
    assert by_run == {
        RUN_20261206_DELTA6A7: {"2025-08-01": 1},
        RUN_20261206_DELTA8_THCA: {"2026-01-01": 1, "2026-02-01": 1},
    }
    index = {row["run_id"]: row for row in result.run_index_rows}
    assert index[RUN_20261206_DELTA6A7]["raw_record_count"] == "1"
    assert index[RUN_20261206_DELTA6A7]["distinct_video_count"] == "1"
    assert index[RUN_20261206_DELTA6A7]["duplicates_removed"] == "0"
    assert index[RUN_20261206_DELTA6A7]["month_count"] == "1"
    assert index[RUN_20261206_DELTA6A7]["status"] == "observed_nonzero"
    assert index[RUN_20261206_DELTA8_THCA]["raw_record_count"] == "3"
    assert index[RUN_20261206_DELTA8_THCA]["distinct_video_count"] == "2"
    assert index[RUN_20261206_DELTA8_THCA]["duplicates_removed"] == "1"
    assert index[RUN_20261206_DELTA8_THCA]["month_count"] == "2"
    assert result.diagnostics["run_count"] == 2
    assert result.diagnostics["raw_record_count"] == 4
    assert result.diagnostics["distinct_video_occurrences"] == 3
    assert result.diagnostics["duplicates_removed"] == 1

    candidate_result = derive_candidate_form_aggregate(tmp_path)
    assert [row["run_id"] for row in candidate_result.run_index_rows] == [
        candidate_run
    ]


def test_20261206_batch_output_is_privacy_preserving_and_deterministic(
    tmp_path: Path,
) -> None:
    _batch_20261206_fixture(tmp_path)
    selected = load_declared_runs(
        tmp_path / DECLARATIONS_DIRECTORY,
        glob_pattern=BATCH_20261206_DECLARATION_GLOB,
    )

    first = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, selected)
    first_monthly, first_index = write_multi_run_aggregate(
        first, tmp_path / BATCH_20261206_OUTPUT_DIRECTORY
    )
    second = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, selected)
    second_monthly, second_index = write_multi_run_aggregate(
        second, tmp_path / "second-batch"
    )

    assert _headers(first_monthly) == list(MONTHLY_COLUMNS)
    assert _headers(first_index) == list(RUN_INDEX_COLUMNS)
    assert not set(_headers(first_monthly)) & PRIVATE_FIELDS
    assert not set(_headers(first_index)) & PRIVATE_FIELDS
    serialized = first_monthly.read_text(
        encoding="utf-8"
    ) + first_index.read_text(encoding="utf-8")
    for secret in ("video-secret", "private title", "private channel", "example.invalid"):
        assert secret not in serialized
    assert first_monthly.read_bytes() == second_monthly.read_bytes()
    assert first_index.read_bytes() == second_index.read_bytes()


def test_20261206_batch_missing_payload_fails_closed(tmp_path: Path) -> None:
    _batch_20261206_fixture(tmp_path, write_delta8_payload=False)

    with pytest.raises(MissingRawRuns) as caught:
        derive_batch_20261206_aggregate(tmp_path)

    assert set(caught.value.reasons) == {RUN_20261206_DELTA8_THCA}


def test_loader_flattens_multi_run_declarations(tmp_path: Path) -> None:
    _write_declaration(
        tmp_path,
        "batch.json",
        [
            _entry(
                run_id="run-a",
                query_id="a-liquid-ja",
                query_text="A リキッド",
                record_count=0,
                digest="0" * 64,
            ),
            _entry(
                run_id="run-b",
                query_id="b-liquid-ja",
                query_text="B リキッド",
                record_count=0,
                digest="0" * 64,
            ),
        ],
    )

    runs = _selected(tmp_path)

    assert [run.run_id for run in runs] == ["run-a", "run-b"]


def test_loader_refuses_duplicate_run_ids(tmp_path: Path) -> None:
    entry = _entry(
        run_id="run-a",
        query_id="a-liquid-ja",
        query_text="A リキッド",
        record_count=0,
        digest="0" * 64,
    )
    _write_declaration(tmp_path, "first.json", [entry])
    _write_declaration(tmp_path, "second.json", [entry])

    with pytest.raises(YouTubeMultiRunAggregationError, match="declared by both"):
        _selected(tmp_path)


def test_loader_refuses_an_unsafe_run_id(tmp_path: Path) -> None:
    entry = _entry(
        run_id="../escape",
        query_id="a-liquid-ja",
        query_text="A リキッド",
        record_count=0,
        digest="0" * 64,
    )
    _write_declaration(tmp_path, "batch.json", [entry])

    with pytest.raises(YouTubeMultiRunAggregationError, match="run_id"):
        _selected(tmp_path)


def test_loader_refuses_a_non_json_artifact(tmp_path: Path) -> None:
    entry = _entry(
        run_id="run-a",
        query_id="a-liquid-ja",
        query_text="A リキッド",
        record_count=0,
        digest="0" * 64,
    )
    entry["artifacts"][0]["format"] = "csv"
    _write_declaration(tmp_path, "batch.json", [entry])

    with pytest.raises(YouTubeMultiRunAggregationError, match="artifact.format"):
        _selected(tmp_path)


def test_loader_refuses_a_failed_execution(tmp_path: Path) -> None:
    entry = _entry(
        run_id="run-a",
        query_id="a-liquid-ja",
        query_text="A リキッド",
        record_count=0,
        digest="0" * 64,
    )
    entry["execution"]["status"] = "failed"
    _write_declaration(tmp_path, "batch.json", [entry])

    with pytest.raises(YouTubeMultiRunAggregationError, match="execution.status"):
        _selected(tmp_path)


def test_manifest_schema_mismatch_is_refused(tmp_path: Path) -> None:
    run_dir, _ = _write_run(
        tmp_path,
        slug="delta8-thcp",
        run_id="20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja",
        query_id="delta8-thcp-liquid-ja",
        query_text="Δ8-THCP リキッド",
        records=[],
    )
    manifest = json.loads(
        (run_dir / "artifact-manifest.json").read_text(encoding="utf-8")
    )
    manifest["artifacts"][0]["schema_id"] = "youtube-dataset-csv-v1"
    (run_dir / "artifact-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8"
    )

    with pytest.raises(YouTubeMultiRunAggregationError, match="schema_id"):
        build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))


def test_monthly_rows_stay_separated_by_run_and_query(tmp_path: Path) -> None:
    _two_run_fixture(tmp_path)
    result = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))

    by_key: dict[tuple[str, str], int] = {}
    for row in result.monthly_rows:
        key = (row["run_id"], row["query_id"])
        by_key[key] = by_key.get(key, 0) + int(row["value"])

    assert by_key == {
        (
            "20261115T121228Z-youtube-cannabinoid-raw-collection-delta8-thc-liquid-ja",
            "delta8-thc-liquid-ja",
        ): 3,
        (
            "20261115T121228Z-youtube-cannabinoid-raw-collection-delta9-thc-liquid-ja",
            "delta9-thc-liquid-ja",
        ): 2,
    }
    assert len(result.monthly_rows) == 4
    assert result.diagnostics["distinct_video_occurrences"] == 5


def test_month_boundaries_duplicates_and_reconciliation(tmp_path: Path) -> None:
    _two_run_fixture(tmp_path)
    result = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))

    first_run = "20261115T121228Z-youtube-cannabinoid-raw-collection-delta8-thc-liquid-ja"
    first_months = {
        row["period_start"]: int(row["value"])
        for row in result.monthly_rows
        if row["run_id"] == first_run
    }
    assert first_months == {"2026-01-01": 2, "2026-02-01": 1}

    for index_row in result.run_index_rows:
        run_rows = [
            row
            for row in result.monthly_rows
            if row["run_id"] == index_row["run_id"]
        ]
        assert sum(int(row["value"]) for row in run_rows) == int(
            index_row["distinct_video_count"]
        )
        assert int(index_row["raw_record_count"]) - int(
            index_row["duplicates_removed"]
        ) == int(index_row["distinct_video_count"])
        assert len(run_rows) == int(index_row["month_count"])


def test_a_run_with_no_records_is_observed_zero_not_a_zero_month(
    tmp_path: Path,
) -> None:
    _write_run(
        tmp_path,
        slug="delta9-thcjd",
        run_id="20261115T120952Z-youtube-cannabinoid-raw-collection-delta9-thcjd-liquid-ja",
        query_id="delta9-thcjd-liquid-ja",
        query_text="Δ9-THCJD リキッド",
        records=[],
    )
    result = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))

    assert result.monthly_rows == []
    assert len(result.run_index_rows) == 1
    index_row = result.run_index_rows[0]
    assert index_row["status"] == "observed_zero"
    assert index_row["completeness"] == "complete"
    assert index_row["month_count"] == "0"
    assert index_row["raw_record_count"] == "0"
    assert result.diagnostics["observed_zero_run_count"] == 1


def test_a_partial_run_keeps_partial_status_in_both_tables(tmp_path: Path) -> None:
    _write_run(
        tmp_path,
        slug="cbe",
        run_id="20261110T192628Z-youtube-cannabinoid-raw-collection",
        query_id="cbe-liquid-ja",
        query_text="CBE リキッド",
        records=[_record("video-secret-cbe", "2026-01-04T10:00:00Z", "CBE リキッド")],
        partial=True,
    )
    result = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))

    assert [row["status"] for row in result.monthly_rows] == ["partial"]
    assert result.run_index_rows[0]["completeness"] == "partial"
    assert result.run_index_rows[0]["status"] == "partial"
    assert result.diagnostics["partial_run_count"] == 1


def test_missing_raw_is_reported_without_writing_a_short_aggregate(
    tmp_path: Path,
) -> None:
    _write_run(
        tmp_path,
        slug="delta8-thcp",
        run_id="20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja",
        query_id="delta8-thcp-liquid-ja",
        query_text="Δ8-THCP リキッド",
        records=[],
        write_payload=False,
    )
    with pytest.raises(MissingRawRuns) as caught:
        build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))

    assert caught.value.reasons == {
        "20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja": (
            "declared payload is not present"
        )
    }


def test_payload_hash_mismatch_is_refused(tmp_path: Path) -> None:
    run_dir, _ = _write_run(
        tmp_path,
        slug="delta8-thcp",
        run_id="20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja",
        query_id="delta8-thcp-liquid-ja",
        query_text="Δ8-THCP リキッド",
        records=[],
    )
    (run_dir / "payload.json").write_bytes(b"[]\n")

    with pytest.raises(YouTubeMultiRunAggregationError, match="SHA-256"):
        build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))


def test_metadata_query_mismatch_is_refused(tmp_path: Path) -> None:
    run_dir, _ = _write_run(
        tmp_path,
        slug="delta8-thcp",
        run_id="20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja",
        query_id="delta8-thcp-liquid-ja",
        query_text="Δ8-THCP リキッド",
        records=[],
    )
    metadata = json.loads((run_dir / "run_metadata.json").read_text(encoding="utf-8"))
    metadata["query_provenance"]["submitted_query"] = "other query"
    (run_dir / "run_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
    )

    with pytest.raises(YouTubeMultiRunAggregationError, match="submitted_query"):
        build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))


def test_execution_count_mismatch_is_refused(tmp_path: Path) -> None:
    run_dir, _ = _write_run(
        tmp_path,
        slug="delta8-thcp",
        run_id="20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja",
        query_id="delta8-thcp-liquid-ja",
        query_text="Δ8-THCP リキッド",
        records=[],
    )
    metadata = json.loads((run_dir / "run_metadata.json").read_text(encoding="utf-8"))
    metadata["execution"]["returned_count"] = 99
    (run_dir / "run_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
    )

    with pytest.raises(YouTubeMultiRunAggregationError, match="returned_count"):
        build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))


@pytest.mark.parametrize(
    "records, message",
    [
        ([_record("v1", "2026-01-01T00:00:00", "Q リキッド")], "timezone"),
        (
            [
                _record("v1", "2025-12-31T23:59:00Z", "Q リキッド"),
                _record("v1", "2026-01-01T00:00:00Z", "Q リキッド"),
            ],
            "conflicting months",
        ),
        ([_record("v1", "2026-01-01T00:00:00Z", "other")], "query does not match"),
    ],
)
def test_unusable_source_rows_are_refused_with_the_run_id(
    tmp_path: Path, records: list[dict], message: str
) -> None:
    _write_run(
        tmp_path,
        slug="sample",
        run_id="run-sample",
        query_id="q-liquid-ja",
        query_text="Q リキッド",
        records=records,
    )

    with pytest.raises(YouTubeMultiRunAggregationError, match=f"run-sample.*{message}"):
        build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))


def test_output_is_privacy_preserving_and_has_the_documented_columns(
    tmp_path: Path,
) -> None:
    _two_run_fixture(tmp_path)
    result = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))
    monthly_path, index_path = write_multi_run_aggregate(
        result, tmp_path / OUTPUT_DIRECTORY
    )

    assert _headers(monthly_path) == list(MONTHLY_COLUMNS)
    assert _headers(index_path) == list(RUN_INDEX_COLUMNS)
    assert not set(_headers(monthly_path)) & PRIVATE_FIELDS
    assert not set(_headers(index_path)) & PRIVATE_FIELDS

    serialized = monthly_path.read_text(encoding="utf-8") + index_path.read_text(
        encoding="utf-8"
    )
    for secret in ("video-secret", "private title", "private channel", "example.invalid"):
        assert secret not in serialized


def test_output_is_deterministic(tmp_path: Path) -> None:
    _two_run_fixture(tmp_path)
    selected = _selected(tmp_path)

    first = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, selected)
    first_monthly, first_index = write_multi_run_aggregate(
        first, tmp_path / "first"
    )
    second = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, selected)
    second_monthly, second_index = write_multi_run_aggregate(
        second, tmp_path / "second"
    )

    assert first_monthly.read_bytes() == second_monthly.read_bytes()
    assert first_index.read_bytes() == second_index.read_bytes()


def test_planned_derivations_activate_only_when_the_artifact_exists() -> None:
    approved_hhbd = (
        "datasets/cannabinoid-raw-collection/data/processed/youtube_monthly_counts.csv"
    )
    assert MONTHLY_ARTIFACT_PATH != approved_hhbd
    assert RUN_INDEX_ARTIFACT_PATH != approved_hhbd
    assert MONTHLY_ARTIFACT_PATH.startswith(f"{OUTPUT_DIRECTORY}/")
    assert RUN_INDEX_ARTIFACT_PATH.startswith(f"{OUTPUT_DIRECTORY}/")
    assert set(PLANNED_DERIVATIONS) >= {
        MONTHLY_ARTIFACT_PATH,
        RUN_INDEX_ARTIFACT_PATH,
    }
    for path in (MONTHLY_ARTIFACT_PATH, RUN_INDEX_ARTIFACT_PATH):
        derivation = PLANNED_DERIVATIONS[path]
        assert derivation.source == RAW_YOUTUBE_DIRECTORY
        assert derivation.source_published is False
    for path in PLANNED_DERIVATIONS:
        assert (path in DERIVATIONS) == (REPO_ROOT / path).is_file()
    assert PLANNED_DERIVATIONS[MONTHLY_ARTIFACT_PATH].columns == MONTHLY_COLUMNS
    assert PLANNED_DERIVATIONS[RUN_INDEX_ARTIFACT_PATH].columns == RUN_INDEX_COLUMNS


def test_20261206_batch_planned_derivations_are_registered() -> None:
    for path in (
        BATCH_20261206_MONTHLY_ARTIFACT_PATH,
        BATCH_20261206_RUN_INDEX_ARTIFACT_PATH,
    ):
        assert path in PLANNED_DERIVATIONS
        derivation = PLANNED_DERIVATIONS[path]
        assert derivation.source == RAW_YOUTUBE_DIRECTORY
        assert derivation.source_published is False
        assert (path in DERIVATIONS) == (REPO_ROOT / path).is_file()
    assert (
        PLANNED_DERIVATIONS[BATCH_20261206_MONTHLY_ARTIFACT_PATH].columns
        == MONTHLY_COLUMNS
    )
    assert (
        PLANNED_DERIVATIONS[BATCH_20261206_RUN_INDEX_ARTIFACT_PATH].columns
        == RUN_INDEX_COLUMNS
    )


def _batch_20261206_reproduction_fixture(tmp_path: Path) -> None:
    _batch_20261206_fixture(tmp_path)
    result = derive_batch_20261206_aggregate(tmp_path)
    write_multi_run_aggregate(result, tmp_path / BATCH_20261206_OUTPUT_DIRECTORY)


def test_20261206_batch_planned_derivations_reproduce_the_generated_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _batch_20261206_reproduction_fixture(tmp_path)
    for path in (
        BATCH_20261206_MONTHLY_ARTIFACT_PATH,
        BATCH_20261206_RUN_INDEX_ARTIFACT_PATH,
    ):
        monkeypatch.setitem(DERIVATIONS, path, PLANNED_DERIVATIONS[path])
        report = reproduce_artifact(tmp_path, path)
        assert report["status"] == STATUS_REPRODUCIBLE, report
        assert report["rows"]["derived"] is not None
        assert report["rows"]["derived"] == report["rows"]["committed"]
        assert report["rows"]["match"] is True


def test_20261206_batch_reproduction_reports_missing_raw_as_private_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _batch_20261206_reproduction_fixture(tmp_path)
    monkeypatch.setitem(
        DERIVATIONS,
        BATCH_20261206_MONTHLY_ARTIFACT_PATH,
        PLANNED_DERIVATIONS[BATCH_20261206_MONTHLY_ARTIFACT_PATH],
    )
    run_dir = (
        tmp_path
        / STUDY_DIRECTORY
        / "data"
        / "raw"
        / "youtube"
        / RUN_20261206_DELTA8_THCA
    )
    (run_dir / "payload.json").unlink()

    report = reproduce_artifact(tmp_path, BATCH_20261206_MONTHLY_ARTIFACT_PATH)

    assert report["status"] == STATUS_PRIVATE_INPUT
    assert RUN_20261206_DELTA8_THCA in report["reason"]
    assert report["rows"]["derived"] is None


def _reproduction_fixture(tmp_path: Path) -> None:
    _write_run(
        tmp_path,
        slug="delta8-thcp",
        run_id="20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja",
        query_id="delta8-thcp-liquid-ja",
        query_text="Δ8-THCP リキッド",
        records=[
            _record("video-secret-r1", "2026-01-04T10:00:00Z", "Δ8-THCP リキッド"),
            _record("video-secret-r2", "2026-02-04T10:00:00Z", "Δ8-THCP リキッド"),
        ],
    )
    result = build_multi_run_aggregate(tmp_path / STUDY_DIRECTORY, _selected(tmp_path))
    write_multi_run_aggregate(result, tmp_path / OUTPUT_DIRECTORY)


def test_the_planned_derivation_reproduces_the_generated_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _reproduction_fixture(tmp_path)
    for path in (MONTHLY_ARTIFACT_PATH, RUN_INDEX_ARTIFACT_PATH):
        monkeypatch.setitem(DERIVATIONS, path, PLANNED_DERIVATIONS[path])
        report = reproduce_artifact(tmp_path, path)
        assert report["status"] == STATUS_REPRODUCIBLE, report
        assert report["rows"]["derived"] is not None
        assert report["rows"]["derived"] == report["rows"]["committed"]
        assert report["rows"]["match"] is True


def test_reproduction_reports_a_machine_local_missing_run_as_private_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _reproduction_fixture(tmp_path)
    monkeypatch.setitem(
        DERIVATIONS, MONTHLY_ARTIFACT_PATH, PLANNED_DERIVATIONS[MONTHLY_ARTIFACT_PATH]
    )
    run_dir = (
        tmp_path
        / STUDY_DIRECTORY
        / "data"
        / "raw"
        / "youtube"
        / "20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja"
    )
    (run_dir / "payload.json").unlink()

    report = reproduce_artifact(tmp_path, MONTHLY_ARTIFACT_PATH)

    assert report["status"] == STATUS_PRIVATE_INPUT
    assert "20261115T120210Z" in report["reason"]
    assert report["rows"]["derived"] is None


def test_reproduction_reports_a_broken_run_as_undeclared(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _reproduction_fixture(tmp_path)
    monkeypatch.setitem(
        DERIVATIONS, MONTHLY_ARTIFACT_PATH, PLANNED_DERIVATIONS[MONTHLY_ARTIFACT_PATH]
    )
    run_dir = (
        tmp_path
        / STUDY_DIRECTORY
        / "data"
        / "raw"
        / "youtube"
        / "20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja"
    )
    with (run_dir / "payload.json").open("ab") as handle:
        handle.write(b" ")

    report = reproduce_artifact(tmp_path, MONTHLY_ARTIFACT_PATH)

    assert report["status"] == STATUS_UNDECLARED
    assert "SHA-256" in report["reason"]


def test_reproduction_accepts_a_clean_checkout_without_raw(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _reproduction_fixture(tmp_path)
    monkeypatch.setitem(
        DERIVATIONS, MONTHLY_ARTIFACT_PATH, PLANNED_DERIVATIONS[MONTHLY_ARTIFACT_PATH]
    )
    shutil.rmtree(tmp_path / RAW_YOUTUBE_DIRECTORY)

    report = reproduce_artifact(tmp_path, MONTHLY_ARTIFACT_PATH)

    assert report["status"] == STATUS_PRIVATE_INPUT
    assert "deliberately not published" in report["reason"]


def test_cli_defaults_target_the_candidate_form_batch() -> None:
    from processing.cli import build_parser

    args = build_parser().parse_args(["youtube-multi-run-aggregate"])

    assert args.func.__name__ == "cmd_youtube_multi_run_aggregate"
    assert args.study_dir == STUDY_DIRECTORY
    assert args.declarations_dir == DECLARATIONS_DIRECTORY
    assert args.declaration_glob == CANDIDATE_FORM_DECLARATION_GLOB
    assert args.output_dir == OUTPUT_DIRECTORY


def test_cli_defaults_target_the_20261206_batch() -> None:
    from processing.cli import build_parser

    args = build_parser().parse_args(["youtube-batch-20261206-aggregate"])

    assert args.func.__name__ == "cmd_youtube_multi_run_aggregate"
    assert args.study_dir == STUDY_DIRECTORY
    assert args.declarations_dir == DECLARATIONS_DIRECTORY
    assert args.declaration_glob == BATCH_20261206_DECLARATION_GLOB
    assert args.output_dir == BATCH_20261206_OUTPUT_DIRECTORY
