"""Aggregate the adopted single-series Google Trends runs of one window.

The publication pages cite one run per compound (:mod:`processing.gt_statist
ics`), so nothing in the pipeline exposed the weekly series of a *batch* of
runs.  This module reads the committed catalog, takes every adopted
``timeseries`` artifact of one ``window_id``, and writes two processed tables.

Rules
-----
- Selection comes from ``metadata/data-catalog.json``, never from a directory
  scan.  A raw directory that the catalog does not name is not aggregated, and
  a catalog entry whose raw file is absent fails the run instead of being
  skipped.
- Every row keeps its ``run_id``.  Each series is normalised to its own peak
  (=100), so values are never summed or averaged across runs; the run index
  reports per-run statistics only.
- The record file is checked against the catalog (``record_count``) and the run
  metadata (query text, geo, timeframe).  A mismatch writes nothing.
- Output order is fixed (runs by ``run_id``, weeks in series order), so the
  same inputs produce byte-identical CSV files.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = "google-trends-multi-run-aggregate-v1"

WEEKLY_COLUMNS = (
    "run_id",
    "query_id",
    "keyword",
    "geo",
    "timeframe",
    "window_id",
    "week_start",
    "value",
)
INDEX_COLUMNS = (
    "run_id",
    "query_id",
    "keyword",
    "weeks",
    "first_week",
    "last_week",
    "mean",
    "peak_value",
    "peak_week",
    "nonzero_weeks",
    "zero_weeks",
    "collected_at",
)


class AggregationError(ValueError):
    """The batch cannot be aggregated reproducibly."""


@dataclass(frozen=True)
class AggregatedRun:
    run_id: str
    query_id: str
    keyword: str
    weeks: int


@dataclass(frozen=True)
class MultiRunAggregate:
    window_id: str
    runs: tuple[AggregatedRun, ...]
    weekly_rows: tuple[dict[str, str], ...]
    index_rows: tuple[dict[str, str], ...]

    @property
    def weekly_count(self) -> int:
        return len(self.weekly_rows)


def _read_json(path: Path, *, label: str):
    try:
        with Path(path).open(encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as error:
        raise AggregationError(f"{label} is missing: {path}") from error
    except json.JSONDecodeError as error:
        raise AggregationError(f"{label} is not valid JSON: {path}") from error


def _catalog_series_entries(catalog: dict, window_id: str) -> list[dict]:
    entries = catalog.get("entries")
    if not isinstance(entries, list):
        raise AggregationError("catalog has no entries list")
    selected = [
        entry
        for entry in entries
        if isinstance(entry, dict)
        and entry.get("source_id") == "google-trends"
        and entry.get("artifact_type") == "timeseries"
        and entry.get("layer") == "raw"
        and entry.get("window_id") == window_id
    ]
    if not selected:
        raise AggregationError(f"no adopted timeseries run for window {window_id}")
    seen: dict[str, str] = {}
    for entry in selected:
        run_id = str(entry.get("run_id") or "")
        if not run_id:
            raise AggregationError("catalog entry has no run_id")
        path = str(entry.get("path") or "")
        if not path:
            raise AggregationError(f"{run_id}: catalog entry has no path")
        if run_id in seen:
            raise AggregationError(
                f"{run_id}: catalog names two timeseries artifacts " f"({seen[run_id]}, {path})"
            )
        seen[run_id] = path
    return sorted(selected, key=lambda entry: str(entry["run_id"]))


def _series_points(record: dict, *, run_id: str) -> list[dict]:
    points = record.get("data")
    if not isinstance(points, list):
        raise AggregationError(f"{run_id}: record has no data series")
    previous = None
    for point in points:
        if not isinstance(point, dict):
            raise AggregationError(f"{run_id}: series point is not an object")
        week = str(point.get("date") or "")
        value = point.get("value")
        if not week:
            raise AggregationError(f"{run_id}: series point has no date")
        if previous is not None and week <= previous:
            raise AggregationError(
                f"{run_id}: series dates are not strictly increasing at {week}"
            )
        previous = week
        if isinstance(value, bool) or not isinstance(value, int):
            raise AggregationError(f"{run_id}: value at {week} is not an integer")
        if not 0 <= value <= 100:
            raise AggregationError(f"{run_id}: value at {week} is outside 0-100")
    return points


def _run_rows(study_dir: Path, entry: dict, window_id: str):
    run_id = str(entry["run_id"])
    relative = Path(str(entry["path"]))
    record_path = Path(study_dir) / relative
    record = _read_json(record_path, label=f"{run_id} record")
    metadata_path = record_path.parent / "run_metadata.json"
    metadata = _read_json(metadata_path, label=f"{run_id} run_metadata")

    query = metadata.get("query_provenance") or {}
    temporal = metadata.get("temporal_provenance") or {}
    submitted = temporal.get("submitted_parameters") or {}
    query_id = str(query.get("query_id") or "")
    keyword = str(record.get("keyword") or "")
    geo = str(record.get("geo") or "")
    timeframe = str(record.get("timeframe") or "")
    collected_at = str(record.get("collected_at") or "")
    if not query_id:
        raise AggregationError(f"{run_id}: run metadata has no query_id")
    if keyword != str(query.get("submitted_query") or ""):
        raise AggregationError(
            f"{run_id}: record keyword {keyword!r} does not match the submitted query"
        )
    if timeframe != str(submitted.get("timeframe") or ""):
        raise AggregationError(
            f"{run_id}: record timeframe {timeframe!r} does not match the run metadata"
        )
    if geo != str(submitted.get("geo") or ""):
        raise AggregationError(
            f"{run_id}: record geo {geo!r} does not match the run metadata"
        )

    points = _series_points(record, run_id=run_id)
    expected = entry.get("record_count")
    if expected is not None and int(expected) != len(points):
        raise AggregationError(
            f"{run_id}: catalog records {expected} points, series has {len(points)}"
        )

    weekly = [
        {
            "run_id": run_id,
            "query_id": query_id,
            "keyword": keyword,
            "geo": geo,
            "timeframe": timeframe,
            "window_id": window_id,
            "week_start": str(point["date"]),
            "value": str(point["value"]),
        }
        for point in points
    ]
    values = [point["value"] for point in points]
    peak_value = max(values)
    peak_week = next(
        str(point["date"]) for point in points if point["value"] == peak_value
    )
    index_row = {
        "run_id": run_id,
        "query_id": query_id,
        "keyword": keyword,
        "weeks": str(len(points)),
        "first_week": str(points[0]["date"]),
        "last_week": str(points[-1]["date"]),
        "mean": f"{sum(values) / len(values):.4f}",
        "peak_value": str(peak_value),
        "peak_week": peak_week,
        "nonzero_weeks": str(sum(1 for value in values if value)),
        "zero_weeks": str(sum(1 for value in values if not value)),
        "collected_at": collected_at,
    }
    run = AggregatedRun(
        run_id=run_id, query_id=query_id, keyword=keyword, weeks=len(points)
    )
    return run, weekly, index_row


def build_aggregate(study_dir, window_id: str) -> MultiRunAggregate:
    study_dir = Path(study_dir)
    catalog = _read_json(
        study_dir / "metadata" / "data-catalog.json", label="catalog"
    )
    entries = _catalog_series_entries(catalog, window_id)
    runs: list[AggregatedRun] = []
    weekly_rows: list[dict[str, str]] = []
    index_rows: list[dict[str, str]] = []
    for entry in entries:
        run, weekly, index_row = _run_rows(study_dir, entry, window_id)
        runs.append(run)
        weekly_rows.extend(weekly)
        index_rows.append(index_row)
    return MultiRunAggregate(
        window_id=window_id,
        runs=tuple(runs),
        weekly_rows=tuple(weekly_rows),
        index_rows=tuple(index_rows),
    )


DEFAULT_OUTPUT_DIRECTORY = (
    "datasets/cannabinoid-raw-collection/data/processed/"
    "google_trends_2021-12-05_2026-11-29"
)
DEFAULT_WINDOW_ID = "2021-12-05_2026-11-29"


def _write_csv(path: Path, columns: tuple[str, ...], rows) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(columns), lineterminator="\n"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def write_aggregate(study_dir, window_id: str, output_dir):
    aggregate = build_aggregate(study_dir, window_id)
    output_dir = Path(output_dir)
    weekly = _write_csv(output_dir / "weekly_series.csv", WEEKLY_COLUMNS, aggregate.weekly_rows)
    index = _write_csv(output_dir / "run_index.csv", INDEX_COLUMNS, aggregate.index_rows)
    return aggregate, weekly, index
