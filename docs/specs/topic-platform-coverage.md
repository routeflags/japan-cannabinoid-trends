# Topic × platform coverage matrix

## Purpose

This schema defines a structured, evidence-linked snapshot for maximizing coverage as the study's topic set and suitable source set grow. The current 63 search topics and four current platform attributes are point-in-time contents, not schema limits.

The matrix is a derived status inventory. It does not replace the query registry, taxonomy, source-specific designs, declarations, run records, catalog, or validation results. It stores identifiers, status values, and evidence references only; never payloads, post text, personal data, secrets, or research conclusions.

## Grain and shape

A cell represents one:

```text
study × compound_id × source_id × attribute_id × query_id
```

Use one cell per exact query and platform attribute. `query_id` is nullable only for a source-design row that has no query identifier yet. This avoids compressing CBX's multiple `compound_general` queries or THCNM's two YouTube queries into one ambiguous status. Each `attempts` item records its own source study, run ID, source outcome, adoption state, design match, window, observation unit, retention state, and evidence reference.

Examples of `attribute_id` are `google-trends-12m`, `google-trends-5y`, `youtube-product-liquid`, and `x-compound-general`. Source-specific attributes may be added without changing the common row shape. A topic with multiple required queries has multiple cells, one per query; category/platform summaries are derived by aggregation.

The matrix envelope uses `topic-platform-coverage-matrix-v1`; each cell uses `topic-platform-coverage-v1`. Cerberus checks shape, IDs, enums, `YYYY-MM-DD` date format, and unknown fields. Calendar-date validity, uniqueness of cells, query/design foreign-key matching, and whether the derived state follows from attempts are semantic checks for a builder/audit.

## State dimensions

Keep design scope, progress, and source-native attempt outcomes separate.

### `design_state`

- `in_scope`: this topic/source/attribute combination is included in the current study design.
- `out_of_scope`: the study explicitly excludes it.
- `not_designed`: no source-specific design currently defines it.

### `progress_state`

- `covered`: the exact query/attribute has compatible adopted evidence.
- `partial`: the adopted result has an explicit partial-result limitation.
- `reinvestigation_needed`: an attempt returned a no-result outcome such as `NO_DATA` or `NO_VIDEOS`; preserve that exact outcome on the attempt and review query, window, and attempt history. This does not imply zero observations or authorize a retry.
- `unperformed`: the cell is in scope but has no recorded attempt.
- `reconciliation_required`: source-side records, raw-only legacy evidence, or cross-study runs exist but are not yet verified as matching this study's design and provenance requirements.
- `not_applicable`: the cell is out of scope or not designed; do not use this instead of `unperformed` for an in-scope cell.

### `attempts[*]`

Keep result and provenance dimensions separate:

- `source_outcome`: `observed_nonzero`, `observed_zero`, `NO_DATA`, `NO_VIDEOS`, `HTTP_429`, `collection_failed`, or `unknown`.
- `adoption_state`: `adopted`, `adopted_partial`, `not_adopted`, `source_recorded_unverified`, `raw_only_legacy`, or `not_assessed`.
- `study_relation`: `current_study` or `cross_study_candidate`; cross-study evidence never counts as current coverage until the design match is established.
- `design_match`: `matches`, `different_design`, or `unknown`.
- `window_id`, `observation_unit`, and `retention_state` support exact reconciliation. `source_status_raw` preserves source-native wording where available.

A `NO_DATA` / `NO_VIDEOS` outcome can derive `progress_state=reinvestigation_needed` but must retain its exact outcome. HTTP 429 remains a request failure, not a no-result observation. A documented source-side record or raw-only legacy series can be represented without calling it adopted.

For X in the current matrix, all 63 topics are in the design. Seven have documented source-side records, but the X data are not currently cataloged/adopted in this checkout; represent them as `reconciliation_required` with `adoption_state=source_recorded_unverified` until provenance and retention are resolved. The remaining 56 are `unperformed`. Cross-study X records are attempts/evidence candidates, not current-study coverage until the match is established.

## Evidence and scope rules

1. Resolve topic IDs and category labels from the current taxonomy; do not duplicate taxonomy labels into the matrix as a second source of truth.
2. Resolve query IDs from `metadata/queries/query-registry.json` and source scope from the relevant source design. Query registry lifecycle values such as `active` are not collection outcomes.
3. Keep time windows separate. Google Trends 12-month and 5-year are different attributes; do not aggregate their series or outcomes into a single platform status.
4. A source-native adopted run is not automatically equivalent to a global validation, acceptance, publication approval, or task-manager state. For X, a README/source-side checkmark is not an L1/catalog adoption.
5. A cross-study attempt is marked as a candidate and reconciled by query, window, observation unit, and retention conditions; never count it as current-study coverage automatically.
6. `compound_identity_unverified` is an administrative taxonomy category, not a chemical class or route. Coverage of the registered string does not confirm the chemical content of results.
7. Coverage expansion does not collect by itself. Any generated run must use the existing source workflow and satisfy applicable privacy, rights, retention, access, and source-policy controls. Publication remains a separate gate.

## Snapshot builder

The deterministic snapshot is
`datasets/cannabinoid-raw-collection/metadata/topic-platform-coverage-matrix.json`.
Regenerate it with the callable
`validation.topic_coverage.build_topic_platform_coverage_matrix` or the CLI
`python -m validation.cli build-topic-coverage --output <path>`.

The builder reads only committed metadata: the query registry, compound
taxonomy, study query design, data catalog, staging declarations,
`run_metadata.json` files, the study methodology status table and the README
documented X column. It never opens raw payload, result, comparison or
timeseries contents. Each cell retains source-native units, identifiers,
status candidates and evidence references; raw values and prose are not copied
into the snapshot.

## Source-design declarations

The coverage axes are declared in
`datasets/cannabinoid-raw-collection/metadata/query-design.json` under
`coverage_source_designs`. Each active design names a `source_id`, a
`query_intent_id`, and one or more attributes (`attribute_id`,
`source_timeframe`, `observation_unit`, `retention_state`). The builder derives
the grid and `source_design_refs` from these declarations; it does not cap the
matrix at the current 63 topics or four attributes. Adding an active design or
an active query adds its cells without changing the builder, while evidence
ingestion for a new source remains a source-specific adapter. An active design
that matches no active query fails closed.

The grid follows the declared source designs:

- `google-trends-12m` and `google-trends-5y`: one cell for every active
  `compound_general` query (both attributes).
- `youtube-product-liquid`: one cell for every active `product_liquid` query
  declared by `metadata/query-design.json`.
- `x-compound-general`: one cell for every active `compound_general` query
  (the source-level target applies to every registered topic).

Multi-query compounds (CBX's three `compound_general` queries, THCNM's two
`product_liquid` queries) therefore remain separate cells. Adopted coverage is
proven only by a cataloged run in the study lineage (or a matched previous-study
catalog alias) whose run metadata matches the exact canonical query text and
attribute. Registered variant spellings do not cover the canonical cell.

Progress is derived from attempts in this order: a current-study design-matched
`adopted` attempt gives `covered`; otherwise `adopted_partial` gives `partial`;
otherwise any `NO_DATA`/`NO_VIDEOS` attempt gives `reinvestigation_needed` while
keeping that exact source outcome; otherwise any remaining attempt (for example
`HTTP_429`, raw-only legacy, documented-only X or source-side evidence) gives
`reconciliation_required`; otherwise the cell is `unperformed`. A
`cross_study_candidate` attempt never counts as current-study coverage.

A documented-only X record is represented with
`adoption_state=source_recorded_unverified` and
`progress_state=reconciliation_required`. A raw-only inherited legacy series is
represented with `adoption_state=raw_only_legacy` and
`progress_state=reconciliation_required`; neither is adopted coverage. Where a
documented outcome has no machine-readable run record, the attempt preserves
the documented enum outcome and its evidence reference instead of fabricating
a run ID, window or observation.

## Coverage-expansion cycle plan

The next cycle's dispositions are committed as
`datasets/cannabinoid-raw-collection/metadata/plans/coverage-expansion-cycle-20261222.json`
(`coverage-expansion-cycle-v1`). Regenerate it with
`validation.coverage_expansion.build_coverage_expansion_cycle` or
`python -m validation.cli build-coverage-expansion-cycle --output <path>`.
The builder reads the same committed metadata as the matrix builder and never
opens raw payload, result or timeseries contents; the output regenerates
deterministically.

Every cell whose `progress_state` is `reconciliation_required`,
`reinvestigation_needed`, or `unperformed` receives exactly one disposition
entry; covered, partial and not-applicable cells receive none. Each entry keeps
the query-level cell identity, original `matrix_progress_state`, source
outcomes, adoption states, observation units, retention states and evidence
references. `resolution` is always `unresolved`: the plan never promotes
unresolved evidence to adopted coverage and never changes the matrix. The
dispositions distinguish:

- `candidate_evidence_unresolved`: raw-only legacy evidence that still needs
  lineage/design reconciliation through the normal adoption workflow.
- `source_record_unverified`: a documented source-side record with no
  machine-readable run/provenance yet.
- `request_failure_unresolved`: request failures such as HTTP 429; they are not
  no-result observations, zeros, or retry authorization.
- `no_result_review_required`: `NO_DATA` / `NO_VIDEOS` outcomes stay exact and
  require query/window/attempt review, never `observed_zero`.
- `unperformed_in_scope`: an in-scope cell with no recorded attempt, left
  `unplanned` until a source-specific plan and policy check exist.
- `unresolved_requires_review`: fallback for any other unresolved cell.

`planning_state` is `review_required` for reconciliation and reinvestigation
cells, and `unplanned` for unperformed cells. `triage_phase` maps each entry to
the reconcile phase or the review/plan phase. The plan is a disposition record,
not collection or publication authorization; standard source workflow,
privacy, rights, access, retention, and source-policy controls still apply
before any collection, and publication remains a separate gate.
