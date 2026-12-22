"""The Google Trends multi-run aggregate keeps each run separate."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from processing.google_trends_multi_run_aggregate import (
    INDEX_COLUMNS,
    WEEKLY_COLUMNS,
    AggregationError,
    build_aggregate,
    write_aggregate,
)

WINDOW = "2021-12-05_2026-11-29"
WEEKS = ("2021-12-05", "2021-12-12", "2021-12-19")


def _run(directory, *, run_id, keyword, values, query_id="q-general-ja"):
    folder = directory / "data" / "raw" / "google_trends" / run_id
    folder.mkdir(parents=True)
    record = {
        "keyword": keyword,
        "geo": "JP",
        "timeframe": "today 5-y",
        "collected_at": "2026-12-05T08:07:42.547458Z",
        "data": [
            {"date": week, "value": value}
            for week, value in zip(WEEKS, values)
        ],
    }
    (folder / "records.json").write_text(
        json.dumps(record, ensure_ascii=False), encoding="utf-8"
    )
    (folder / "run_metadata.json").write_text(
        json.dumps(
            {
                "query_provenance": {
                    "query_id": query_id,
                    "submitted_query": keyword,
                },
                "temporal_provenance": {
                    "submitted_parameters": {
                        "tool": "interest_over_time",
                        "geo": "JP",
                        "timeframe": "today 5-y",
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return {
        "run_id": run_id,
        "source_id": "google-trends",
        "artifact_type": "timeseries",
        "layer": "raw",
        "window_id": WINDOW,
        "record_count": len(values),
        "path": f"data/raw/google_trends/{run_id}/records.json",
    }


def _study(tmp_path):
    study = tmp_path / "cannabinoid-raw-collection"
    (study / "metadata").mkdir(parents=True)
    return study


def _catalog(study, entries):
    (study / "metadata" / "data-catalog.json").write_text(
        json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8"
    )
    return study


def _rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_each_run_keeps_its_own_rows_and_index(tmp_path):
    study = _study(tmp_path)
    entries = [
        _run(study, run_id="20261205T000001Z-gt", keyword="Δ8-THCB", values=[0, 40, 0]),
        _run(
            study,
            run_id="20261205T000002Z-gt",
            keyword="(6aS,9S,10aS)-HHC",
            values=[0, 20, 100],
            query_id="6as-9s-10as-hhc-general-ja",
        ),
    ]
    _catalog(study, entries)
    aggregate, weekly_path, index_path = write_aggregate(
        study, WINDOW, tmp_path / "out"
    )

    weekly = _rows(weekly_path)
    assert len(weekly) == 6
    assert list(weekly[0]) == list(WEEKLY_COLUMNS)
    assert {row["run_id"] for row in weekly} == {
        "20261205T000001Z-gt",
        "20261205T000002Z-gt",
    }
    # No row mixes runs: every value stays under the run that produced it.
    first = [row for row in weekly if row["run_id"].endswith("000001Z-gt")]
    assert [row["value"] for row in first] == ["0", "40", "0"]

    index = _rows(index_path)
    assert list(index[0]) == list(INDEX_COLUMNS)
    assert [row["run_id"] for row in index] == [
        "20261205T000001Z-gt",
        "20261205T000002Z-gt",
    ]
    hhc = index[1]
    assert hhc["keyword"] == "(6aS,9S,10aS)-HHC"
    assert hhc["weeks"] == "3"
    assert hhc["first_week"] == "2021-12-05"
    assert hhc["last_week"] == "2021-12-19"
    assert hhc["mean"] == "40.0000"
    assert hhc["peak_value"] == "100"
    assert hhc["peak_week"] == "2021-12-19"
    assert hhc["nonzero_weeks"] == "2"
    assert hhc["zero_weeks"] == "1"
    assert aggregate.weekly_count == 6


def test_comma_in_keyword_round_trips_through_csv(tmp_path):
    study = _study(tmp_path)
    entries = [
        _run(
            study,
            run_id="20261205T000003Z-gt",
            keyword="(6aR,9R,10aS)-HHC",
            values=[1, 2, 3],
        )
    ]
    _catalog(study, entries)
    _aggregate, weekly_path, _index = write_aggregate(study, WINDOW, tmp_path / "out")
    assert _rows(weekly_path)[0]["keyword"] == "(6aR,9R,10aS)-HHC"


def test_two_writes_are_byte_identical(tmp_path):
    study = _study(tmp_path)
    entries = [
        _run(study, run_id="20261205T000004Z-gt", keyword="THCA-B", values=[0, 5, 0])
    ]
    _catalog(study, entries)
    write_aggregate(study, WINDOW, tmp_path / "out")
    first = (tmp_path / "out" / "weekly_series.csv").read_bytes()
    write_aggregate(study, WINDOW, tmp_path / "out")
    assert (tmp_path / "out" / "weekly_series.csv").read_bytes() == first


def test_window_without_adopted_series_is_an_error(tmp_path):
    study = _study(tmp_path)
    entries = [
        _run(study, run_id="20261205T000005Z-gt", keyword="THCA-B", values=[0, 5, 0])
    ]
    _catalog(study, entries)
    with pytest.raises(AggregationError, match="no adopted timeseries run"):
        build_aggregate(study, "2020-01-01_2025-01-01")


def test_record_count_mismatch_writes_nothing(tmp_path):
    study = _study(tmp_path)
    entry = _run(
        study, run_id="20261205T000006Z-gt", keyword="THCA-B", values=[0, 5, 0]
    )
    entry["record_count"] = 4
    _catalog(study, [entry])
    with pytest.raises(AggregationError, match="catalog records 4 points"):
        write_aggregate(study, WINDOW, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_keyword_mismatch_is_rejected(tmp_path):
    study = _study(tmp_path)
    entry = _run(
        study, run_id="20261205T000007Z-gt", keyword="THCA-B", values=[0, 5, 0]
    )
    _catalog(study, [entry])
    metadata = study / "data" / "raw" / "google_trends" / "20261205T000007Z-gt" / "run_metadata.json"
    document = json.loads(metadata.read_text(encoding="utf-8"))
    document["query_provenance"]["submitted_query"] = "THCA"
    metadata.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(AggregationError, match="does not match the submitted query"):
        build_aggregate(study, WINDOW)


def test_out_of_range_value_is_rejected(tmp_path):
    study = _study(tmp_path)
    entries = [
        _run(study, run_id="20261205T000008Z-gt", keyword="THCA-B", values=[0, 101, 0])
    ]
    _catalog(study, entries)
    with pytest.raises(AggregationError, match="outside 0-100"):
        build_aggregate(study, WINDOW)


def test_planned_derivations_cover_both_artifacts():
    from processing.google_trends_multi_run_aggregate import (
        DEFAULT_OUTPUT_DIRECTORY,
    )
    from processing.reproduce import DERIVATIONS, PLANNED_DERIVATIONS

    weekly = f"{DEFAULT_OUTPUT_DIRECTORY}/weekly_series.csv"
    index = f"{DEFAULT_OUTPUT_DIRECTORY}/run_index.csv"
    planned = PLANNED_DERIVATIONS
    assert weekly in planned and index in planned
    assert planned[weekly].kind == "google-trends-multi-run-series"
    assert planned[index].kind == "google-trends-multi-run-index"
    assert planned[weekly].source == (
        "datasets/cannabinoid-raw-collection/metadata/data-catalog.json"
    )
    for path in (weekly, index):
        assert (path in DERIVATIONS) == (Path(path).is_file())


def test_missing_raw_file_is_an_error(tmp_path):
    study = _study(tmp_path)
    entry = _run(
        study, run_id="20261205T000009Z-gt", keyword="THCA-B", values=[0, 5, 0]
    )
    _catalog(study, [entry])
    (study / entry["path"]).unlink()
    with pytest.raises(AggregationError, match="record is missing"):
        build_aggregate(study, WINDOW)
