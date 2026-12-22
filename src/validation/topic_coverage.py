"""Deterministic builder for the topic × platform coverage matrix.

The matrix is a derived status inventory.  Its inputs are committed source
metadata only:

- query registry and compound taxonomy;
- the study's source query design and methodology;
- the data catalog, staging declarations and run metadata (``run_metadata.json``);
- the documented status matrix (1.3 table in ``methodology.md`` and the
  term-to-query map in ``README.md``).

Raw payload, result, comparison and timeseries contents are never opened.  A
cataloged run is adopted evidence for its own canonical ``query_id`` only; a
registered variant spelling, a legacy raw-only run, a cross-study candidate or
a documented source-side record never becomes adopted current-study coverage
without matching structured evidence.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
from collections import defaultdict
from pathlib import Path

from validation.core import validate_document
from validation.reporting import dump_json
from validation.schema_registry import get_schema
from validation.schemas.topic_coverage import (
    COVERAGE_RETENTION_STATES,
    TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID,
    TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_VERSION,
)
from validation.semantic import canonical_study_id

__all__ = [
    "DEFAULT_AS_OF_DATE",
    "DEFAULT_MATRIX_PATH",
    "STUDY_ID",
    "build_topic_platform_coverage_matrix",
    "derive_progress_state",
    "load_coverage_source_designs",
    "write_topic_platform_coverage_matrix",
]

STUDY_ID = "cannabinoid-raw-collection"
STUDY_DIR = f"datasets/{STUDY_ID}"
DEFAULT_AS_OF_DATE = "2026-12-22"
DEFAULT_MATRIX_PATH = f"{STUDY_DIR}/metadata/topic-platform-coverage-matrix.json"

QUERY_REGISTRY_REF = "metadata/queries/query-registry.json"
TAXONOMY_REF = "metadata/taxonomy/compound-taxonomy.skos.jsonld"
STUDY_REGISTRY_REF = "metadata/studies/study-registry.json"
CATALOG_REF = f"{STUDY_DIR}/metadata/data-catalog.json"
QUERY_DESIGN_REF = f"{STUDY_DIR}/metadata/query-design.json"
METHODOLOGY_REF = f"{STUDY_DIR}/methodology.md"
README_REF = f"{STUDY_DIR}/README.md"
YOUTUBE_BATCH_PLAN_REF = "metadata/plans/youtube/20261205-batch.json"
DECLARATIONS_DIR = "metadata/provenance/declarations"

#: Source design references are derived from the study's
#: ``coverage_source_designs`` declarations, not from a fixed platform list.
_COVERAGE_DESIGN_KEYS = {
    "design_id",
    "source_id",
    "status",
    "query_intent_id",
    "coverage_unit",
    "design_ref",
    "rationale",
    "attributes",
}
_COVERAGE_ATTRIBUTE_KEYS = {
    "attribute_id",
    "source_timeframe",
    "observation_unit",
    "retention_state",
}
_COVERAGE_DESIGN_STATUSES = {"active", "proposed", "retired"}

_GT_OBSERVATION_UNIT = "weekly-relative-index"
_YT_OBSERVATION_UNIT = "videos"

_GT_POLICY_RETENTION = "git_tracked"
_YT_POLICY_RETENTION = "git_untracked"
_X_POLICY_RETENTION = "not_repository_retained"


def _load_json(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _relative(repo_root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except (OSError, ValueError):
        return path.as_posix()


def _clean_attempt(attempt: dict) -> dict:
    return {
        "source_study_id": attempt["source_study_id"],
        "run_id": attempt.get("run_id"),
        "source_outcome": attempt["source_outcome"],
        "adoption_state": attempt["adoption_state"],
        "source_status_raw": attempt.get("source_status_raw"),
        "study_relation": attempt["study_relation"],
        "design_match": attempt["design_match"],
        "window_id": attempt.get("window_id"),
        "observation_unit": attempt.get("observation_unit"),
        "retention_state": attempt["retention_state"],
        "evidence_ref": attempt["evidence_ref"],
    }


def _attempt_sort_key(attempt: dict):
    return (
        attempt.get("run_id") or "",
        attempt["source_study_id"],
        attempt["source_outcome"],
        attempt["adoption_state"],
        attempt["study_relation"],
        attempt["design_match"],
        attempt["evidence_ref"],
    )


def derive_progress_state(design_state: str, attempts: list[dict]) -> str:
    """Derive ``progress_state`` from design scope and recorded attempts.

    Only current-study, design-matched adopted attempts count as coverage.
    ``NO_DATA`` / ``NO_VIDEOS`` remain source outcomes on the attempt and
    derive ``reinvestigation_needed``; ``HTTP_429`` and legacy/source-side
    evidence never derive it.  A cross-study candidate is never coverage.
    """

    if design_state != "in_scope":
        return "not_applicable"
    current_adopted = [
        attempt
        for attempt in attempts
        if attempt.get("study_relation") == "current_study"
        and attempt.get("design_match") == "matches"
        and attempt.get("adoption_state") in {"adopted", "adopted_partial"}
    ]
    adoptions = {attempt["adoption_state"] for attempt in current_adopted}
    if "adopted" in adoptions:
        return "covered"
    if "adopted_partial" in adoptions:
        return "partial"
    if any(
        attempt.get("source_outcome") in {"NO_DATA", "NO_VIDEOS"}
        for attempt in attempts
    ):
        return "reinvestigation_needed"
    if attempts:
        return "reconciliation_required"
    return "unperformed"


def _taxonomy_compound_ids(document: dict) -> set[str]:
    graph = document.get("@graph") if isinstance(document, dict) else None
    if not isinstance(graph, list):
        raise ValueError("compound taxonomy has no @graph list")
    compounds: set[str] = set()
    for node in graph:
        if not isinstance(node, dict):
            continue
        if node.get("@type") != "skos:Concept":
            continue
        notation = node.get("skos:notation")
        if (
            isinstance(notation, str)
            and notation.startswith("compound_")
            and node.get("skos:broader")
        ):
            compounds.add(notation)
    return compounds


def _parse_gt_documented_status(cell: str, where: str) -> tuple[str, str | None]:
    text = cell.strip()
    if text.startswith("raw-only legacy"):
        return "raw_only_legacy", "raw-only legacy"
    if text.startswith("✅"):
        return "documented_covered", None
    if "データなし" in text or "NO_DATA" in text:
        return "NO_DATA", "NO_DATA"
    if "429" in text:
        return "HTTP_429", "HTTP 429"
    raise ValueError(f"unsupported documented GT status at {where}: {text!r}")


def _parse_methodology_statuses(path: Path) -> dict[str, dict]:
    """Parse the 63-topic GT 12m / 5y table in the study methodology."""

    rows: dict[str, dict] = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 9 or not cells[0].isdigit():
            continue
        compound_id = cells[2].strip("`")
        if not compound_id.startswith("compound_"):
            continue
        if compound_id in rows:
            raise ValueError(f"duplicate methodology row for {compound_id}")
        rows[compound_id] = {
            "line": line_no,
            "general_text": cells[4],
            "12m": _parse_gt_documented_status(
                cells[6], f"{path}:{line_no} 12m"
            ),
            "5y": _parse_gt_documented_status(
                cells[7], f"{path}:{line_no} 5y"
            ),
        }
    if not rows:
        raise ValueError(f"no documented status rows found in {path}")
    return rows


def _parse_readme_x_statuses(path: Path) -> dict[str, dict]:
    """Parse the documented X column of the term-to-query map in README."""

    rows: dict[str, dict] = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 5:
            continue
        compound_id = cells[1].strip("`")
        if not compound_id.startswith("compound_"):
            continue
        x_segment = cells[4].rsplit("／", 1)[-1].strip()
        if x_segment == "X ✅":
            documented = True
        elif x_segment == "X 未実施":
            documented = False
        else:
            raise ValueError(
                f"unsupported documented X status at {path}:{line_no}: "
                f"{x_segment!r}"
            )
        if compound_id in rows:
            raise ValueError(f"duplicate README status row for {compound_id}")
        rows[compound_id] = {"line": line_no, "documented": documented}
    if not rows:
        raise ValueError(f"no documented status rows found in {path}")
    return rows


def _load_declaration_runs(
    repo_root: Path, study_id: str, resolve_study
) -> dict[tuple[str, str], list[tuple[Path, dict]]]:
    runs: dict[tuple[str, str], list[tuple[Path, dict]]] = defaultdict(list)
    directory = repo_root / DECLARATIONS_DIR
    if not directory.is_dir():
        return runs
    for path in sorted(directory.glob("*.json")):
        document = _load_json(path)
        if not isinstance(document, dict):
            continue
        if document.get("declaration_version") != "staging-declaration-v1":
            continue
        for run in document.get("runs") or []:
            if not isinstance(run, dict):
                continue
            if resolve_study(run.get("study_id")) != study_id:
                continue
            key = (run.get("source_id"), run.get("run_id"))
            runs[key].append((path, run))
    return runs


def _catalog_runs(
    catalog: dict, study_id: str, resolve_study
) -> dict[tuple[str, str], list[dict]]:
    runs: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for entry in catalog.get("entries") or []:
        if not isinstance(entry, dict):
            continue
        if resolve_study(entry.get("study_id")) != study_id:
            continue
        source_id = entry.get("source_id")
        run_id = entry.get("run_id")
        if not isinstance(source_id, str) or not isinstance(run_id, str):
            continue
        runs[(source_id, run_id)].append(entry)
    return runs


def _load_study_resolver(repo_root: Path):
    document = _load_json(repo_root / STUDY_REGISTRY_REF)
    studies = document.get("studies") if isinstance(document, dict) else None
    if not isinstance(studies, list):
        raise ValueError("study registry has no studies list")

    def resolve(study_id):
        return canonical_study_id(studies, study_id)

    return resolve


def _active_queries(registry: dict, intent_id: str) -> list[dict]:
    queries = registry.get("queries") if isinstance(registry, dict) else None
    if not isinstance(queries, list):
        raise ValueError("query registry has no queries list")
    selected = []
    seen = set()
    for query in queries:
        if not isinstance(query, dict):
            continue
        qid = query.get("query_id")
        if not isinstance(qid, str) or not qid or qid in seen:
            continue
        seen.add(qid)
        if query.get("status") != "active":
            continue
        if query.get("intent_id") != intent_id:
            continue
        selected.append(query)
    return sorted(
        selected,
        key=lambda query: (query.get("compound_id") or "", query["query_id"]),
    )


def load_coverage_source_designs(query_design: dict) -> list[dict]:
    """Load the study's declared coverage source designs.  Declaration order
    defines the matrix's attribute ordering; status ``active`` designs generate
    cells.

    The grid is declaration-driven so a new source design or attribute can be
    added without treating the current platform set as a builder limit.  Raw
    evidence ingestion remains source-specific.
    """

    designs = (
        query_design.get("coverage_source_designs")
        if isinstance(query_design, dict)
        else None
    )
    if not isinstance(designs, list) or not designs:
        raise ValueError(
            "query-design.json has no coverage_source_designs list"
        )
    loaded: list[dict] = []
    design_ids: set[str] = set()
    attribute_ids: set[str] = set()
    for index, design in enumerate(designs):
        where = f"coverage_source_designs[{index}]"
        if not isinstance(design, dict):
            raise ValueError(f"{where} is not an object")
        unknown = set(design) - _COVERAGE_DESIGN_KEYS
        if unknown:
            raise ValueError(
                f"{where} has unknown fields: {sorted(unknown)}"
            )
        for field in (
            "design_id",
            "source_id",
            "status",
            "query_intent_id",
            "coverage_unit",
            "design_ref",
            "rationale",
        ):
            value = design.get(field)
            if not isinstance(value, str) or not value:
                raise ValueError(
                    f"{where}.{field} must be a non-empty string"
                )
        if design["status"] not in _COVERAGE_DESIGN_STATUSES:
            raise ValueError(
                f"{where}.status is not allowed: {design['status']!r}"
            )
        if design["design_id"] in design_ids:
            raise ValueError(
                "duplicate coverage source design: "
                f"{design['design_id']}"
            )
        design_ids.add(design["design_id"])
        attributes = design.get("attributes")
        if not isinstance(attributes, list) or not attributes:
            raise ValueError(f"{where}.attributes must be a non-empty list")
        cleaned: list[dict] = []
        for attr_index, attribute in enumerate(attributes):
            attr_where = f"{where}.attributes[{attr_index}]"
            if not isinstance(attribute, dict):
                raise ValueError(f"{attr_where} is not an object")
            attr_unknown = set(attribute) - _COVERAGE_ATTRIBUTE_KEYS
            if attr_unknown:
                raise ValueError(
                    f"{attr_where} has unknown fields: "
                    f"{sorted(attr_unknown)}"
                )
            attribute_id = attribute.get("attribute_id")
            if not isinstance(attribute_id, str) or not attribute_id:
                raise ValueError(
                    f"{attr_where}.attribute_id must be a non-empty string"
                )
            if attribute_id in attribute_ids:
                raise ValueError(
                    f"duplicate coverage attribute: {attribute_id}"
                )
            attribute_ids.add(attribute_id)
            source_timeframe = attribute.get("source_timeframe")
            if source_timeframe is not None and (
                not isinstance(source_timeframe, str)
                or not source_timeframe
            ):
                raise ValueError(
                    f"{attr_where}.source_timeframe must be a non-empty "
                    "string or null"
                )
            observation_unit = attribute.get("observation_unit")
            if observation_unit is not None and (
                not isinstance(observation_unit, str)
                or not observation_unit
            ):
                raise ValueError(
                    f"{attr_where}.observation_unit must be a non-empty "
                    "string or null"
                )
            retention_state = attribute.get("retention_state")
            if retention_state not in COVERAGE_RETENTION_STATES:
                raise ValueError(
                    f"{attr_where}.retention_state is not allowed: "
                    f"{retention_state!r}"
                )
            cleaned.append(
                {
                    "attribute_id": attribute_id,
                    "source_timeframe": source_timeframe,
                    "observation_unit": observation_unit,
                    "retention_state": retention_state,
                }
            )
        loaded.append({**design, "attributes": cleaned})
    return loaded


def _query_index(registry: dict) -> dict[str, dict]:
    queries = registry.get("queries") if isinstance(registry, dict) else None
    if not isinstance(queries, list):
        raise ValueError("query registry has no queries list")
    return {
        query["query_id"]: query
        for query in queries
        if isinstance(query, dict) and isinstance(query.get("query_id"), str)
    }


def _new_cell_state(
    cells: dict[tuple, dict],
    compound_id: str,
    source_id: str,
    attribute_id: str,
    query_id: str,
    evidence_refs: list[str],
) -> tuple:
    key = (compound_id, source_id, attribute_id, query_id)
    if key in cells:
        raise ValueError(f"duplicate coverage cell: {key!r}")
    cells[key] = {
        "compound_id": compound_id,
        "source_id": source_id,
        "attribute_id": attribute_id,
        "design_state": "in_scope",
        "query_id": query_id,
        "attempts": [],
        "evidence_refs": set(evidence_refs),
    }
    return key


def _add_attempt(cell: dict, attempt: dict, extra_refs=()) -> None:
    cell["attempts"].append(_clean_attempt(attempt))
    cell["evidence_refs"].add(attempt["evidence_ref"])
    for ref in extra_refs:
        if ref:
            cell["evidence_refs"].add(ref)


def build_topic_platform_coverage_matrix(
    repo_root: str | Path = ".",
    *,
    study_id: str = STUDY_ID,
    as_of_date: str = DEFAULT_AS_OF_DATE,
) -> dict:
    """Build the deterministic topic × platform coverage matrix snapshot.

    The function reads only metadata and never writes.  Pass ``as_of_date`` to
    stamp a new snapshot; the same inputs and date always produce the same
    document.
    """

    if study_id != STUDY_ID:
        raise ValueError(
            f"topic coverage builder currently supports only {STUDY_ID!r}"
        )

    repo_root = Path(repo_root)
    study_dir_rel = f"datasets/{study_id}"
    query_registry = _load_json(repo_root / QUERY_REGISTRY_REF)
    taxonomy = _load_json(repo_root / TAXONOMY_REF)
    study_resolver = _load_study_resolver(repo_root)
    query_design = _load_json(repo_root / study_dir_rel / "metadata/query-design.json")
    catalog = _load_json(repo_root / study_dir_rel / "metadata/data-catalog.json")
    methodology_statuses = _parse_methodology_statuses(
        repo_root / study_dir_rel / "methodology.md"
    )
    readme_x_statuses = _parse_readme_x_statuses(repo_root / study_dir_rel / "README.md")

    # Calendar validity is a semantic check; fail before emitting a date string.
    _dt.date.fromisoformat(as_of_date)

    queries_by_id = _query_index(query_registry)
    general_queries = _active_queries(query_registry, "compound_general")
    liquid_queries = _active_queries(query_registry, "product_liquid")
    registered_compounds = sorted(
        {
            query["compound_id"]
            for query in general_queries + liquid_queries
            if isinstance(query.get("compound_id"), str)
        }
    )
    taxonomy_compounds = _taxonomy_compound_ids(taxonomy)
    missing_taxonomy = sorted(set(registered_compounds) - taxonomy_compounds)
    if missing_taxonomy:
        raise ValueError(
            "registered compounds absent from taxonomy: " + ", ".join(missing_taxonomy)
        )

    # Query design is the structured authority for the YouTube primary intent.
    designs = query_design.get("query_designs") if isinstance(query_design, dict) else None
    youtube_design = None
    for design in designs or []:
        if isinstance(design, dict) and design.get("source_id") == "youtube":
            youtube_design = design
            break
    if youtube_design is None or youtube_design.get("primary_intent_id") != "product_liquid":
        raise ValueError("query-design.json has no youtube product_liquid primary design")

    # Coverage axes are declared data (source, query intent, attributes), not
    # a hard-coded platform set.  Adding an active design adds its cells.
    coverage_designs = load_coverage_source_designs(query_design)
    active_coverage_designs = [
        design for design in coverage_designs if design["status"] == "active"
    ]
    if not active_coverage_designs:
        raise ValueError("query-design.json has no active coverage source designs")

    # Validate documented tables cover exactly the registered topic set; a
    # shifted or mis-parsed row must fail closed rather than map by position.
    for table_name, rows in (
        ("methodology", methodology_statuses),
        ("README X", readme_x_statuses),
    ):
        if set(rows) != set(registered_compounds):
            raise ValueError(
                f"{table_name} documented status table does not cover the registered "
                f"compound set (missing={sorted(set(registered_compounds) - set(rows))}, "
                f"extra={sorted(set(rows) - set(registered_compounds))})"
            )

    attribute_order: dict[str, int] = {}
    for design in active_coverage_designs:
        for attribute in design["attributes"]:
            attribute_order[attribute["attribute_id"]] = len(attribute_order)

    # The built-in ingestion adapters stay source-specific; their declared
    # units/retention must agree with the declaration so evidence and grid do
    # not drift.  A new source design needs no grid code here.
    gt_attributes: dict[str, str] = {}
    for design in active_coverage_designs:
        source_id = design["source_id"]
        for attribute in design["attributes"]:
            if source_id == "google-trends":
                if attribute["source_timeframe"] is None:
                    raise ValueError(
                        "google-trends attribute requires source_timeframe: "
                        + attribute["attribute_id"]
                    )
                if attribute["observation_unit"] != _GT_OBSERVATION_UNIT:
                    raise ValueError(
                        "google-trends attribute observation_unit mismatch: "
                        + attribute["attribute_id"]
                    )
                if attribute["retention_state"] != _GT_POLICY_RETENTION:
                    raise ValueError(
                        "google-trends attribute retention_state mismatch: "
                        + attribute["attribute_id"]
                    )
                gt_attributes[attribute["source_timeframe"]] = attribute["attribute_id"]
            elif source_id == "youtube":
                if attribute["observation_unit"] != _YT_OBSERVATION_UNIT:
                    raise ValueError(
                        "youtube attribute observation_unit mismatch: "
                        + attribute["attribute_id"]
                    )
                if attribute["retention_state"] != _YT_POLICY_RETENTION:
                    raise ValueError(
                        "youtube attribute retention_state mismatch: "
                        + attribute["attribute_id"]
                    )
            elif source_id == "x":
                if attribute["retention_state"] != _X_POLICY_RETENTION:
                    raise ValueError(
                        "x attribute retention_state mismatch: "
                        + attribute["attribute_id"]
                    )

    cells: dict[tuple, dict] = {}

    # --- cell grid ---------------------------------------------------------
    # One cell per active design × active query × declared attribute.  A
    # multi-query compound therefore has one cell per query per attribute,
    # never one collapsed cell.  Source designs declared in
    # ``coverage_source_designs`` receive their grid cells here.
    for design in active_coverage_designs:
        source_id = design["source_id"]
        queries = _active_queries(query_registry, design["query_intent_id"])
        if not queries:
            raise ValueError(
                "active coverage source design matches no active queries: "
                f"{design['design_id']} ({design['query_intent_id']})"
            )
        for query in queries:
            compound_id = query["compound_id"]
            qid = query["query_id"]
            for attribute in design["attributes"]:
                attribute_id = attribute["attribute_id"]
                if source_id == "google-trends":
                    row = methodology_statuses[compound_id]["line"]
                    refs = [
                        QUERY_REGISTRY_REF,
                        METHODOLOGY_REF,
                        f"{METHODOLOGY_REF}#L{row}",
                    ]
                elif source_id == "x":
                    row = readme_x_statuses[compound_id]["line"]
                    refs = [
                        QUERY_REGISTRY_REF,
                        METHODOLOGY_REF,
                        f"{README_REF}#L{row}",
                    ]
                elif source_id == "youtube":
                    refs = [QUERY_REGISTRY_REF, QUERY_DESIGN_REF]
                else:
                    refs = [QUERY_REGISTRY_REF, design["design_ref"]]
                _new_cell_state(
                    cells, compound_id, source_id, attribute_id, qid, refs
                )

    declaration_runs = _load_declaration_runs(repo_root, study_id, study_resolver)
    catalog_runs = _catalog_runs(catalog, study_id, study_resolver)

    # --- Google Trends catalog evidence -----------------------------------
    raw_gt_root = repo_root / study_dir_rel / "data/raw/google_trends"
    for (source_id, run_id), entries in sorted(catalog_runs.items()):
        if source_id != "google-trends":
            continue
        metadata_path = raw_gt_root / run_id / "run_metadata.json"
        if not metadata_path.is_file():
            raise ValueError(
                f"cataloged Google Trends run has no run_metadata.json: {run_id}"
            )
        metadata = _load_json(metadata_path)
        if not isinstance(metadata, dict):
            raise ValueError(f"unreadable run_metadata.json for {run_id}")
        query_provenance = metadata.get("query_provenance")
        temporal_provenance = metadata.get("temporal_provenance")
        execution = metadata.get("execution")
        if not isinstance(query_provenance, dict) or not isinstance(temporal_provenance, dict):
            raise ValueError(f"run_metadata.json lacks provenance blocks: {run_id}")
        qid = query_provenance.get("query_id")
        query = queries_by_id.get(qid)
        if query is None or query.get("status") != "active":
            continue
        if query.get("intent_id") != "compound_general":
            continue
        # Registered variant spellings are separate observations; only the
        # canonical query text can cover the canonical query cell.
        if query_provenance.get("submitted_query") != query.get("canonical_text"):
            continue
        submitted = temporal_provenance.get("submitted_parameters")
        if not isinstance(submitted, dict):
            continue
        attribute_id = gt_attributes.get(submitted.get("timeframe"))
        if attribute_id is None:
            continue
        if submitted.get("tool") != "interest_over_time":
            continue
        compound_id = query["compound_id"]
        key = (compound_id, "google-trends", attribute_id, qid)
        if key not in cells:
            raise ValueError(f"cataloged GT run maps to unknown cell: {run_id} -> {key}")
        metadata_study = metadata.get("study_id") or entries[0].get("study_id")
        study_relation = (
            "current_study"
            if study_resolver(metadata_study) == study_id
            else "cross_study_candidate"
        )
        entry_window = next(
            (entry.get("window_id") for entry in entries if entry.get("window_id")),
            None,
        )
        status_raw = None
        if isinstance(execution, dict) and isinstance(execution.get("status"), str):
            status_raw = execution["status"]
        attempt = {
            "source_study_id": metadata_study or study_id,
            "run_id": run_id,
            "source_outcome": "unknown",
            "adoption_state": "adopted",
            "source_status_raw": status_raw,
            "study_relation": study_relation,
            "design_match": "matches",
            "window_id": temporal_provenance.get("window_id") or entry_window,
            "observation_unit": _GT_OBSERVATION_UNIT,
            "retention_state": _GT_POLICY_RETENTION,
            "evidence_ref": _relative(repo_root, metadata_path),
        }
        declaration_refs = [
            _relative(repo_root, path)
            for path, _run in declaration_runs.get(("google-trends", run_id), [])
        ]
        _add_attempt(
            cells[key],
            attempt,
            extra_refs=[CATALOG_REF, *declaration_refs],
        )

    # --- Google Trends raw-only legacy runs -------------------------------
    # Only uncovered cells receive these attempts.  Legacy raw metadata has no
    # catalog/declaration match, so it stays a cross-study candidate and can
    # never complete current-study coverage.
    catalog_gt_run_ids = {
        run_id for (source_id, run_id) in catalog_runs if source_id == "google-trends"
    }
    if raw_gt_root.is_dir():
        for run_dir in sorted(path for path in raw_gt_root.iterdir() if path.is_dir()):
            if run_dir.name in catalog_gt_run_ids:
                continue
            metadata_path = run_dir / "run_metadata.json"
            if not metadata_path.is_file():
                continue
            metadata = _load_json(metadata_path)
            query_groups = metadata.get("queries") if isinstance(metadata, dict) else None
            if not isinstance(query_groups, list):
                continue
            for group in query_groups:
                if not isinstance(group, dict):
                    continue
                group_type = group.get("type")
                if group_type not in (None, "interest_over_time"):
                    continue
                attribute_id = gt_attributes.get(group.get("timeframe"))
                if attribute_id is None:
                    continue
                terms = []
                if isinstance(group.get("term"), str):
                    terms = [group["term"]]
                elif isinstance(group.get("terms"), list):
                    terms = [term for term in group["terms"] if isinstance(term, str)]
                for term in terms:
                    matches = [
                        query
                        for query in general_queries
                        if query.get("canonical_text") == term
                    ]
                    if len(matches) != 1:
                        continue
                    query = matches[0]
                    key = (
                        query["compound_id"],
                        "google-trends",
                        attribute_id,
                        query["query_id"],
                    )
                    if key not in cells or cells[key]["attempts"]:
                        continue
                    legacy_study = metadata.get("study_id") or study_id
                    attempt = {
                        "source_study_id": legacy_study,
                        "run_id": run_dir.name,
                        "source_outcome": "unknown",
                        "adoption_state": "raw_only_legacy",
                        "source_status_raw": None,
                        "study_relation": "cross_study_candidate",
                        "design_match": "unknown",
                        "window_id": None,
                        "observation_unit": _GT_OBSERVATION_UNIT,
                        "retention_state": _GT_POLICY_RETENTION,
                        "evidence_ref": _relative(repo_root, metadata_path),
                    }
                    _add_attempt(cells[key], attempt)

    # --- Google Trends documented outcome fallback -------------------------
    # The methodology table supplies the documented no-result / request-failure
    # outcome where no cataloged or legacy attempt exists.  It is applied only
    # to a compound with one compound_general query: a compound-level table row
    # must never be silently copied onto CBX's additional query IDs.
    general_by_compound: dict[str, list[dict]] = defaultdict(list)
    for query in general_queries:
        general_by_compound[query["compound_id"]].append(query)
    for query in general_queries:
        compound_id = query["compound_id"]
        if len(general_by_compound[compound_id]) != 1:
            continue
        row = methodology_statuses[compound_id]
        for attribute_id, column in (
            ("google-trends-12m", "12m"),
            ("google-trends-5y", "5y"),
        ):
            key = (compound_id, "google-trends", attribute_id, query["query_id"])
            cell = cells[key]
            if cell["attempts"]:
                continue
            kind, status_raw = row[column]
            evidence_ref = f"{METHODOLOGY_REF}#L{row['line']}"
            if kind == "raw_only_legacy":
                raise ValueError(
                    "methodology documents raw-only legacy coverage but no matching "
                    f"run_metadata.json was found for {compound_id} {attribute_id}"
                )
            if kind == "documented_covered":
                # Evidence says covered but no catalog/legacy mapping exists;
                # do not guess a run or convert it to coverage.
                attempt = {
                    "source_study_id": study_id,
                    "run_id": None,
                    "source_outcome": "unknown",
                    "adoption_state": "not_assessed",
                    "source_status_raw": None,
                    "study_relation": "current_study",
                    "design_match": "unknown",
                    "window_id": None,
                    "observation_unit": _GT_OBSERVATION_UNIT,
                    "retention_state": "unknown",
                    "evidence_ref": evidence_ref,
                }
            else:
                attempt = {
                    "source_study_id": study_id,
                    "run_id": None,
                    "source_outcome": kind,
                    "adoption_state": "not_adopted",
                    "source_status_raw": status_raw,
                    "study_relation": "current_study",
                    "design_match": "matches",
                    "window_id": None,
                    "observation_unit": _GT_OBSERVATION_UNIT,
                    "retention_state": "not_repository_retained",
                    "evidence_ref": evidence_ref,
                }
            _add_attempt(cell, attempt)

    # --- YouTube catalog evidence ------------------------------------------
    for (source_id, run_id), entries in sorted(catalog_runs.items()):
        if source_id != "youtube":
            continue
        first = entries[0]
        qid = first.get("query_id")
        query = queries_by_id.get(qid)
        if query is None or query.get("status") != "active":
            continue
        if query.get("intent_id") != youtube_design["primary_intent_id"]:
            # Retained out-of-scope runs stay provenance, not coverage cells.
            continue
        compound_id = query["compound_id"]
        key = (
            compound_id,
            "youtube",
            "youtube-product-liquid",
            qid,
        )
        if key not in cells:
            raise ValueError(f"cataloged YouTube run maps to unknown cell: {run_id}")
        declaration_matches = declaration_runs.get(("youtube", run_id), [])
        declaration_paths = sorted({path for path, _run in declaration_matches})
        declaration_run = declaration_matches[0][1] if declaration_matches else None
        query_keyword = None
        declaration_status = None
        if isinstance(declaration_run, dict):
            query_block = declaration_run.get("query")
            execution_block = declaration_run.get("execution")
            if isinstance(query_block, dict):
                query_keyword = query_block.get("keyword")
            if isinstance(execution_block, dict):
                declaration_status = execution_block.get("status")
        design_match = (
            "matches" if query_keyword == query.get("canonical_text") else "different_design"
        )
        completeness_values = {
            entry.get("completeness") for entry in entries if entry.get("completeness")
        }
        partial = "partial" in completeness_values or declaration_status == "partial"
        record_counts = [
            entry.get("record_count")
            for entry in entries
            if isinstance(entry.get("record_count"), int)
        ]
        has_records = bool(record_counts) and max(record_counts) > 0
        attempt = {
            "source_study_id": first.get("study_id") or study_id,
            "run_id": run_id,
            "source_outcome": "observed_nonzero" if has_records else "unknown",
            "adoption_state": "adopted_partial" if partial else "adopted",
            "source_status_raw": declaration_status
            if isinstance(declaration_status, str)
            else next(iter(sorted(completeness_values)), None),
            "study_relation": "current_study"
            if study_resolver(first.get("study_id") or study_id) == study_id
            else "cross_study_candidate",
            "design_match": design_match,
            "window_id": first.get("window_id"),
            "observation_unit": _YT_OBSERVATION_UNIT,
            "retention_state": _YT_POLICY_RETENTION,
            "evidence_ref": _relative(repo_root, declaration_paths[0])
            if declaration_paths
            else CATALOG_REF,
        }
        extra_refs = [CATALOG_REF] + [
            _relative(repo_root, path) for path in declaration_paths
        ]
        _add_attempt(cells[key], attempt, extra_refs=extra_refs)

    # --- YouTube NO_VIDEOS markers from the batch request plan -------------
    batch_plan_path = repo_root / YOUTUBE_BATCH_PLAN_REF
    if batch_plan_path.is_file():
        batch_plan = _load_json(batch_plan_path)
        for item in batch_plan.get("queries") or [] if isinstance(batch_plan, dict) else []:
            if not isinstance(item, dict):
                continue
            qid = item.get("query_id")
            query = queries_by_id.get(qid)
            if query is None or query.get("status") != "active":
                continue
            if query.get("intent_id") != youtube_design["primary_intent_id"]:
                continue
            latest = item.get("latest_attempt") if isinstance(item.get("latest_attempt"), dict) else {}
            adoption = item.get("l1_adoption") if isinstance(item.get("l1_adoption"), dict) else {}
            if latest.get("result_state") != "NO_VIDEOS":
                continue
            if adoption.get("status") != "not_adopted":
                continue
            key = (
                query["compound_id"],
                "youtube",
                "youtube-product-liquid",
                qid,
            )
            if key not in cells:
                raise ValueError(f"batch NO_VIDEOS maps to unknown cell: {qid}")
            if any(
                attempt.get("source_outcome") == "NO_VIDEOS"
                for attempt in cells[key]["attempts"]
            ):
                continue
            attempt = {
                "source_study_id": batch_plan.get("study_id") or study_id,
                "run_id": None,
                "source_outcome": "NO_VIDEOS",
                "adoption_state": "not_adopted",
                "source_status_raw": "NO_VIDEOS",
                "study_relation": "current_study",
                "design_match": "matches",
                "window_id": None,
                "observation_unit": _YT_OBSERVATION_UNIT,
                "retention_state": "not_repository_retained",
                "evidence_ref": YOUTUBE_BATCH_PLAN_REF,
            }
            _add_attempt(cells[key], attempt, extra_refs=[YOUTUBE_BATCH_PLAN_REF])

    # --- X documented source-side records ----------------------------------
    # README is used only for this documented-only X record and cited with the
    # row reference; it is never adopted evidence.
    for query in general_queries:
        compound_id = query["compound_id"]
        row = readme_x_statuses[compound_id]
        if not row["documented"]:
            continue
        key = (
            compound_id,
            "x",
            "x-compound-general",
            query["query_id"],
        )
        attempt = {
            "source_study_id": study_id,
            "run_id": None,
            "source_outcome": "unknown",
            "adoption_state": "source_recorded_unverified",
            "source_status_raw": "source-side record",
            "study_relation": "current_study",
            "design_match": "unknown",
            "window_id": None,
            "observation_unit": None,
            "retention_state": _X_POLICY_RETENTION,
            "evidence_ref": f"{README_REF}#L{row['line']}",
        }
        _add_attempt(cells[key], attempt)

    # --- finalize cells ----------------------------------------------------
    output_cells = []
    for key, cell_state in sorted(
        cells.items(),
        key=lambda item: (
            item[0][0],
            attribute_order.get(item[0][2], 99),
            item[0][3] or "",
            item[0][1],
        ),
    ):
        attempts = sorted(
            {
                json.dumps(attempt, ensure_ascii=False, sort_keys=True): attempt
                for attempt in cell_state["attempts"]
            }.values(),
            key=_attempt_sort_key,
        )
        progress_state = derive_progress_state(
            cell_state["design_state"], attempts
        )
        output_cells.append(
            {
                "compound_id": cell_state["compound_id"],
                "source_id": cell_state["source_id"],
                "attribute_id": cell_state["attribute_id"],
                "design_state": cell_state["design_state"],
                "progress_state": progress_state,
                "query_id": cell_state["query_id"],
                "attempts": attempts,
                "evidence_refs": sorted(ref for ref in cell_state["evidence_refs"] if ref),
            }
        )

    matrix = {
        "schema_id": TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID,
        "schema_version": TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_VERSION,
        "study_id": study_id,
        "as_of_date": as_of_date,
        "query_registry_ref": QUERY_REGISTRY_REF,
        "taxonomy_ref": TAXONOMY_REF,
        "source_design_refs": [
            {"source_id": source_id, "ref": ref}
            for source_id, ref in sorted(
                {
                    (design["source_id"], design["design_ref"])
                    for design in active_coverage_designs
                }
            )
        ],
        "cells": output_cells,
    }
    result = validate_document(
        matrix, get_schema(TOPIC_PLATFORM_COVERAGE_MATRIX_SCHEMA_ID)
    )
    if not result.valid:
        raise ValueError(f"coverage matrix failed schema validation: {result.errors}")
    return matrix


def write_topic_platform_coverage_matrix(
    repo_root: str | Path = ".",
    *,
    output: str | Path = DEFAULT_MATRIX_PATH,
    study_id: str = STUDY_ID,
    as_of_date: str = DEFAULT_AS_OF_DATE,
) -> Path:
    """Build and write the deterministic matrix snapshot; returns its path."""

    repo_root = Path(repo_root)
    matrix = build_topic_platform_coverage_matrix(
        repo_root, study_id=study_id, as_of_date=as_of_date
    )
    target = Path(output)
    if not target.is_absolute():
        target = repo_root / target
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dump_json(matrix), encoding="utf-8")
    return target
