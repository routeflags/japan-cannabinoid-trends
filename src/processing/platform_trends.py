"""Build the cross-platform cannabinoid trend dataset (Google Trends + YouTube).

The release dataset answers a dataset-level research question:

*How do cannabinoid-related domestic trend observations differ across
platforms?*

X is deliberately excluded from this release slice by owner decision
(2026-10-15).  Social per-post data remains outside the release dataset; this
builder only reads committed Google Trends summary evidence and the committed
YouTube adoption declaration.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

__all__ = [
    "OBSERVATION_COLUMNS",
    "COVERAGE_COLUMNS",
    "METRIC_COLUMNS",
    "RUN_INDEX_COLUMNS",
    "build_platform_trends",
]


OBSERVATION_COLUMNS = (
    "observation_id",
    "compound",
    "compound_id",
    "platform",
    "source",
    "metric",
    "unit",
    "period_start",
    "period_end",
    "granularity",
    "value",
    "status",
    "query_id",
    "query_text",
    "run_id",
    "collection_method",
    "observation_scope",
    "provenance_ref",
    "limitations",
)

COVERAGE_COLUMNS = (
    "compound",
    "compound_id",
    "platform",
    "status",
    "metric_available",
    "unit",
    "run_count",
    "latest_run_id",
    "period_start",
    "period_end",
    "publication_eligible",
    "notes",
)

METRIC_COLUMNS = (
    "metric",
    "unit",
    "platform",
    "meaning",
    "comparable_across_platforms",
    "evidence_level",
    "limitations",
)

RUN_INDEX_COLUMNS = (
    "run_id",
    "source",
    "platform",
    "study_id",
    "collector",
    "query_id",
    "query_text",
    "collection_timestamp",
    "request_parameters",
    "observed_period_start",
    "observed_period_end",
    "processed_artifact",
    "provenance_ref",
    "publication_status",
)

DATASET_ID = "cannabinoid-platform-trends"
STUDY_ID = "cannabinoid-raw-collection"
GT_SUMMARY = "docs/audits/gt-summary.json"
YOUTUBE_DECLARATION = "metadata/provenance/declarations/20261015-youtube-csv-adoption.json"
QUERY_REGISTRY = "metadata/queries/query-registry.json"
QUERY_DESIGN = f"datasets/{STUDY_ID}/metadata/query-design.json"
GT_RAW_ROOT = f"datasets/{STUDY_ID}/data/raw/google_trends"
PROCESSED_OBSERVATIONS_REF = (
    f"datasets/{STUDY_ID.replace('-raw-collection', '-platform-trends')}"
    "/data/processed/trend_observations.csv"
)
PRODUCT_SCALE_METRICS = {
    "today 5-y": (
        "common_scale_relative_interest_mean_5y",
        "5-year",
    ),
    "today 12-m": (
        "common_scale_relative_interest_mean_12m",
        "12-month",
    ),
}
COMMON_SCALE_UNIT = "google_trends_common_scale_index_0_100_mean"


@dataclass(frozen=True)
class QueryInfo:
    query_id: str
    compound_id: str
    canonical_text: str


def _read_json(repo_root: Path, relative: str) -> dict:
    return json.loads((repo_root / relative).read_text(encoding="utf-8"))


def _write_csv(path: Path, columns: tuple[str, ...], rows: Iterable[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


def _queries(repo_root: Path) -> tuple[dict[str, QueryInfo], dict[str, QueryInfo]]:
    by_id: dict[str, QueryInfo] = {}
    general_by_compound: dict[str, QueryInfo] = {}
    for entry in _read_json(repo_root, QUERY_REGISTRY)["queries"]:
        info = QueryInfo(
            query_id=entry["query_id"],
            compound_id=entry["compound_id"],
            canonical_text=entry["canonical_text"],
        )
        by_id[info.query_id] = info
        if info.query_id.endswith("-general-ja"):
            compound = info.query_id[: -len("-general-ja")].upper().replace("-", "-")
            general_by_compound[compound] = info
    return by_id, general_by_compound


def _compound_from_query_id(query_id: str) -> str:
    suffixes = ("-liquid-ja", "-general-ja", "-oil-ja", "-cannabinoid-ja", "-cannabis-ja")
    for suffix in suffixes:
        if query_id.endswith(suffix):
            return query_id[: -len(suffix)].upper()
    return query_id.split("-", 1)[0].upper()


def _period_from_gt(entry: dict) -> tuple[str, str, str]:
    period = entry.get("stats", {}).get("data_period")
    if isinstance(period, str):
        match = re.match(r"^([0-9]{4}-[0-9]{2}-[0-9]{2})\s+〜\s+([0-9]{4}-[0-9]{2}-[0-9]{2})$", period)
        if match:
            return match.group(1), match.group(2), "week"
    return "", "", "week"


def _status_for_value(value: object) -> str:
    try:
        return "observed_nonzero" if float(value) != 0.0 else "observed_zero"
    except (TypeError, ValueError):
        return "missing"


def _metric_rows() -> list[dict[str, str]]:
    return [
        {
            "metric": "relative_interest_mean_5y",
            "unit": "google_trends_index_0_100_mean",
            "platform": "google_trends",
            "meaning": "Mean of weekly Google Trends relative interest values in the available 5-year run.",
            "comparable_across_platforms": "no",
            "evidence_level": "derived",
            "limitations": (
                "Google Trends values are source-normalized relative indices, not "
                "absolute search volume. Each run is normalized to its own peak, "
                "so a mean is not comparable between compounds either; use the "
                "common-scale comparison runs for that."
            ),
        },
        {
            "metric": "relative_interest_peak_value",
            "unit": "google_trends_index_0_100",
            "platform": "google_trends",
            "meaning": "Maximum weekly Google Trends relative interest value in the available 5-year run.",
            "comparable_across_platforms": "no",
            "evidence_level": "derived",
            "limitations": (
                "Peak value is within-run normalized; it is not comparable to "
                "YouTube counts, and not comparable between compounds (every run "
                "peaks at 100)."
            ),
        },
        {
            "metric": "relative_interest_latest_value",
            "unit": "google_trends_index_0_100",
            "platform": "google_trends",
            "meaning": "Latest weekly Google Trends relative interest value in the available 5-year run.",
            "comparable_across_platforms": "no",
            "evidence_level": "observed",
            "limitations": (
                "Latest value depends on the run window and Google Trends "
                "normalization; it is not comparable between compounds."
            ),
        },
        {
            "metric": "nonzero_weeks",
            "unit": "weeks",
            "platform": "google_trends",
            "meaning": "Number of weeks with non-zero Google Trends relative interest, when the run records it.",
            "comparable_across_platforms": "no",
            "evidence_level": "derived",
            "limitations": "Unavailable for legacy baseline runs that did not record zero/non-zero counts.",
        },
        {
            "metric": "zero_weeks",
            "unit": "weeks",
            "platform": "google_trends",
            "meaning": "Number of weeks with zero Google Trends relative interest, when the run records it.",
            "comparable_across_platforms": "no",
            "evidence_level": "derived",
            "limitations": "Zero means Google Trends returned 0 for the normalized series; it is not YouTube absence.",
        },
        {
            "metric": "common_scale_relative_interest_mean_5y",
            "unit": COMMON_SCALE_UNIT,
            "platform": "google_trends",
            "meaning": (
                "Mean of weekly Google Trends shared-scale values for a product-liquid "
                "term in a 5-year compare_terms request (0-100; the maximum across "
                "all compared terms is 100)."
            ),
            "comparable_across_platforms": "no",
            "evidence_level": "derived",
            "limitations": (
                "Comparable between product-liquid terms only within the same "
                "common-scale policy, request timeframe and window. Not comparable "
                "to standalone Google Trends series (each normalized to its own "
                "peak), to other timeframes or windows, or to YouTube counts. "
                "Anchor averages match across sets; weekly anchor values can differ "
                "by integer rounding (methodology §2.1.4)."
            ),
        },
        {
            "metric": "common_scale_relative_interest_mean_12m",
            "unit": COMMON_SCALE_UNIT,
            "platform": "google_trends",
            "meaning": (
                "Mean of weekly Google Trends shared-scale values for a product-liquid "
                "term in a 12-month compare_terms request (0-100; the maximum across "
                "all compared terms is 100)."
            ),
            "comparable_across_platforms": "no",
            "evidence_level": "derived",
            "limitations": (
                "Comparable between product-liquid terms only within the same "
                "common-scale policy, request timeframe and window. Not comparable "
                "to standalone Google Trends series (each normalized to its own "
                "peak), to other timeframes or windows, or to YouTube counts."
            ),
        },
        {
            "metric": "returned_count",
            "unit": "search_result_count",
            "platform": "youtube",
            "meaning": "Number of records returned by the Apify YouTube scraper run.",
            "comparable_across_platforms": "no",
            "evidence_level": "observed",
            "limitations": "Search-result sample count; not a YouTube census and not comparable to Google Trends indices.",
        },
    ]


def _product_scale_runs(repo_root: Path, policy: dict) -> list[dict]:
    """Successful raw runs that satisfy one product-liquid scale policy."""

    raw_root = repo_root / GT_RAW_ROOT
    if not raw_root.is_dir():
        return []
    scale_id = policy.get("scale_id")
    request = policy.get("request") if isinstance(policy.get("request"), dict) else {}
    policy_anchors = [
        term for term in policy.get("anchor_terms") or () if isinstance(term, str)
    ]
    candidates = []
    for run_dir in sorted(raw_root.iterdir(), key=lambda item: item.name):
        metadata_path = run_dir / "run_metadata.json"
        manifest_path = run_dir / "artifact-manifest.json"
        if not metadata_path.is_file() or not manifest_path.is_file():
            continue
        document = json.loads(metadata_path.read_text(encoding="utf-8"))
        comparison = document.get("comparison") if isinstance(document.get("comparison"), dict) else {}
        temporal = document.get("temporal_provenance") if isinstance(document.get("temporal_provenance"), dict) else {}
        submitted = temporal.get("submitted_parameters") if isinstance(temporal.get("submitted_parameters"), dict) else {}
        if document.get("study_id") != STUDY_ID or document.get("source_id") != "google-trends":
            continue
        if comparison.get("policy_id") != scale_id:
            continue
        if comparison.get("comparison_scale") != "common_scale":
            continue
        if temporal.get("window_id") != request.get("window_id"):
            continue
        if submitted.get("timeframe") != request.get("timeframe"):
            continue
        if (document.get("execution") or {}).get("status") != "success":
            continue
        anchor_terms = [term for term in comparison.get("anchor_terms") or () if isinstance(term, str)]
        if any(anchor not in anchor_terms for anchor in policy_anchors):
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        artifact_entry = next(
            (
                entry
                for entry in manifest.get("artifacts") or ()
                if entry.get("artifact_type") == "comparison"
            ),
            None,
        )
        if artifact_entry is None:
            continue
        artifact_rel = f"{GT_RAW_ROOT}/{run_dir.name}/{artifact_entry['path']}"
        artifact = json.loads((run_dir / artifact_entry["path"]).read_text(encoding="utf-8"))
        dates = sorted(row["date"] for row in artifact.get("data") or () if isinstance(row.get("date"), str))
        candidates.append(
            {
                "run_id": document.get("run_id") or run_dir.name,
                "document": document,
                "artifact_rel": artifact_rel,
                "artifact": artifact,
                "anchor_terms": tuple(anchor_terms),
                "period_start": dates[0] if dates else "",
                "period_end": dates[-1] if dates else "",
            }
        )
    return candidates


def _select_product_scale_runs(repo_root: Path, policy: dict, required_terms: set[str]) -> list[dict]:
    """Pick the anchor-consistent complete run set for one product policy.

    Repeated collection can leave earlier batches in raw.  A batch is valid only
    if it covers every required term and its runs share the same anchor terms;
    a batch that declares more common anchors (for example the HHC co-anchor
    needed in the 5-year scale) is preferred over one that omits it.
    """

    candidates = _product_scale_runs(repo_root, policy)
    if not candidates:
        return []
    groups: dict[tuple[str, ...], list[dict]] = {}
    for candidate in candidates:
        groups.setdefault(candidate["anchor_terms"], []).append(candidate)
    complete = []
    for anchor_terms, runs in groups.items():
        covered = {
            term
            for run in runs
            for term in run["artifact"].get("terms") or ()
            if isinstance(term, str)
        }
        if required_terms <= covered:
            complete.append((len(anchor_terms), len(runs), anchor_terms, runs))
    if not complete:
        return []
    complete.sort(key=lambda item: (item[0], item[1], item[2]))
    return complete[-1][3]


def _product_scale_observations(repo_root: Path, query_by_id: dict[str, QueryInfo]) -> tuple[list[dict], list[dict]]:
    """Shared-scale product-liquid rows and their run-index records."""

    design_path = repo_root / QUERY_DESIGN
    if not design_path.is_file():
        return [], []
    design = json.loads(design_path.read_text(encoding="utf-8"))
    policies = design.get("comparison_scales") if isinstance(design, dict) else None
    if not isinstance(policies, list):
        return [], []

    observations: list[dict] = []
    run_index: list[dict] = []
    for policy in policies:
        if not isinstance(policy, dict) or policy.get("source_id") != "google-trends":
            continue
        compound_set = policy.get("compound_set") if isinstance(policy.get("compound_set"), dict) else {}
        if compound_set.get("query_intent_id") != "product_liquid":
            continue
        request = policy.get("request") if isinstance(policy.get("request"), dict) else {}
        timeframe = request.get("timeframe")
        metric_spec = PRODUCT_SCALE_METRICS.get(timeframe)
        if metric_spec is None:
            raise ValueError(f"no product common-scale metric for timeframe {timeframe!r}")
        metric, timeframe_label = metric_spec
        included_ids = [
            query_id
            for query_id in compound_set.get("included_query_ids") or ()
            if isinstance(query_id, str) and query_id in query_by_id
        ]
        required_terms = {query_by_id[query_id].canonical_text for query_id in included_ids}
        selected = _select_product_scale_runs(repo_root, policy, required_terms)
        if not selected:
            continue
        common_anchors = set(selected[0]["anchor_terms"])
        for run in selected[1:]:
            common_anchors &= set(run["anchor_terms"])
        term_runs: dict[str, list[dict]] = {}
        for run in selected:
            for term in run["artifact"].get("terms") or ():
                if not isinstance(term, str):
                    continue
                term_runs.setdefault(term, []).append(run)
        chosen_run: dict[str, dict] = {}
        for term, runs in term_runs.items():
            if len(runs) == 1:
                chosen_run[term] = runs[0]
                continue
            if term not in common_anchors:
                raise ValueError(
                    f"product common-scale term {term!r} appears in more than one selected run"
                )
            values = []
            for run in runs:
                averages = run["artifact"].get("average_interest") or {}
                values.append(averages.get(term))
            if len(set(values)) != 1:
                raise ValueError(
                    f"product common-scale anchor {term!r} has inconsistent averages across selected runs"
                )
            chosen_run[term] = sorted(runs, key=lambda item: item["run_id"])[0]
        anchors = ", ".join(selected[0]["anchor_terms"])
        for query_id in sorted(included_ids):
            query = query_by_id[query_id]
            run = chosen_run.get(query.canonical_text)
            if run is None:
                raise ValueError(
                    f"product common-scale run set does not cover {query.canonical_text!r}"
                )
            artifact = run["artifact"]
            averages = artifact.get("average_interest") if isinstance(artifact.get("average_interest"), dict) else {}
            value = averages.get(query.canonical_text)
            if value is None:
                raise ValueError(
                    f"comparison artifact for {run['run_id']} has no average for {query.canonical_text!r}"
                )
            compound = _compound_from_query_id(query_id)
            observations.append(
                {
                    "observation_id": f"gt-{query_id}-{metric}",
                    "compound": compound,
                    "compound_id": query.compound_id,
                    "platform": "google_trends",
                    "source": "google_trends",
                    "metric": metric,
                    "unit": COMMON_SCALE_UNIT,
                    "period_start": run["period_start"],
                    "period_end": run["period_end"],
                    "granularity": "week",
                    "value": value,
                    "status": _status_for_value(value),
                    "query_id": query_id,
                    "query_text": query.canonical_text,
                    "run_id": run["run_id"],
                    "collection_method": "google_trends_collection",
                    "observation_scope": "jp_search_relative_interest_common_scale",
                    "provenance_ref": f"{run['artifact_rel']}#{query.canonical_text}",
                    "limitations": (
                        f"Shared-scale Google Trends value from one compare_terms request "
                        f"under policy {policy.get('scale_id')} ({timeframe_label} window "
                        f"{request.get('window_id')}; anchors: {anchors}). Comparable between "
                        "product-liquid terms only within this policy/timeframe/window; "
                        "not comparable to standalone series, other timeframes/windows, "
                        "or YouTube counts."
                    ),
                }
            )
        for run in selected:
            document = run["document"]
            submitted = (document.get("temporal_provenance") or {}).get("submitted_parameters") or {}
            terms = [term for term in submitted.get("terms") or () if isinstance(term, str)]
            run_index.append(
                {
                    "run_id": run["run_id"],
                    "source": "google_trends",
                    "platform": "google_trends",
                    "study_id": STUDY_ID,
                    "collector": "google_trends",
                    "query_id": (document.get("query_provenance") or {}).get("query_id", ""),
                    "query_text": (document.get("query_provenance") or {}).get("submitted_query", ""),
                    "collection_timestamp": document.get("collection_finished_at", ""),
                    "request_parameters": (
                        f"geo={submitted.get('geo', '')}; timeframe={submitted.get('timeframe', '')}; "
                        f"terms={' | '.join(terms)}"
                    ),
                    "observed_period_start": run["period_start"],
                    "observed_period_end": run["period_end"],
                    "processed_artifact": PROCESSED_OBSERVATIONS_REF,
                    "provenance_ref": run["artifact_rel"],
                    "publication_status": "derived_common_scale_summary",
                }
            )
    return observations, run_index


def build_platform_trends(repo_root: str | Path, output_dir: str | Path) -> dict:
    repo_root = Path(repo_root)
    output_dir = Path(output_dir)
    query_by_id, general_query_by_compound = _queries(repo_root)
    gt_summary = _read_json(repo_root, GT_SUMMARY)
    youtube_declaration = _read_json(repo_root, YOUTUBE_DECLARATION)

    observations: list[dict[str, object]] = []
    coverage: list[dict[str, object]] = []
    run_index: list[dict[str, object]] = []
    target_compounds: set[str] = set()

    for entry in gt_summary["compounds"]:
        compound = entry["compound"]
        target_compounds.add(compound)
        query = general_query_by_compound.get(compound)
        compound_id = query.compound_id if query else f"compound_{compound.lower().replace('-', '_')}"
        query_id = query.query_id if query else ""
        query_text = query.canonical_text if query else compound
        period_start, period_end, granularity = _period_from_gt(entry)
        limitations = (
            "Google Trends relative index; not an absolute search count, not "
            "comparable to YouTube returned_count, and not comparable between "
            "compounds (each run is normalized to its own peak)."
        )
        if entry.get("unavailable"):
            limitations += " Some temporal completeness fields are unavailable for this run."
        metric_specs = (
            ("relative_interest_mean_5y", "google_trends_index_0_100_mean", entry["stats"].get("mean")),
            ("relative_interest_peak_value", "google_trends_index_0_100", entry["stats"].get("peak_value")),
            ("relative_interest_latest_value", "google_trends_index_0_100", entry["stats"].get("last_value")),
            ("nonzero_weeks", "weeks", entry["stats"].get("nonzero_weeks")),
            ("zero_weeks", "weeks", entry["stats"].get("zero_weeks")),
        )
        for metric, unit, value in metric_specs:
            if value is None:
                continue
            observations.append(
                {
                    "observation_id": f"gt-{compound.lower()}-{metric}",
                    "compound": compound,
                    "compound_id": compound_id,
                    "platform": "google_trends",
                    "source": "google_trends",
                    "metric": metric,
                    "unit": unit,
                    "period_start": period_start,
                    "period_end": period_end,
                    "granularity": granularity,
                    "value": value,
                    "status": _status_for_value(value),
                    "query_id": query_id,
                    "query_text": query_text,
                    "run_id": entry["run_id"],
                    "collection_method": "google_trends_collection",
                    "observation_scope": "jp_search_relative_interest",
                    "provenance_ref": f"{GT_SUMMARY}#{compound}",
                    "limitations": limitations,
                }
            )
        coverage.append(
            {
                "compound": compound,
                "compound_id": compound_id,
                "platform": "google_trends",
                "status": "observed",
                "metric_available": "relative_interest_mean_5y;relative_interest_peak_value;relative_interest_latest_value",
                "unit": "google_trends_index_0_100",
                "run_count": 1,
                "latest_run_id": entry["run_id"],
                "period_start": period_start,
                "period_end": period_end,
                "publication_eligible": "yes",
                "notes": "5-year Google Trends summary available. Direct comparison with YouTube counts is prohibited.",
            }
        )
        run_index.append(
            {
                "run_id": entry["run_id"],
                "source": "google_trends",
                "platform": "google_trends",
                "study_id": Path(entry["path"]).parts[1] if entry.get("path") else "",
                "collector": "google_trends",
                "query_id": query_id,
                "query_text": query_text,
                "collection_timestamp": "",
                "request_parameters": "geo=JP; timeframe=today 5-y",
                "observed_period_start": period_start,
                "observed_period_end": period_end,
                "processed_artifact": GT_SUMMARY,
                "provenance_ref": entry.get("path", ""),
                "publication_status": "published_summary",
            }
        )

    product_observations, product_run_index = _product_scale_observations(
        repo_root, query_by_id
    )
    observations.extend(product_observations)
    run_index.extend(product_run_index)

    youtube_by_compound: dict[str, list[dict]] = {}
    for run in youtube_declaration["runs"]:
        query_id = run["query"]["query_id"]
        query = query_by_id[query_id]
        compound = _compound_from_query_id(query_id)
        target_compounds.add(compound)
        youtube_by_compound.setdefault(compound, []).append(run)
        window = run["window"]
        count = run["execution"]["returned_count"]
        observations.append(
            {
                "observation_id": f"yt-{run['run_id']}-returned_count",
                "compound": compound,
                "compound_id": query.compound_id,
                "platform": "youtube",
                "source": "apify_youtube_search",
                "metric": "returned_count",
                "unit": "search_result_count",
                "period_start": window["start"][:10],
                "period_end": window["end_exclusive"][:10],
                "granularity": "run",
                "value": count,
                "status": _status_for_value(count),
                "query_id": query_id,
                "query_text": run["query"]["keyword"],
                "run_id": run["run_id"],
                "collection_method": "apify_youtube_scraper",
                "observation_scope": "youtube_search_result_sample",
                "provenance_ref": YOUTUBE_DECLARATION,
                "limitations": "dateFilter is the API request parameter; period_start/end are observed video publish-date bounds, not the API condition. Search-result sample count, not a census.",
            }
        )
        run_index.append(
            {
                "run_id": run["run_id"],
                "source": "youtube",
                "platform": "youtube",
                "study_id": run["study_id"],
                "collector": run["collector_id"],
                "query_id": query_id,
                "query_text": run["query"]["keyword"],
                "collection_timestamp": run["timestamps"]["finished_at"],
                "request_parameters": f"dateFilter={run['collection_request']['date_filter']}; maxResults=999999",
                "observed_period_start": window["start"][:10],
                "observed_period_end": window["end_exclusive"][:10],
                "processed_artifact": YOUTUBE_DECLARATION,
                "provenance_ref": run["run_id"],
                "publication_status": "aggregate_only; raw records not redistributed",
            }
        )

    for compound in sorted(target_compounds):
        if compound in youtube_by_compound:
            runs = sorted(youtube_by_compound[compound], key=lambda item: item["timestamps"]["finished_at"])
            query = query_by_id[runs[-1]["query"]["query_id"]]
            coverage.append(
                {
                    "compound": compound,
                    "compound_id": query.compound_id,
                    "platform": "youtube",
                    "status": "observed",
                    "metric_available": "returned_count",
                    "unit": "search_result_count",
                    "run_count": len(runs),
                    "latest_run_id": runs[-1]["run_id"],
                    "period_start": min(run["window"]["start"][:10] for run in runs),
                    "period_end": max(run["window"]["end_exclusive"][:10] for run in runs),
                    "publication_eligible": "yes_aggregate_only",
                    "notes": "Adopted COL-033 YouTube run(s). Raw/video rows are not redistributed.",
                }
            )
        else:
            query = general_query_by_compound.get(compound)
            coverage.append(
                {
                    "compound": compound,
                    "compound_id": query.compound_id if query else f"compound_{compound.lower().replace('-', '_')}",
                    "platform": "youtube",
                    "status": "not_collected",
                    "metric_available": "",
                    "unit": "",
                    "run_count": 0,
                    "latest_run_id": "",
                    "period_start": "",
                    "period_end": "",
                    "publication_eligible": "not_applicable",
                    "notes": "No adopted YouTube run in COL-033. This is missing/not collected, not observed zero.",
                }
            )

    _write_csv(output_dir / "trend_observations.csv", OBSERVATION_COLUMNS, observations)
    _write_csv(output_dir / "platform_coverage.csv", COVERAGE_COLUMNS, coverage)
    _write_csv(output_dir / "metric_dictionary.csv", METRIC_COLUMNS, _metric_rows())
    _write_csv(output_dir / "source_run_index.csv", RUN_INDEX_COLUMNS, run_index)
    manifest = {
        "schema_version": "1.0.0",
        "dataset_id": DATASET_ID,
        "generated_by": "processing.platform_trends.build_platform_trends",
        "sources": [GT_SUMMARY, YOUTUBE_DECLARATION, QUERY_REGISTRY, QUERY_DESIGN],
        "excluded_sources": {
            "x": "Excluded from this dataset release by owner decision on 2026-10-15. X coarse aggregates remain separate and are not part of the cross-platform release scope."
        },
        "outputs": {
            "trend_observations": "trend_observations.csv",
            "platform_coverage": "platform_coverage.csv",
            "metric_dictionary": "metric_dictionary.csv",
            "source_run_index": "source_run_index.csv",
        },
        "row_counts": {
            "trend_observations": len(observations),
            "platform_coverage": len(coverage),
            "metric_dictionary": len(_metric_rows()),
            "source_run_index": len(run_index),
        },
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest
