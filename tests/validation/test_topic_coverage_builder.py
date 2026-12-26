"""Focused tests for the deterministic topic × platform coverage builder.

The schema contract tests live in ``test_topic_platform_coverage.py``; this
module pins the metadata-only derivation, query-level grain and the source
status distinctions used by the committed snapshot.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict

import pytest
from pathlib import Path
import shutil

from validation.cli import main
from validation.core import validate_document
from validation.schema_registry import get_schema
from validation.schemas.topic_coverage import (
    TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID,
    TOPIC_PLATFORM_COVERAGE_SCHEMA_ID,
)
from validation.topic_coverage import (
    DEFAULT_AS_OF_DATE,
    DEFAULT_MATRIX_PATH,
    STUDY_ID,
    build_topic_platform_coverage_matrix,
    derive_progress_state,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

LEGACY_12M_COMPOUNDS = {
    "compound_cbd",
    "compound_cbg",
    "compound_cbn",
    "compound_crdp",
    "compound_hhc",
    "compound_hhch",
    "compound_thc",
    "compound_thch",
}

X_DOCUMENTED_COMPOUNDS = {
    "compound_cbd",
    "compound_cbg",
    "compound_hhc",
    "compound_thc",
    "compound_thc_o",
    "compound_thch",
    "compound_thcv",
}


def _matrix() -> dict:
    return build_topic_platform_coverage_matrix(REPO_ROOT)


def _cells_by_key(matrix: dict) -> dict[tuple, dict]:
    return {
        (
            cell["compound_id"],
            cell["source_id"],
            cell["attribute_id"],
            cell["query_id"],
        ): cell
        for cell in matrix["cells"]
    }


def _query_registry() -> list[dict]:
    return json.loads(
        (REPO_ROOT / "metadata/queries/query-registry.json").read_text(
            encoding="utf-8"
        )
    )["queries"]


def test_builder_is_deterministic_and_matches_committed_snapshot():
    first = _matrix()
    second = _matrix()
    assert first == second

    snapshot_path = REPO_ROOT / DEFAULT_MATRIX_PATH
    assert snapshot_path.is_file()
    assert json.loads(snapshot_path.read_text(encoding="utf-8")) == first

    result = validate_document(
        first, get_schema(TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID)
    )
    assert result.valid is True, result.errors
    for cell in first["cells"]:
        cell_result = validate_document(
            cell, get_schema(TOPIC_PLATFORM_COVERAGE_SCHEMA_ID)
        )
        assert cell_result.valid is True, cell_result.errors

    assert first["schema_id"] == TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID
    assert first["study_id"] == STUDY_ID
    assert first["as_of_date"] == DEFAULT_AS_OF_DATE
    assert first["query_registry_ref"] == "metadata/queries/query-registry.json"
    assert first["taxonomy_ref"] == "metadata/taxonomy/compound-taxonomy.skos.jsonld"
    assert {entry["source_id"] for entry in first["source_design_refs"]} == {
        "google-trends",
        "x",
        "youtube",
    }
    assert all(entry["ref"] for entry in first["source_design_refs"])


def test_cells_reconcile_to_registry_and_source_design():
    matrix = _matrix()
    queries = _query_registry()
    active_general = [
        query
        for query in queries
        if query.get("status") == "active"
        and query.get("intent_id") == "compound_general"
    ]
    active_liquid = [
        query
        for query in queries
        if query.get("status") == "active"
        and query.get("intent_id") == "product_liquid"
    ]
    registered_compounds = {
        query["compound_id"] for query in active_general + active_liquid
    }
    assert len(registered_compounds) == 63
    assert len(active_general) == 65
    assert len(active_liquid) == 64

    counts = Counter(
        (cell["source_id"], cell["attribute_id"])
        for cell in matrix["cells"]
    )
    assert counts == {
        ("google-trends", "google-trends-12m"): len(active_general),
        ("google-trends", "google-trends-5y"): len(active_general),
        ("youtube", "youtube-product-liquid"): len(active_liquid),
        ("x", "x-compound-general"): len(active_general),
    }
    assert len(matrix["cells"]) == 259

    query_by_id = {query["query_id"]: query for query in queries}
    keys = set()
    for cell in matrix["cells"]:
        key = (
            cell["compound_id"],
            cell["source_id"],
            cell["attribute_id"],
            cell["query_id"],
        )
        assert key not in keys
        keys.add(key)
        query = query_by_id[cell["query_id"]]
        assert query["compound_id"] == cell["compound_id"]
        assert query["status"] == "active"
        expected_intent = (
            "product_liquid"
            if cell["source_id"] == "youtube"
            else "compound_general"
        )
        assert query["intent_id"] == expected_intent
        assert cell["design_state"] == "in_scope"

    # Multi-query compounds stay split by exact query ID, not collapsed.
    cells = _cells_by_key(matrix)
    cbx_general = sorted(
        query["query_id"]
        for query in active_general
        if query["compound_id"] == "compound_cbx"
    )
    assert len(cbx_general) == 3
    for attribute_id in (
        "google-trends-12m",
        "google-trends-5y",
        "x-compound-general",
    ):
        source_id = "google-trends" if attribute_id.startswith("google") else "x"
        for query_id in cbx_general:
            assert ("compound_cbx", source_id, attribute_id, query_id) in cells

    thcnm_liquid = sorted(
        query["query_id"]
        for query in active_liquid
        if query["compound_id"] == "compound_thcnm"
    )
    assert thcnm_liquid == ["tha-liquid-ja", "thcnm-liquid-ja"]
    for query_id in thcnm_liquid:
        assert (
            "compound_thcnm",
            "youtube",
            "youtube-product-liquid",
            query_id,
        ) in cells


def test_catalog_adopted_counts_and_raw_only_legacy_not_adopted():
    cells = _cells_by_key(_matrix())
    gt_12m = [cell for cell in cells.values() if cell["attribute_id"] == "google-trends-12m"]
    gt_5y = [cell for cell in cells.values() if cell["attribute_id"] == "google-trends-5y"]
    assert sum(cell["progress_state"] == "covered" for cell in gt_12m) == 23
    assert sum(cell["progress_state"] == "covered" for cell in gt_5y) == 49

    query_by_id = {query["query_id"]: query for query in _query_registry()}
    for compound_id in LEGACY_12M_COMPOUNDS:
        general_queries = [
            query
            for query in query_by_id.values()
            if query["compound_id"] == compound_id
            and query["status"] == "active"
            and query["intent_id"] == "compound_general"
        ]
        assert len(general_queries) == 1
        cell = cells[
            (
                compound_id,
                "google-trends",
                "google-trends-12m",
                general_queries[0]["query_id"],
            )
        ]
        assert cell["progress_state"] == "reconciliation_required"
        assert any(
            attempt["adoption_state"] == "raw_only_legacy"
            and attempt["study_relation"] == "cross_study_candidate"
            and attempt["design_match"] == "unknown"
            for attempt in cell["attempts"]
        )
        assert not any(
            attempt["adoption_state"] == "adopted"
            for attempt in cell["attempts"]
        )

    # The eight inherited raw-only legacy topics stay distinct from the two
    # CBX disambiguation legacy query cells (both are cross-study candidates).
    legacy_attempts = [
        attempt
        for cell in cells.values()
        for attempt in cell["attempts"]
        if attempt["adoption_state"] == "raw_only_legacy"
    ]
    inherited = [
        attempt
        for attempt in legacy_attempts
        if attempt["source_study_id"] == "cannabinoid-multi-trends"
    ]
    assert len(inherited) == 8
    assert len(legacy_attempts) == 10

    # The extra CBX general queries are also not collapsed into the canonical
    # CBX cell: their 12m legacy run stays reconciliation-required and their
    # 5y cells are covered by the current-study runs.
    assert cells[
        ("compound_cbx", "google-trends", "google-trends-12m", "cbx-cannabinoid-ja")
    ]["progress_state"] == "reconciliation_required"
    assert cells[
        ("compound_cbx", "google-trends", "google-trends-12m", "cbx-cannabis-ja")
    ]["progress_state"] == "reconciliation_required"
    for query_id, run_id in (
        ("cbx-cannabinoid-ja", "20261222T134738Z-google-trends-cbx-cannabinoid-ja-5y"),
        ("cbx-cannabis-ja", "20261222T134746Z-google-trends-cbx-cannabis-ja-5y"),
    ):
        cell = cells[
            ("compound_cbx", "google-trends", "google-trends-5y", query_id)
        ]
        assert cell["progress_state"] == "covered"
        assert [attempt["run_id"] for attempt in cell["attempts"]] == [run_id]
        assert cell["attempts"][0]["adoption_state"] == "adopted"


def test_youtube_seven_no_videos_and_two_partial_stay_distinct():
    cells = _cells_by_key(_matrix())
    yt_cells = [
        cell
        for cell in cells.values()
        if cell["source_id"] == "youtube"
        and cell["attribute_id"] == "youtube-product-liquid"
    ]
    assert len(yt_cells) == 64
    progress = Counter(cell["progress_state"] for cell in yt_cells)
    assert progress == {
        "covered": 55,
        "partial": 2,
        "reinvestigation_needed": 7,
    }
    assert progress.get("unperformed", 0) == 0

    partial_cells = {
        cell["query_id"]: cell
        for cell in yt_cells
        if cell["progress_state"] == "partial"
    }
    assert set(partial_cells) == {"cbe-liquid-ja", "cbl-liquid-ja"}
    for cell in partial_cells.values():
        assert any(
            attempt["adoption_state"] == "adopted_partial"
            and attempt["source_status_raw"] == "partial"
            for attempt in cell["attempts"]
        )

    no_videos = [
        cell
        for cell in yt_cells
        if cell["progress_state"] == "reinvestigation_needed"
    ]
    assert len(no_videos) == 7
    assert {cell["query_id"] for cell in no_videos} == {
        "6ar-9r-10as-hhc-liquid-ja",
        "6ar-9s-10as-hhc-liquid-ja",
        "6as-9r-10ar-hhc-liquid-ja",
        "6as-9r-10as-hhc-liquid-ja",
        "6as-9s-10ar-hhc-liquid-ja",
        "6as-9s-10as-hhc-liquid-ja",
        "delta7-thc-liquid-ja",
    }
    for cell in no_videos:
        assert len(cell["attempts"]) == 1
        attempt = cell["attempts"][0]
        assert attempt["source_outcome"] == "NO_VIDEOS"
        assert attempt["adoption_state"] == "not_adopted"
        assert attempt["retention_state"] == "not_repository_retained"


def test_x_seven_documented_vs_fifty_six_unperformed_topics():
    matrix = _matrix()
    x_cells = [
        cell
        for cell in matrix["cells"]
        if cell["source_id"] == "x"
        and cell["attribute_id"] == "x-compound-general"
    ]
    assert len(x_cells) == 65

    documented = [
        cell for cell in x_cells if cell["progress_state"] == "reconciliation_required"
    ]
    assert {cell["compound_id"] for cell in documented} == X_DOCUMENTED_COMPOUNDS
    assert len(documented) == 7
    for cell in documented:
        assert cell["progress_state"] == "reconciliation_required"
        assert len(cell["attempts"]) == 1
        attempt = cell["attempts"][0]
        assert attempt["adoption_state"] == "source_recorded_unverified"
        assert attempt["run_id"] is None
        assert attempt["source_outcome"] == "unknown"
        assert attempt["study_relation"] == "current_study"
        assert attempt["design_match"] == "unknown"
        assert attempt["retention_state"] == "not_repository_retained"
        assert any("README.md#L" in ref for ref in cell["evidence_refs"])

    unperformed = [
        cell for cell in x_cells if cell["progress_state"] == "unperformed"
    ]
    assert len(unperformed) == 58
    assert len({cell["compound_id"] for cell in unperformed}) == 56
    assert all(not cell["attempts"] for cell in unperformed)
    assert not any(
        cell["progress_state"] in {"covered", "partial"} for cell in x_cells
    )

    # CBX's three compound_general query cells are all unperformed on X, so
    # 56 unperformed topics expand to 58 unperformed query cells.
    cbx_x = [cell for cell in x_cells if cell["compound_id"] == "compound_cbx"]
    assert len(cbx_x) == 3
    assert all(cell["progress_state"] == "unperformed" for cell in cbx_x)


def test_documented_no_data_and_http_429_remain_distinct():
    cells = _cells_by_key(_matrix())
    outcomes = [
        attempt["source_outcome"]
        for cell in cells.values()
        for attempt in cell["attempts"]
    ]
    assert "observed_zero" not in outcomes
    assert "NO_DATA" in outcomes
    assert "NO_VIDEOS" in outcomes
    assert "HTTP_429" in outcomes
    assert {"NO_DATA", "NO_VIDEOS", "HTTP_429"} <= set(outcomes)

    no_data_cell = cells[
        ("compound_10_oh_hhc", "google-trends", "google-trends-12m", "10-oh-hhc-general-ja")
    ]
    assert no_data_cell["progress_state"] == "reinvestigation_needed"
    assert any(
        attempt["source_outcome"] == "NO_DATA"
        and attempt["adoption_state"] == "not_adopted"
        and attempt["run_id"] is None
        for attempt in no_data_cell["attempts"]
    )

    http_only_compounds = {"compound_6ar_9r_10as_hhc", "compound_delta9_thcp"}
    for compound_id in http_only_compounds:
        query = next(
            query
            for query in _query_registry()
            if query["compound_id"] == compound_id
            and query["status"] == "active"
            and query["intent_id"] == "compound_general"
        )
        cell = cells[
            (
                compound_id,
                "google-trends",
                "google-trends-5y",
                query["query_id"],
            )
        ]
        assert cell["progress_state"] == "reconciliation_required"
        assert [attempt["source_outcome"] for attempt in cell["attempts"]] == [
            "HTTP_429"
        ]
        assert cell["attempts"][0]["adoption_state"] == "not_adopted"


def test_cross_study_candidate_never_counts_as_current_coverage():
    attempt = {
        "source_study_id": "another-study",
        "run_id": "20260101T000000Z-other",
        "source_outcome": "observed_nonzero",
        "adoption_state": "adopted",
        "source_status_raw": "success",
        "study_relation": "cross_study_candidate",
        "design_match": "matches",
        "window_id": "2021-01-01_2026-01-01",
        "observation_unit": "weekly-relative-index",
        "retention_state": "git_tracked",
        "evidence_ref": "metadata/example.json",
    }
    assert derive_progress_state("in_scope", [attempt]) == "reconciliation_required"

    mismatched = dict(attempt, study_relation="current_study", design_match="different_design")
    assert derive_progress_state("in_scope", [mismatched]) == "reconciliation_required"

    cells = _cells_by_key(_matrix())
    for cell in cells.values():
        has_cross_study = any(
            attempt["study_relation"] == "cross_study_candidate"
            for attempt in cell["attempts"]
        )
        if has_cross_study:
            assert cell["progress_state"] not in {"covered", "partial"}
            assert not any(
                attempt["study_relation"] == "current_study"
                and attempt["adoption_state"] in {"adopted", "adopted_partial"}
                for attempt in cell["attempts"]
            )


def test_snapshot_contains_no_raw_payload_references_or_newlines():
    matrix = _matrix()
    forbidden = (
        "payload.json",
        "comparison.json",
        "records_",
        "records.json",
        ".csv",
    )
    for cell in matrix["cells"]:
        for ref in cell["evidence_refs"]:
            assert "\n" not in ref
            assert not any(token in ref for token in forbidden), ref
        for attempt in cell["attempts"]:
            ref = attempt["evidence_ref"]
            assert "\n" not in ref
            assert not any(token in ref for token in forbidden), ref
            for key in ("source_status_raw", "window_id", "observation_unit"):
                value = attempt[key]
                if isinstance(value, str):
                    assert "\n" not in value
    # Only run_metadata.json files under data/raw are referenced.
    raw_refs = [
        ref
        for cell in matrix["cells"]
        for ref in cell["evidence_refs"]
        if "/data/raw/" in ref
    ]
    assert raw_refs
    assert all(ref.endswith("/run_metadata.json") for ref in raw_refs)


def test_builder_rejects_an_unsupported_study_id():
    with pytest.raises(ValueError, match="supports only"):
        build_topic_platform_coverage_matrix(
            REPO_ROOT, study_id="another-study"
        )


def test_new_topic_and_shared_source_design_extend_the_matrix(tmp_path):
    """A new topic and a new shared source design are declaration-only adds.

    The builder must not treat the current 63 topics or the four current
    platform attributes as a cap: registering an active topic adds its cells
    under every declared design, and adding an active coverage source design
    adds its own cells without editing the builder.
    """

    root = tmp_path / "repo"
    study_rel = "datasets/cannabinoid-raw-collection"
    (root / "metadata/studies").mkdir(parents=True)
    (root / "metadata/taxonomy").mkdir(parents=True)
    shutil.copytree(REPO_ROOT / "metadata/queries", root / "metadata/queries")
    shutil.copy(
        REPO_ROOT / "metadata/studies/study-registry.json",
        root / "metadata/studies/study-registry.json",
    )
    shutil.copy(
        REPO_ROOT / "metadata/taxonomy/compound-taxonomy.skos.jsonld",
        root / "metadata/taxonomy/compound-taxonomy.skos.jsonld",
    )
    study = root / study_rel
    (study / "metadata").mkdir(parents=True)
    for name in ("query-design.json",):
        shutil.copy(
            REPO_ROOT / study_rel / "metadata" / name,
            study / "metadata" / name,
        )
    methodology_text = (
        REPO_ROOT / study_rel / "methodology.md"
    ).read_text(encoding="utf-8").replace(
        "raw-only legacy", "データなし"
    )
    (study / "methodology.md").write_text(methodology_text, encoding="utf-8")
    shutil.copy(REPO_ROOT / study_rel / "README.md", study / "README.md")
    (study / "metadata/data-catalog.json").write_text(
        json.dumps({"entries": []}), encoding="utf-8"
    )

    registry_path = root / "metadata/queries/query-registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry["queries"].extend(
        [
            {
                "query_id": "probe-general-ja",
                "compound_id": "compound_probe",
                "intent_id": "compound_general",
                "language": "ja",
                "canonical_text": "PROBE",
                "status": "active",
            },
            {
                "query_id": "probe-liquid-ja",
                "compound_id": "compound_probe",
                "intent_id": "product_liquid",
                "language": "ja",
                "canonical_text": "PROBE リキッド",
                "status": "active",
            },
        ]
    )
    registry_path.write_text(json.dumps(registry), encoding="utf-8")

    taxonomy_path = root / "metadata/taxonomy/compound-taxonomy.skos.jsonld"
    taxonomy = json.loads(taxonomy_path.read_text(encoding="utf-8"))
    taxonomy["@graph"].append(
        {
            "@id": "jptr:compound-probe",
            "@type": "skos:Concept",
            "skos:inScheme": "jptr:compound-taxonomy",
            "skos:broader": "jptr:compound-major",
            "skos:prefLabel": [
                {"@value": "Probe compound", "@language": "en"}
            ],
            "skos:notation": "compound_probe",
        }
    )
    taxonomy_path.write_text(json.dumps(taxonomy), encoding="utf-8")

    design_path = study / "metadata/query-design.json"
    design_document = json.loads(design_path.read_text(encoding="utf-8"))
    design_document["coverage_source_designs"].append(
        {
            "design_id": "probe-platform-shared-target",
            "source_id": "probe-platform",
            "status": "active",
            "query_intent_id": "compound_general",
            "coverage_unit": "query_id",
            "design_ref": f"{study_rel}/methodology.md",
            "rationale": "Synthetic shared source design for the extensibility check.",
            "attributes": [
                {
                    "attribute_id": "probe-platform-trend",
                    "source_timeframe": None,
                    "observation_unit": "probe-index",
                    "retention_state": "not_repository_retained",
                }
            ],
        }
    )
    design_path.write_text(json.dumps(design_document), encoding="utf-8")

    with (study / "methodology.md").open("a", encoding="utf-8") as handle:
        handle.write(
            "\n| 64 | PROBE | `compound_probe` | minor | `PROBE` | "
            "`probe-general-ja` | `NO_DATA` | `NO_DATA` | 設計外 |\n"
        )
    with (study / "README.md").open("a", encoding="utf-8") as handle:
        handle.write(
            "\n| PROBE | `compound_probe` | `PROBE` — `probe-general-ja` | "
            "`PROBE リキッド` — `probe-liquid-ja` | GT 12m NO_DATA・5y "
            "NO_DATA／YouTube ✅／X 未実施 |\n"
        )

    matrix = build_topic_platform_coverage_matrix(root)
    cells = _cells_by_key(matrix)
    # 259 baseline cells + 4 cells for the new topic under existing designs
    # + 66 cells for the new shared design over every active general query.
    assert len(matrix["cells"]) == 329
    assert (
        "compound_probe",
        "google-trends",
        "google-trends-12m",
        "probe-general-ja",
    ) in cells
    assert (
        "compound_probe",
        "google-trends",
        "google-trends-5y",
        "probe-general-ja",
    ) in cells
    assert (
        "compound_probe",
        "x",
        "x-compound-general",
        "probe-general-ja",
    ) in cells
    assert (
        "compound_probe",
        "youtube",
        "youtube-product-liquid",
        "probe-liquid-ja",
    ) in cells
    new_design_cells = [
        cell
        for cell in matrix["cells"]
        if cell["source_id"] == "probe-platform"
    ]
    assert len(new_design_cells) == 66
    assert all(cell["design_state"] == "in_scope" for cell in new_design_cells)
    assert all(cell["progress_state"] == "unperformed" for cell in new_design_cells)
    assert all(cell["attempts"] == [] for cell in new_design_cells)
    assert (
        "compound_cbd",
        "probe-platform",
        "probe-platform-trend",
        "cbd-general-ja",
    ) in cells
    assert {entry["source_id"] for entry in matrix["source_design_refs"]} == {
        "google-trends",
        "x",
        "youtube",
        "probe-platform",
    }
    assert len({cell["compound_id"] for cell in matrix["cells"]}) == 64


def test_cli_regenerates_the_committed_snapshot(tmp_path):
    snapshot_path = REPO_ROOT / DEFAULT_MATRIX_PATH
    output = tmp_path / "topic-platform-coverage-matrix.json"
    exit_code = main(
        [
            "build-topic-coverage",
            "--repo-root",
            str(REPO_ROOT),
            "--output",
            str(output),
        ]
    )
    assert exit_code == 0
    assert output.read_text(encoding="utf-8") == snapshot_path.read_text(
        encoding="utf-8"
    )
