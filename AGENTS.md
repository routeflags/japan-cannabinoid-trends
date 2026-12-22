# [AGENTS.md](http://AGENTS.md)

## Repository Mission

This repository maintains reproducible longitudinal datasets concerning cannabinoid-related trends in Japan. The moonshot is comprehensive domestic trend evidence across all cannabinoid topics registered in the current research dictionaries and all sources declared by study designs, with validated, citable outputs made publicly available through versioned releases. “All” is registry-bounded and does not claim an exhaustive universe of every chemically possible cannabinoid or a census of every platform.

A current published release is one distribution slice of the broader research program, not the boundary of the repository's research scope. New, provenance-backed data outside a released slice may be processed and considered for a later version; do not silently add it to or rewrite an existing DOI-pinned release.

The SEO-operations repository is a publicity and reader-facing communication channel for this research, not a source of truth for data. Guides may explain or publicize released evidence, but must point to the authoritative versioned dataset and preserve its source-specific units, scope, and limitations. Publicity does not replace publication review or data release.

Data may originate from:

- social platforms
- search platforms
- public web sources
- analytics systems
- first-party websites
- e-commerce systems
- other documented research sources

The repository must remain source-agnostic.

Do not design schemas, pipelines, or directory structures around a single provider unless they belong to a source-specific adapter.

---

# Core Principles

All agents operating in this repository must prioritize:

1. reproducibility
2. provenance
3. preservation of source data
4. methodological transparency
5. deterministic transformations where possible
6. explicit uncertainty
7. privacy and redistribution constraints
8. separation of observation from interpretation

Never modify research data merely to make results appear cleaner or more consistent.

---

# Data Architecture

Use the following conceptual pipeline:

```text
SOURCE
  ↓
COLLECTION
  ↓
RAW
  ↓
VALIDATION
  ↓
INTERIM
  ↓
PROCESSING
  ↓
PROCESSED
  ↓
ANALYSIS
  ↓
PUBLICATION

```

These stages must remain distinguishable.

---

# Raw Data Rule

Raw data is immutable.

Agents MUST NOT:

- manually edit raw observations
- silently remove records
- normalize raw fields in place
- overwrite an original collection
- replace an unsuccessful collection with a successful one without retaining provenance

Corrections and transformations belong downstream.

Prefer:

```text
raw/
    ↓
interim/
    ↓
processed/

```

over editing `raw/`.

---

# Source Separation

Source-specific collection logic belongs in separate adapters.

Example:

```text
src/collection/
├── x/
├── youtube/
├── instagram/
├── tiktok/
├── google_trends/
├── google_search_console/
├── analytics/
├── ecommerce/
└── web/

```

Do not force heterogeneous sources into identical raw schemas.

Normalize them only at the appropriate processing layer.

---

# Dataset Structure

Each independent study should use:

```text
datasets/<study-id>/
├── README.md
├── methodology.md
├── data/
│   ├── raw/
│   │   └── <source>/
│   │       └── <run-id>/
│   ├── interim/
│   └── processed/
├── metadata/
└── analysis/

```

Cataloged raw runs live under `data/raw/<source>/<run-id>/` (COL-018(a)).
Do not place run directories directly under `data/raw/`.

A study must be understandable independently from unrelated studies in the repository.

---

# Required Collection Metadata

Every collection run should preserve, where available:

```text
source
collection_timestamp
observation_period
query
filters
parameters
collector
collector_version
API/tool version
pagination settings
maximum result settings
retry number
run identifier
raw record count
deduplicated record count

```

If a field is unavailable, do not fabricate it.

Payloads obtained outside the pipeline are adopted through a committed
`staging-declaration-v1` document (`metadata/provenance/declarations/`),
never by guessing the mapping from the payload. The declaration schema has
no `unknown`: unconfirmed values block adoption instead of being recorded
as placeholders.

Record the API request (relative filters, reference time) separately from
the observed data range. Never treat an observed range as the search condition.

---

# Scope Exclusion: Cost

The study does not measure or report what its collection costs. Cost is not an
observation, not a derived value, and not a reproduction condition, so it has
no place in a dataset, a specification, or a publication.

Do not record monetary cost in any tracked artifact: no currency amounts, unit
prices, budgets, billed totals, cost estimates, or free/paid pricing notes for
a source, and no cost fields (`cost_usd`, `usageTotalUsd`, `costPerCompound`,
`costEstimate`) in declarations, run records, registries, or configuration.

The following remain allowed:

- stating that a collection run is charged for and therefore needs owner
  approval, without an amount (a safety condition, not a record);
- handling payment or credit failures as request states (HTTP 402, exhausted
  credits) in collector code and its error vocabulary;
- monetary values that are observed research data in their own right:
  statutory penalties, product prices, advertising metrics such as CPC. Those
  belong to the dataset that defines them and follow its rules; they are not
  this study's operating cost, and removing them would delete observations;
- vendor price references kept to run a paid collector
  (`.github/skills/apify-*`). They are tool references, not study records, and
  must not be copied into `datasets/`, `docs/`, `research/`, or `metadata/`.

Write effort and workload as 労力 / 工数 (time, labour), never as a cost
figure.

`tests/validation/test_cost_notation_ban.py` enforces the rule over tracked
documents, data, and configuration.

---

# Run Identity

Every collection execution should have a unique run identifier.

Recommended form:

```text
YYYYMMDDTHHMMSSZ-source-study

```

Example:

```text
20260917T120000Z-x-cbx-liquid

```

Repeated runs of the same query must remain distinguishable.

---

# Repeated Collection

Search and social APIs may produce non-deterministic results.

Never assume:

```text
same query + same parameters = same dataset

```

When repeated runs differ:

- retain the run metadata
- calculate differences
- document instability
- define the selection or aggregation rule explicitly

Do not silently select the run that best supports a hypothesis.

---

# Missing Data

Zero observations and missing observations are different states.

Never automatically convert:

```text
collection failure

```

into:

```text
count = 0

```

Recommended states include:

```text
observed_zero
observed_nonzero
missing
collection_failed
partial
unknown

```

---

# Deduplication

Deduplication must be reproducible.

Document:

- unique identifier
- fields used
- normalization applied
- duplicate-selection rule
- records removed

Whenever possible preserve:

```text
raw_count
deduplicated_count
duplicates_removed

```

---

# Derived Data

Every derived field should have a documented derivation.

Example:

```text
monthly_post_count

```

must be traceable to:

```text
source records
→ date normalization
→ filtering
→ deduplication
→ monthly aggregation

```

Do not create unexplained analytical fields.

---

# Cross-Source Analysis

Do not assume metrics from different platforms are directly comparable.

For example:

```text
X posts
Google searches
YouTube views
website sessions
orders

```

measure different phenomena.

Cross-source datasets should preserve source-specific units.

Prefer:

```text
source
metric
value
unit
observation_period

```

over treating heterogeneous counts as equivalent.

---

# First-Party Data

First-party analytics and e-commerce data require additional care.

Before publication, inspect for:

- customer identifiers
- email addresses
- IP addresses
- order identifiers
- transaction identifiers
- precise user-level timestamps
- other potentially identifying information

Prefer aggregated publication.

Never publish secrets, credentials, access tokens, or customer-level private data.

---

# Social Data

Before publishing social-platform records, evaluate:

- redistribution rights
- account identifiers
- usernames
- profile information
- post text
- deleted content
- platform/API terms
- copyright
- privacy implications

Public accessibility does not automatically mean unrestricted redistribution.

When raw redistribution is unsuitable, publish derived or aggregated data plus methodology.

Per-post social-platform datasets are not published, even anonymized
(2026-10-15, COL-030 §4.1): row-level records stay identifiable by time and
engagement patterns. Publish aggregates only, and hold even aggregates behind
the publication review until approved.

---

# Evidence Levels

Agents must distinguish:

## Observed

Directly present in collected data.

## Derived

Calculated reproducibly from observed data.

## Interpretation

Researcher explanation or hypothesis.

Never present interpretation as an observed fact.

---

# Validation

Before publication, validate at minimum:

```text
schema
encoding
date ranges
record counts
duplicate counts
missing values
unexpected nulls
source identifiers
aggregation totals
metadata completeness

```

Processed totals should be reconcilable with upstream records.

---

# Research Claims

Do not infer causality from temporal correlation.

For example:

```text
search volume increased after event X

```

does not establish:

```text
event X caused search volume to increase

```

Use appropriately limited language.

---

# Reproducibility

Prefer executable transformations over manual spreadsheet operations.

When manual intervention is unavoidable, document:

```text
what changed
why
when
by whom

```

Processing code should preferably accept immutable inputs and produce new outputs.

---

# Production Entry Points

Run production through the repository Makefile so invocations stay reproducible:

```text
make test | make stage DECLARATION=<file> | make adopt-all
make platform-trends | make audit-new-runs | make audit-publication
make audit-snapshots | make gates

```

Behind `stage` / `adopt-all` sits the collection pipeline
(`docs/specs/collection-pipeline.md`): a `staging-declaration-v1` document
declares externally obtained payloads, `stage` writes them to `.staging/`
without judging them, and `adopt` applies the L1 verdict
(catalog to `data/raw/<source>/<run-id>/`, or quarantine with the reason
recorded). The producer never decides adoption; the gate never depends on
the code that produced its input.

Do not add side channels that publish, push, or delete data.

Dataset production targets such as `make platform-trends` must write only to
documented downstream layers (for example `data/processed/`) and must preserve
source-specific units. They are not release, upload, or publication actions.

---

# Publication Gate

Before moving data into a public release, verify:

1. provenance exists
2. methodology exists
3. schema is documented
4. transformations are reproducible
5. counts reconcile
6. limitations are documented
7. privacy has been reviewed
8. redistribution conditions have been reviewed
9. secrets are absent
10. release metadata is complete
11. technical standards compliance (SKOS/IPTC/Schema.org where applicable)
12. version/DOI consistency validated

Failure of a publication gate must block release until resolved or explicitly documented.

---

# Documentation Management

Documentation must describe the currently effective specifications, state, constraints, and decision rationale. It must not serve as a duplicate Git change log.

- Prefer direct descriptions of the current state over narratives of how that state evolved.
- Do not repeat routine change dates, additions, corrections, recollections, or before/after differences when they are already traceable through Git history or the authoritative operational records.
- Distinguish repository change history from information necessary to understand or verify research, specifications, and datasets. Preserve scientifically or technically significant history.
- Retain decision rationale, compatibility requirements, provenance, reproducibility constraints, and audit evidence when needed for interpretation, verification, or downstream use.
- Keep each type of information in its authoritative source: Git for repository changes; run metadata and methodology for collection conditions and data provenance; contracts and specifications for normative decisions. Reference the authoritative source rather than copying it.
- Apply these principles to all documentation, not only README files. Avoid redundant statements across documents.

**Removal criterion:** Remove historical commentary when its removal does not impair understanding of the current specification, use, verification, or decision-making, and the information remains traceable in its authoritative source. Do not remove history that is itself research evidence, a methodological requirement, or necessary to explain a material limitation.

---

# Git Rules

Never commit:

```text
.env
credentials
API tokens
private keys
customer-level private data
unreviewed sensitive raw data

```

Raw datasets should not automatically be committed merely because they exist locally.

Review publication eligibility first.

---

# Versioning

Never rewrite a published research release to hide corrections.

Use:

```text
new commit
→ CHANGELOG
→ new release

```

Published versions should remain historically reproducible.

---

# Citation and DOI

The repository is intended to support formal citation and public availability of validated research outputs. Public release is a project goal, but an individual dataset/version must pass the Publication Gate and follow the release workflow before distribution.

Maintain:

```text
CITATION.cff
release metadata
authors
dataset title
version
release date
license information

```

When DOI archiving is enabled, GitHub releases should correspond to identifiable dataset versions.

Do not place a DOI in metadata until it has actually been assigned.

---

# Technical Standards

Social media content classification must comply with open standards.

## Required Standards

| Standard | Purpose |
|----------|---------|
| W3C SKOS | Taxonomy / Controlled Vocabulary |
| IPTC Media Topics | Topic classification vocabulary |
| Schema.org | Web-linked data (SocialMediaPosting) |

## Design Principles

- Separate classification logic from taxonomy definition
- Taxonomy must be classifier-agnostic (LLM/BERT/SetFit compatible)
- Use Concept IDs (notation) for portable classification
- Maintain mapping to external standards (IPTC, ChEBI, Wikidata)

## Repository Locations

```text
metadata/
├── taxonomy/
│   ├── *.skos.jsonld          # W3C SKOS compliant taxonomies
│   ├── iptc-mapping.yaml      # IPTC Media Topics mapping
│   └── classification-rules.yaml
└── schema/
    └── socialmediaposting.jsonld  # Schema.org mapping
```

## Export Scripts

```text
scripts/export/
├── skos-to-rdf.py             # RDF/Turtle export
├── skos-to-schema-jsonld.py   # Schema.org JSON-LD export
└── export-taxonomy.sh         # Unified export runner
```

---

# JSON Files

This repository maintains several JSON files for configuration, metadata, and knowledge representation.

## File Overview

| File | Purpose |
|------|---------|
| `project.json` | Project configuration: scope, data sources, query design, data coverage summary |
| `metadata/datapackage.json` | Frictionless Data Package specification: schema, version, citation |
| `metadata/taxonomy/thc-regulatory-knowledge-graph.json` | THC isomer regulatory knowledge graph: nodes, relations, nomenclature, treaty status |
| `metadata/taxonomy/content-taxonomy.skos.jsonld` | W3C SKOS content classification taxonomy |
| `metadata/taxonomy/compound-taxonomy.skos.jsonld` | W3C SKOS compound classification taxonomy |
| `metadata/schema/socialmediaposting.jsonld` | Schema.org SocialMediaPosting mapping |

## project.json

Main project configuration file.

### Sections

| Section | Content |
|---------|---------|
| `project` | ID, name, description, status, type |
| `scope` | Geographic, topical, and population definitions |
| `dataSources` | X, YouTube, Instagram, TikTok, Google Trends, etc. |
| `queryDesign` | Standardized queries for each compound × media type |
| `thcIsomers` | Quick reference (details in knowledge graph) |
| `dataCoverage` | Summary of compound × media coverage |

### thcIsomers Quick Reference

```json
{
  "thcIsomers": {
    "knowledgeGraph": "metadata/taxonomy/thc-regulatory-knowledge-graph.json",
    "quickReference": {
      "positionalIsomers": 7,
      "stereoisomers": 30,
      "regulatedInJapan": 7,
      "naturalConfirmed": ["Δ8-THC", "Δ9-THC"]
    }
  }
}
```

## thc-regulatory-knowledge-graph.json

Comprehensive knowledge graph for THC isomer regulation.

### Structure

| Section | Content |
|---------|---------|
| `nodes` | Chemical compounds, treaties, schedules, institutions, jurisdictions |
| `relations` | Regulatory relationships between entities |
| `thcIsomers` | 7 positional isomers, 30 stereoisomers, nomenclature mapping |
| `schedule_history` | Historical changes to treaty schedules |
| `jurisdiction_notes` | Country-specific regulatory status |
| `legal_effect` | International law implications |
| `sources` | Primary source references |

### THC Isomer Details

| Field | Description |
|-------|-------------|
| `canonicalName` | Current dibenzopyran naming |
| `aliases` | Old monoterpenoid naming |
| `regulation` | Japanese regulation status |
| `naturalOccurrence` | confirmed / unconfirmed / not-natural |
| `casNumber` | CAS registry number |

## Management

For updating these files, see:

- `.github/skills/knowledge-graph-management/SKILL.md`
- `docs/specs/thc-nomenclature-standard.md`

---

# Domain Language (DDD)

`docs/domain/` carries the bounded-context map, glossary, per-context agent contracts, and architecture decisions (ADRs). Canonical definitions stay in `docs/specs/contracts.md`; domain docs quote them and never redefine.

- Work in the context that owns the artifact. Ownership, allowed and forbidden dependencies, and cross-context protocols live in `docs/domain/contracts/<context>.md`.
- Production produces records, evaluates contract acceptance criteria / validation items, and ships artifacts to the contracted storage targets; it does not independently own verdict rules, reasons, or pass/fail meaning. Verification inspects and audits but does not produce collection or processing artifacts.
- Contract versions: 版 ≡ バージョン. リリース is the distribution unit (git tag / Zenodo), a separate concept. Multiple versions may coexist; retiring one needs an explicit declaration.
- Gate contracts are owned by Contract; verification and research execute and inspect them. Assigning versions to gates (G1) needs an explicit decision.
- Open boundary questions are recorded in `docs/domain/context-map.md` §4 (U3–U5). Do not resolve them silently; escalate per the owning contract.

---

# Agent Behavior

Before changing research data, an agent must determine:

```text
What layer is this?

RAW?
INTERIM?
PROCESSED?
ANALYSIS?
PUBLICATION?

```

If RAW:

STOP modification and create a downstream transformation instead.

If PROCESSED:

ensure the transformation is reproducible.

If PUBLICATION:

run the publication validation gate.

---

# Task Status Index (Local)

Local task/workflow state may be indexed in an ignored SQLite file at
`.agents/task-manager/task-manager.db` (never commit the DB or its WAL).
Task / issue / plan / evidence / summary Markdown documents remain canonical;
the index stores only paths/references, statuses, timestamps, short enums and
hashes. It must never store payloads, task or issue prose, credentials or
research conclusions.

Use the Python facade (`task_management.TaskManager`) or CLI
(`python -m task_management.cli`) — or the Makefile targets `task-init`,
`task-status`, `task-audit` — and follow `docs/specs/task-management.md`.

- The index is a local work-management layer for the moonshot roadmap. It is
  not a global source/compound coverage matrix, study registry or publication
  state; read authoritative per-source records for global status.
- Cerberus schemas (`src/validation/schemas/task_management.py`) validate record
  structure only. State transitions, required-condition gates, waivers, claims,
  fail/quarantine/replan and audit live in `task_management.domain` /
  `facade` / `audit`.
- Claims and locks are local to one DB file/worktree/clone, not cross-agent
  locks on other machines.
- Never auto-edit `docs/issues/`, milestones, publication decisions, release
  records or research data from this layer; synchronize by explicit path/ID
  references only. It has no network, release, push or commit path.

---

# Definition of Done

A dataset is not complete merely because a CSV or JSON file exists.

A publishable dataset requires:

```text
data
+
methodology
+
schema
+
provenance
+
validation
+
limitations
+
citation metadata
+
version

```

Research reproducibility takes priority over presentation convenience.