---
name: study-compound-extension
description: Maximize defensible, reproducible topic-by-source coverage in existing studies by expanding registered compounds and source designs while preserving identity uncertainty, provenance, privacy, and publication boundaries. Use when auditing coverage gaps, adding topics or sources, standardizing compound forms, or updating coverage matrices.
---

# Maximize defensible topic-source coverage

The goal is to maximize the amount of **meaningful, reproducible domestic trend evidence** across registered topics and appropriate sources, not to maximize row counts or claim certainty. The current 63-topic registry and current platform set are snapshots, not ceilings; future topic and source additions are expected. Expand the registry and source set as evidence and the study's measurement purpose support them; do not treat current counts as caps. Do not claim an exhaustive universe of chemically possible compounds, invent identities, or collect from every platform regardless of measurement fit.

This skill expands an existing study's topics and source coverage while preserving provenance and uncertainty. Under the owner's standing maximization mandate, evidence-supported topic additions and suitable shared source designs do not require a separate owner approval per topic or source. It does not create a new study, publish, or widen a release slice. Do not add a per-run owner sign-off phase; create execution plans and use the standard source workflow. Still honor any specific legal, privacy, redistribution, access, or paid-service gate required by `AGENTS.md` or the source contract, and ask only when such a concrete gate or unresolved evidence boundary remains. Apply `AGENTS.md` first; this skill sequences the evidence-first coverage work.

Keep two things apart throughout. A **term** is a substance name the owner wrote (for example `THCB`). A **compound** is the taxonomy concept that term resolves to. A term is a search string; a concept is a registered identity. Registering a term does not establish a chemical identity, and the classification it carries is a registration label that must be marked when it is provisional (section 2).

## Query-topic granularity and chemical identity

Record the **scope of the search topic** separately from the **strength of chemical identity evidence**. A term can be clearly scoped as a family while still lacking a single-substance identity; a specific-form query still does not establish that returned search results concern that form.

Use these distinctions in the owner decision record and concept `skos:scopeNote`:

- **Literal / generic string:** the owner named a term but did not define its chemical expansion. Do not infer a family, synonym, isomer, structure, or constituent from the spelling.
- **Family scope:** a term intentionally covers more than one substance (for example, a homologue family or an acetate family) without selecting one member. Record whether the owner explicitly confirmed that family, or whether it is only treated as isomer-unspecified because the owner confirmed the base name but named no isomer. Do not report the latter as an owner-confirmed family.
- **Form-level inventory candidate:** a source-supported distinction such as Δ8 versus Δ9, an acid versus neutral form, or an acetate is a separate dictionary row even when it is not yet a registered search topic or has never been collected. Record its evidence level and gaps; if it is not registered, say `unregistered`, `no query`, and `no run` rather than omitting it.
- **Registered form-specific topic:** a named distinction becomes a study search topic when the owner enumerates or explicitly authorizes it for registration. Register only the authorized forms; do not silently turn every literature-known variant into an active registry concept.
- **Single-substance / stereochemical identity:** assert a specific structure or identifier only when the source evidence supports that exact level, including stereochemistry where the identifier requires it. A taxonomy route/category label is not evidence of isomer resolution; unspecified stereochemistry is a recorded evidence limit, not a reason to omit the form from the inventory.

If an owner explicitly splits a generic or family term, keep the prior broad term and its query/run history as a separate literal or family-level topic. Add new concepts and query IDs for the specified forms; never retarget an old query or distribute its historical runs among the new forms. Do not assert a `skos:broader`, `skos:narrower`, `skos:related`, or `skos:exactMatch` relationship merely because the names share a stem. Changing the old broad query's lifecycle status is a separate scope decision. When active `compound_general` queries feed comparison policies, report the additional design requirements they create; these are not collection failures or observations.

## Required order for form-level standardization

Follow this order; **do not require registration before documenting a supported form**.

1. **Capture the standing maximization mandate and current baseline.** Determine the study, current registered topics, source designs, candidate forms, and source gaps. Treat registry counts and platform lists as point-in-time baselines, not caps. Separate inventory, registration/design, collection, and publication work, but do not add a per-topic approval gate for evidence-supported scope expansion.
2. **Build the evidence-first form inventory.** Start from every in-scope dictionary term and inspect the repository's authoritative evidence. List each structurally distinct form the evidence supports within the bounded scope, including forms with no query and no run. Record the position isomer and acid / neutral / ester distinction where supported; specify stereochemistry only as far as the source does. Distinguish registry or nomenclature records, legal structural listings, and analytical identification in products; do not imply they establish the same fact.
3. **Mark uncertainty instead of blocking rows.** For each inventory row, record source, what it establishes, and what remains unresolved. Use `unregistered`, `no query`, and `no run (uncollected)` while a candidate is being screened or when evidence/relevance is insufficient. When repository evidence supports a distinct, study-relevant topic under the standing maximization mandate, promote it to the registry and retain `no run` until collected. A missing identifier, product detection, query, or collection does not by itself exclude a supported candidate from the inventory. If a name is too ambiguous to resolve to a structure, record it in a separate unresolved-terms view rather than inventing a form.
4. **Crosswalk terms to forms.** Keep generic, family, and market-language terms as their own search-topic scope. Map a term to a specific form only when evidence supports that relationship; otherwise write `unresolved` or `isomer unspecified`. Preserve existing broad queries and historical runs; never redistribute them among forms.
5. **Promote evidence-supported candidates to topics as part of coverage maximization.** When repository evidence supports a distinct topic and it is relevant to the study's purpose, add it as a separate concept/query even if it is uncollected; preserve identity uncertainty and do not infer relationships. Keep speculative candidates and unresolved owner-only strings in the candidate inventory rather than presenting them as established compounds.
6. **Extend shared source designs without per-topic approval gates.** For suitable sources, define one reusable source-level design and apply it across the relevant topic set. Record measurement unit, query mapping, time/window rules, limits, and privacy/retention constraints. Update taxonomy, query registry, study design, provenance, README, coverage display, tests, and exports as applicable. Report comparison-policy and required-coverage effects.
7. **Plan and execute through the standard source workflow; do not wait for per-run owner sign-off.** Registration/design alone is not a reason to run a collector: first make the run plan reproducible and apply any standing source, privacy, legal, access, retention, or paid-service gate required by project policy. Preserve each attempt and outcome; publication remains a separate gate.

## Instruction order and decision continuity

1. Track owner directions by **decision, scope, and sequence** in the current conversation and the owning issue record. A later explicit scope or baseline decision supersedes earlier open questions or provisional proposals within that scope; do not keep asking a question the owner has already answered.
2. Treat an unambiguous `yes` / `y` / `ok` as acceptance of the immediately preceding single recommendation. If the preceding message offered multiple alternatives, do not guess which one was accepted: restate the one unresolved choice once, narrowly.
3. A request to "report only" or not edit is scoped to that response/task; it does not cancel an explicit later request to update a file. Conversely, a request for a proposal or report does not itself authorize file edits, collection, publication, or a lifecycle change.
4. When the owner sets a precision baseline for a whole group, apply it consistently across the in-scope dictionary and mapping views, not only to the last example. Under the standing maximization mandate, promote evidence-supported, study-relevant candidates into the growing topic set without per-topic approval; preserve identity uncertainty and list unsupported/speculative forms separately. Include uncollected topics explicitly and never infer a structure or relation from a query string.
5. Separate state and execution consequences without creating redundant approvals: taxonomy/form granularity, query-registry lifecycle, source coverage design, collection attempts, and publication approval are distinct records. The maximization mandate authorizes evidence-backed topic/source-scope expansion without per-item sign-off, but does not override project-specific collection safeguards or publication gates. Preserve family-level queries and existing run assignments when adding more-specific forms.
6. Before asking a follow-up, check the latest applicable owner decision, the relevant issue record, and the query/taxonomy registries. Ask only about a specific unresolved boundary or authorization; state the recommended default and its effects once. Never ask whether `<term> リキッド` is a chemical alias: the owner-defined meaning is the platform-specific pseudo-scope element in section 2, and its query intent belongs in the query registry, not SKOS.

1. Record the study ID, the terms being added, the sources being extended, and who decided the scope. Work only in the owning study; do not fill gaps from another study's records.
2. Read the study's `README.md`, `methodology.md`, its context contract under `docs/domain/contracts/`, and `docs/specs/raw-data-policy.md`. Compare the declared sources with source gaps. Add a shared source-level design for each suitable missing source under the maximization mandate; do not treat the current source set as a ceiling or create per-topic methods. Record measurement unit, query mapping, time/window, limitations, privacy, and retention. Stop only for a specific external/legal/privacy/paid-service gate or unresolved evidence boundary.
3. Apply the standing maximization mandate to add evidence-supported, study-relevant topics beyond the current registry baseline; also register every term an owner explicitly enumerates. An unregistered canonical identity, an unconfirmed chemical identity, or an uncertain route placement is a reason to record uncertainty (section 2), not a reason to omit a supported topic. If evidence does not establish a distinct topic, keep it in the candidate/unresolved view rather than inventing a compound.
4. Under the maximization mandate, register each evidence-supported, study-relevant topic identified by the inventory, and register every term an owner explicitly enumerates. When an instruction also states a count that disagrees with its own list, register the enumerated terms and record the discrepancy as an open question; never invent terms to reach the stated count.
5. Decide before collecting whether an existing adopted run can be reused. Reuse is recorded as reuse with a run ID, never presented as a new collection.
6. Do not ask the owner to approve each evidence-supported topic, shared source design, or concrete run plan. Use the maximization mandate and established source contracts. Ask only when the evidence cannot resolve a material boundary or a project-specific legal, privacy, access, paid-service, or publication gate requires a decision. Never infer scope from a filename or from rows a payload happens to contain.

## 2. Register the compound concept

A query cannot exist without the concept: G2 rejects a registry row whose `compound_id` is not a compound notation (`QUERY_COMPOUND_UNREGISTERED`, `src/validation/query_semantics.py`). Registering a term therefore includes its concept, and that is scope work, not a second scope decision.

1. Reuse the repository's identity when it already exists in `metadata/taxonomy/compound-taxonomy.skos.jsonld` (notation, labels, category, identifiers). `research/regulatory-status/` may document a name, but it does not define concept IDs, and `metadata/taxonomy/thc-regulatory-knowledge-graph.json` organizes THC isomers rather than compound notations — do not derive an ID from either (ISS-20261110-TAX-039). Reuse is the normal case and needs no new taxonomy judgement.
2. When no concept exists, add one in the repository's existing convention:
   - `skos:notation`: `compound_` plus the lowercase term with non-alphanumeric characters replaced by `_` (precedents `compound_thc_o`, `compound_h4cbh`, `compound_hhbd`, `compound_2ag`; e.g. `10-OH-HHC` → `compound_10_oh_hhc`).
   - `@id`: `jptr:compound-` plus the notation token with `_` replaced by `-` (precedents `compound_thc_o` → `jptr:compound-thc-o`, `compound_h4cbh` → `jptr:compound-h4cbh`).
   - `skos:prefLabel`: the term as the owner wrote it, in `en` and `ja`. Do not translate a code name into a chemical name (HHBD / H4CBH / THCNM precedent).
   - `skos:altLabel`: only lexical aliases or spelling variants with a recorded basis that denote the same concept. Never add `<term> リキッド` here: it is the study's `product_liquid` query string, a platform-specific pseudo-element (notably a Japanese product-language proxy when a platform such as YouTube has no geo filter). It is not a compound synonym, chemical form, geographic filter, or evidence that results concern that substance. Keep it in `metadata/queries/query-registry.json` and the study's query crosswalk; it does not establish chemical identity or result content.
   - `skos:broader`: one of the six existing categories, and the parent's `skos:narrower` must list the concept (`tests/validation/test_taxonomy.py` requires a category and a symmetric pair).
3. Do not decide alias-versus-separate-concept by convenience. Add a second concept when the term is not established as another name for an existing concept; when the sources do establish that it is a name for one (THA → THCNM), register a `skos:altLabel` (and query variant) instead. When the instruction gives no basis for the relationship — an acid form, a positional variant, a marketing spelling — register the term as its own concept, assert no relationship beyond what is documented, and record the open question in the scopeNote. Never merge two named terms into one concept silently.
4. Do not assert what has not been verified. Omit `skos:exactMatch` (ChEBI / Wikidata), CAS, PubChem, IUPAC names and chemical class when the term has no verified basis (CBX / H4CBH / HHBD / THCNM precedent); never fill them by inference, and when the owner's instruction says to ignore URLs, record that external verification was not performed rather than that no identifier exists.
5. Record uncertainty in the places the schema actually supports. The taxonomy has no structured verification field, and the query registry has no identity field — its `status` enum (`active` / `deprecated` / `experimental`) is a lifecycle field, and unknown fields are rejected. Free text is the supported mechanism: `skos:scopeNote` (en and ja), `metadata/taxonomy/iptc-mapping.yaml` (`mapping_type: "none"` with notes, or a `deliberately_unmapped` group with a reason), and the provenance ledgers. Write **UNCONFIRMED** / provisional there, say what it covers, and say what would resolve it. Do not add a new schema field for it.
6. A provisional route placement is a registration label, not a verified classification. State in the `skos:scopeNote` that the placement is provisional, what it is based on, and that different evidence would move it (THCNM precedent). A placement made only to satisfy `skos:broader` must say exactly that.
7. Do not quietly overturn a decided taxonomy state. `compound_rare` is intentionally empty, and `tests/validation/test_compound_rare_membership.py` names `compound_cbdp` / `compound_thcp` as concepts not to be created. A batch that adds either, or adds any rare member, must record the superseding decision and update the test, the `docs/provenance/compound-taxonomy.md` ledger and the issue record in the same change (ISS-20261015-TAX-027).
8. Update every layer a new concept touches, in the same change: `metadata/taxonomy/iptc-mapping.yaml`, `docs/data-dictionary.md` §6.4, `docs/provenance/compound-taxonomy.md` (basis per concept), the issue record under `docs/issues/` for the decision, and the regenerated `exports/taxonomy/*` via `bash scripts/export/export-taxonomy.sh` (never hand-edited). `tests/validation/test_taxonomy_consistency.py` mirrors §6.4, checks the IPTC coverage declaration and pins the export label counts, so those expectations move with the concepts.
9. `metadata/provenance/evidence-registry.json` pins the hashes of both the taxonomy (`ev-compound-taxonomy`) and the query registry (`ev-query-registry`); a mismatch is an error. Record a new witnessed observation (new `sha256`, new `observed_at`, note naming this change) instead of editing the previous one.

## 3. Register canonical queries

1. Add every query the compound needs to `metadata/queries/query-registry.json` with `query_id`, `compound_id`, `intent_id`, `language`, `canonical_text`, and `status`; the item schema has exactly those fields and rejects extras.
2. For a batch, give every term the same query set the study's design declares — in the cannabinoid study, `<term>` (`compound_general`) and `<term> リキッド` (`product_liquid`), one `query_id` per term per intent. A term is not registered with fewer queries because its identity is less certain.
3. `query_id` and `canonical_text` are stable identities. Never retarget an existing entry to a new term; add a new ID and deprecate the old one explicitly. Do not give a term a second ID when it is already registered.
4. Add spelling or wording variants to `metadata/queries/query-variants.json` only when a collector uses them or a recorded basis exists; do not pre-create variants for strings that have never been collected (CBC / CBDV precedent).
5. Register the new queries as `active`, the lifecycle state used for a registered but uncollected query; `status` does not carry identity uncertainty.
6. Validate the registry before a collector or declaration refers to a new ID: `make gates GATE=registries`.
7. When a family term is split into specific forms, keep its existing `query_id`, `canonical_text`, status, and run assignments unchanged. Create new stable IDs for the owner-enumerated forms. Do not add the specific forms as `skos:altLabel` variants of the family or reuse the family query's coverage for them. The owner must decide separately if the family query should remain active for future coverage or become deprecated.

## 4. Update the study query design

1. Update `datasets/<study-id>/metadata/query-design.json`, the authoritative declaration of what counts as primary coverage for that study and source.
2. Treat the design as a declaration of coverage requirements, not a run-state snapshot. Do not add `declared_not_yet_collected`, `not_collected`, run counts, or similar per-query state to `compound_set`; the current validation contract explicitly forbids those stale-state fields (`tests/validation/test_registration_state_batch.py`). Record a newly registered query with no run in the study README and query inventory, and let the source audit report current coverage. Use `excluded_compound_ids` only for an explicit comparison-scope decision, not to hide an uncollected query.
3. Record the primary intent(s) and every out-of-primary intent. A retained run outside the design stays raw evidence: it never completes coverage for the compound and is never a required companion run.
4. In the current cannabinoid study, YouTube's primary query is `<compound> リキッド` (`product_liquid`), a query-only pseudo-scope element for an API without country selection; it is not a taxonomy label, chemical synonym, or confirmed product classification. Bare compound terms are retained out-of-scope evidence. This is an example only: the study's declaration is authoritative, and other studies or sources may declare a different design. Registering an active primary query expands the required-query set, so `make audit-youtube-coverage` will report it as uncovered until a run exists — that is coverage state, not a zero observation. Active `compound_general` queries may also expand every comparison policy that uses the query registry as its authority; report that design impact separately.
5. Put the identity/scope caveat where a reader of the design meets it using fields supported by that design (for example `identity_caveat` and `limitations`). Do not invent `coverage_state_note` or other schema fields, and do not put run-state data into coverage counts.
6. Update project-level mirrors such as `project.json` `queryDesign` only where the repository keeps them; they must not become a second source of truth for coverage.

## 5. Classify retention, then collect through the source-specific workflow

Registration is not a result. A registered term with no run is uncollected: do not report it as zero, collection-failed, or partial, and do not launch a collector merely because a registry row was added. Under the standing maximization mandate, reconciling a source's run history may include producing new runs for eligible gaps using its shared design and standard workflow; no per-run owner sign-off is required. This state belongs in reader-facing documentation and coverage audits, not as a per-term run-state field in `query-design.json`.

### Owner-confirmed serial collection checkpoints

Collection scope is the exact tuple `(compound / term, source, query_id, plan/window, attempt)`. A page/plot request or a broad request to “get missing data” does not authorize every missing source, period, or plan.

When an applicable source contract, privacy/access restriction, or explicit owner instruction requires serial confirmation:

1. Before a live request, state the exact registered term and `query_id`, source, plan ID, geo, timeframe/window, whether it is a first attempt or retry, and the known prior outcome. Run the plan gate before collection.
2. Execute only that one confirmed plan/attempt. Do not chain the same compound’s other periods or sources, and do not fan out across the remaining compounds.
3. Report the `run_id`, observed status, and L1 outcome immediately, then stop for owner confirmation before the next plan, retry, source, or compound.
4. “Wait, then retry” requires the owner’s stated wait interval or an explicit later signal. If the interval is missing, ask; never retry immediately or choose an interval on the owner’s behalf.
5. A failed / `NO_DATA` / quarantined attempt is not adopted data, not zero, and not plot input. Preserve it in quarantine and wait for the next decision.

### Collection workflow

1. **Classify raw retention first** (`docs/specs/raw-data-policy.md` §5). The two states are `git_tracked` (the payload is committed Repository Storage) and `git_untracked` (the payload is not committed; a local copy may exist, and the repository keeps only non-content provenance). They describe Git tracking, not whether a local raw copy exists.
   - Use the `config/storage-policies.json` default for the source kind. If an owner, legal, or publication review decision sets a different state, record `metadata/provenance/retention/<date>-<slug>.json` (`record: "raw_retention_decision"`) with `retention_status`, `reason`, `decision_reference`, `decided_by`, `decided_at`, and a separate `publication_status`. Do not infer a legal conclusion; record the decision that exists.
   - `git_tracked`: keep the payload immutable and commit it with the run; a clone must substantiate it.
   - `git_untracked`: never add raw rows to Git. The local payload may stay under `data/raw/<source>/<run-id>/` (ignored). The repository keeps the declaration, the retention decision, the catalog/aggregates, and any available SHA-256; when the payload is absent from a clone, report the run as `not_repository_retained`, not missing.
2. Use the source's adapter (`src/collection/adapters/<source>/` or `src/collection/<source>/`), its collector configuration, and the matching source workflow in `.github/skills/` or `.agents/skills/`. For Google Trends, use `.github/skills/research-google-trends/SKILL.md` and the repository pipeline.
3. Write a new `data/raw/<source>/<run-id>/` directory. Never edit, normalize, or deduplicate raw data in place, and never replace a failed collection with a later successful one. For a `git_untracked` run this directory is local only; never add it to Git (staging into `.staging/` is local).
4. Record request conditions separately from the observed data range. A Japanese query is not a geographic filter, and a returned date range is not the search window.
5. Gate the new run with `scripts/validation/run-gates.sh run <run_metadata.json>`; a rejected run is quarantined, not deleted (`docs/specs/collection-pipeline.md` §5-6).

## 6. Adopt external payloads with provenance

1. For a payload obtained outside the pipeline, commit a `staging-declaration-v1` document under `metadata/provenance/declarations/` (`docs/specs/collection-pipeline.md` §3.4). Include the SHA-256, `query_id`, request conditions, observation window, timestamps and their basis, declared counts, and limitations.
2. For a `git_untracked` run, staging and adoption operate on the local payload only. After adoption, confirm that `git status` and `git ls-files` show no raw payload; never use `git add -f` to force it into the repository. The repository evidence is the declaration, the retention decision (when one exists), the catalog, and derived aggregates.
3. Verify every hash and count against the payload. The schema has no `unknown`: an unconfirmed value blocks adoption instead of becoming a placeholder.
4. Keep the requested window (`date_filter`, `reference_time`, limits) separate from the observed range derived from the payload. Mark a declared absolute window as declared, not collector-enforced.
5. Commit the declaration, then run `make stage DECLARATION=<file>`. Inspect `.staging/` before `make adopt-all`, which adopts every staged candidate.
6. Never rewrite a declaration after staging; run metadata pins its SHA-256. Record later corrections as a new `metadata/provenance/corrections/<date>-<slug>.json` document (`record: "declaration_correction"`) with the original and corrected paths and hashes, per-run basis, and a statement that raw was not changed.

## 7. Update catalog, coverage, and documentation

1. Regenerate the study catalog (`.venv/bin/python -m storage.cli catalog --study-dir datasets/<study-id> --persist`) only where the checkout holds the full expected raw state. A partial raw checkout silently drops runs from catalogs, coverage tables, and snapshots.
2. Update the study README, methodology, `data/README.md`, coverage tables, and any project coverage summary so the new compound, run IDs, counts, and observed ranges are traceable.
3. Record each new query in `docs/provenance/query-inventory.md` §1 with its basis, and state explicitly when there is no run (the CBC / CBDV precedent: "run なし", not collected, not zero).
4. Keep the identity status readable from the documentation: taxonomy scopeNote for the concept, `metadata/taxonomy/iptc-mapping.yaml` for the identifier standing, `docs/provenance/compound-taxonomy.md` for the basis, and the study design for the coverage caveat. Do not let a documented "unconfirmed" turn into an unmarked assertion in a README or a table.
5. Update downstream distribution scope explicitly. Adding a compound to a study does not add it to a release; record the change in the release slice's own declarations or documentation and treat widening or narrowing the slice as a release decision.

### Evidence-based platform-status matrices

When reporting topic progress from collection records, build an explicit Cartesian product instead of assigning one global status to a compound category:

1. Use each unique registered `compound_id` as the topic unit. Join its `skos:broader` category from `metadata/taxonomy/compound-taxonomy.skos.jsonld` and its source/query design from the registries and study design. Do not treat `compound_identity_unverified` as a chemical class or route.
2. Create one long-form row for each `(compound_id, platform attribute)` pair. For the current cannabinoid matrix, the attributes are Google Trends 12-month, Google Trends 5-year, YouTube, and X; this is an example, not a fixed platform list. Derive axes from the study's current and owner-approved source designs, keep time windows separate, and identify proposed/not-yet-designed sources separately from in-scope but uncollected pairs. If the requested table is category-level, aggregate rows by `(broader category, platform attribute)` and report the denominator and count for every observed outcome. Include registered categories with zero topic rows as `no registered topics`, not as uncollected topics.
3. Source outcome definitions:
   - `adopted` / `✅`: the run declaration passed L1 and is cataloged. This does not mean end-to-end validation, acceptance, chemical identity confirmation, publication approval, or a task-manager state.
   - `adopted_partial`: an adopted run with a documented partial-result limitation. Keep it separate from complete adopted coverage.
   - `NO_DATA`, `NO_VIDEOS`, and HTTP 429 are recorded attempt outcomes, not adopted observations and not `observed_zero`. Preserve attempt/run history; if a later retry changes the current outcome, report the latest outcome without deleting the earlier failure.
   - For a reader-facing action summary, group `NO_DATA` and `NO_VIDEOS` under a derived flag `reinvestigation_needed`, while retaining the exact `source_outcome` (`NO_DATA` or `NO_VIDEOS`) alongside it. This means review the query, plan/window, evidence and attempt history, then decide whether another method or owner-authorized retry is warranted. It does not mean data exists, prove that a retry will help, or authorize an automatic/live retry. Keep HTTP 429 as a distinct request-failure outcome rather than silently merging it with no-result outcomes.
   - `not_collected` means no attempt is recorded for an in-scope query. `out_of_scope` / `設計外` means the authoritative source-specific design does not cover that topic-platform pair; it is not a result, missing data, failed collection, or a zero observation. Resolve it from the source's actual design and source-specific records, not from an empty catalog. `設計外` does not claim the platform has no data or that another study cannot cover the topic. A scope change requires an explicit design decision before collection.
   - When the owner expands a source's coverage target, include the newly targeted pairs in the progress matrix as `未実施` until records show an attempt or adopted run. This derived progress label is distinct from query-registry lifecycle status and does not authorize collection. For the current cannabinoid X design, the target is all 63 registered topics; 7 have existing X records and the other 56 are in-scope but `未実施`. Their X status is source-specific and is not Google Trends / YouTube L1 status.
4. Derive each value from the authoritative source-specific run/declaration/catalog records and the current study coverage matrix. A topic-level matrix may summarize multiple query intents (for example `compound_general` and `product_liquid`); do not imply that it reports each query separately. For intent-level reporting, use one row per `(compound_id, query_id/intent, platform attribute)` and verify the corresponding run records.
5. Do not use the local task index to fill gaps in global topic coverage, and do not assign task lifecycle states (`open`, `in_progress`, `accepted`, `validated`, `closed`, etc.) to compounds/categories from collection outcomes. Those statuses belong to a scoped task and require that task's own recorded gates. Query-registry lifecycle values (`active`, `deprecated`, `experimental`) are also distinct from collection outcomes.

## 8. Run preflight and postflight checks

```sh
bash scripts/export/export-taxonomy.sh  # after any taxonomy change; never hand-edit exports
make gates GATE=registries             # query/taxonomy/evidence-hash integrity
make audit-raw-retention               # git_tracked / git_untracked decisions + Git index
make audit-raw-completeness            # catalog/declaration/retention claims versus raw
make audit-youtube-coverage            # source coverage; currently YouTube-specific
make audit-distribution-scope          # release slice vs study scope; report-only unless --strict
make audit-new-runs
make audit-publication
make gates
make test
```

- `make audit-snapshots` regenerates tracked audit reports and runs the snapshot guard preflight and postflight. Run it only from a complete raw checkout; it refuses when a `git_tracked` run is absent or a retention decision is invalid, and it does not fail merely because a `git_untracked` run has no local payload. `validation.cli snapshot-guard` accepts `--expected-run-ids` for runs the owner expects but no committed claim names yet.
- Report coverage with the distinct states `observed_zero`, `missing`, `collection_failed`, `partial`, and out-of-scope (retained). Never convert a failure or a missing observation into zero. A `git_untracked` run is not `missing`; report it as `not_repository_retained` (absent) or `local_only_present` (local payload exists).
- Report findings about unrelated runs separately; do not attribute them to this compound.

## 9. Boundaries

- Never record operating cost: no currency amounts, unit prices, budgets, billed totals, estimates, or free/paid pricing notes in tracked artifacts. Write effort as 労力 / 工数 (`AGENTS.md`; enforced by `tests/validation/test_cost_notation_ban.py`).
- Never publish raw social or video rows, even anonymized. Publish aggregates only, and only after the publication review (`AGENTS.md`, COL-030 §4.1).
- Never treat an unverified identity as a reason to drop, merge or hold a term the owner named, and never treat registration as evidence that the substance exists as the term implies. Registration fixes a search string; it does not establish chemistry, and its provisional markings must survive into every downstream document.
- Do not consult external sources when the owner's instruction says to ignore URLs; record the absent verification instead of acting on it.
- Do not use `retainable` / `not_retainable`: those labels read as local raw existence. Use `git_tracked` / `git_untracked` and keep retention separate from publication permission.
- Do not push, publish, delete data, or modify an existing run.

## Completion record

Report the study, sources extended, query IDs, run IDs, the retention status of each run (`git_tracked` / `git_untracked`) and any retention-decision path, declaration and correction paths with SHA-256 values, coverage state per source, documentation and distribution-scope changes, checks actually run, and anything still open. State whether changes are committed.

For a batch, report per term: the term, the `compound_id`, whether the concept was reused or newly registered, the placement and whether it is documented or provisional, the identity facts that remain unverified, and the collection state (`not_collected` with no run). Record any term the instruction did not settle — a count that disagrees with the enumeration, a placement the repository cannot support — as an open question instead of silently resolving it.
