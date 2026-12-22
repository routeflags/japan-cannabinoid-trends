# Japan Cannabinoid Trends

[![DOI](https://zenodo.org/badge/1375618430.svg)](https://doi.org/10.5281/zenodo.23390594)

An open research dataset for tracking cannabinoid-related trends in Japan across social media, search, web, and first-party data sources.

## Overview

**Japan Cannabinoid Trends** is a longitudinal research project that collects, processes, and publishes data related to cannabinoid interest, terminology, products, and market trends in Japan.

The project is designed as a multi-source dataset rather than a dataset tied to a single platform.

Potential data sources include:

* X
* YouTube
* Instagram
* TikTok
* Google Trends
* Google Search Console
* Website analytics
* E-commerce data
* Public web data
* Other relevant public or first-party datasets

The moonshot is a comprehensive domestic trend study across every cannabinoid topic in the current research dictionaries and all sources declared by study designs. The operational scope is registry-bounded and does not claim an exhaustive universe of chemically possible cannabinoids or a census of every platform. Data are accumulated through separate, reproducible studies and released in validated, versioned slices.

## Research Scope

The repository may contain datasets concerning:

* Cannabinoid names and terminology
* Search interest
* Social-media activity
* Content volume
* Product-related interest
* Emerging cannabinoid trends
* Regulatory-event-related changes
* Website search and traffic trends
* E-commerce trends

Individual studies are organized separately so that their methodology and provenance can be evaluated independently.

## Public data and publicity

The project aims to make validated, reproducible, citable research datasets publicly available through versioned releases as part of the broader all-registered-topics domestic-trends goal. This repository is authoritative for collection evidence, processing, methodology, schemas, and release metadata. Track coverage against the active registries and each study's declared source design; do not treat a narrow published slice as the full research program.

The SEO-operations repository is a publicity channel for the research, not a data source or substitute for a dataset release. Guides may explain or publicize released evidence and should link to the specific version they describe. Keep that version's scope and limitations visible: a published distribution slice may be narrower than the broader research data collected for future releases. Do not silently add newer data to an existing DOI-pinned release; prepare a new version through the publication and release gates.

Publicity and release do not authorize redistribution of raw social/video rows or other restricted data. Use reviewed aggregates and retain source-specific units and uncertainty.

## Repository Structure

```text
japan-cannabinoid-trends/

├── README.md
├── AGENTS.md
├── CITATION.cff
├── CHANGELOG.md
├── LICENSE
│
├── datasets/
│   └── <study>/
│       ├── README.md
│       ├── methodology.md
│       ├── data/
│       │   ├── raw/
│       │   │   └── <source>/<run-id>/
│       │   ├── interim/
│       │   └── processed/
│       └── metadata/
│
├── src/
│   ├── collection/
│   ├── processing/
│   ├── validation/
│   └── analysis/
│
├── docs/
│   ├── methodology/
│   ├── data-dictionary/
│   └── provenance/
│
└── metadata/
```

Domain terms used across this repository (Production, Research, Validation,
Publication, contract, gate, …) are defined as ubiquitous language in
`docs/specs/contracts.md` §2. Agent operating rules live in `AGENTS.md`.

### Running production

All production scripts run through the `Makefile` (`make help` lists targets):

```text
make test                  # full test suite
make stage DECLARATION=<f> # stage externally obtained payloads for review
make adopt-all             # adopt staged runs (L1 verdict each)
make platform-trends       # rebuild Google Trends + YouTube processed release tables
make audit-snapshots       # regenerate tracked docs/audits snapshots
make gates                 # validation gate scripts
```

Behind `stage` / `adopt-all` sits the collection pipeline
(`docs/specs/collection-pipeline.md`): a declared payload is staged without
judgement, then `adopt` applies the L1 verdict — catalog to
`data/raw/<source>/<run-id>/`, or quarantine with the recorded reason.
Adoption never happens silently: payloads from outside the pipeline require a
committed `staging-declaration-v1` document first.

### Local task status index

Local task/workflow state can be tracked in an ignored SQLite index under
`.agents/task-manager/task-manager.db`. Markdown task/issue documents remain
the canonical content; the index stores only references, statuses, timestamps,
short enums and hashes (never task prose, raw payloads, issue bodies or secrets).
It is a local work-management aid, not a source of truth for research data, the
source matrix, milestones or publication/release state.

```text
make task-init     # create/migrate the ignored local index
make task-status   # read-only local status report
make task-audit    # read-only integrity audit
```

Use `task_management.TaskManager` from Python or `python -m task_management.cli`
for lifecycle operations; see `docs/specs/task-management.md`. The layer never
edits `docs/issues/`, milestones, publication decisions, release records or
research data, and does not publish, release, commit or call the network.
Reports are scoped to the local index and do not claim global source coverage.

### JSON Files

| File | Purpose |
|------|---------|
| `project.json` | Project configuration: scope, data sources, query design, data coverage summary |
| `metadata/datapackage.json` | Frictionless Data Package specification: schema, version, citation |
| `metadata/taxonomy/thc-regulatory-knowledge-graph.json` | THC isomer regulatory knowledge graph: nodes, relations, nomenclature, treaty status |
| `metadata/taxonomy/content-taxonomy.skos.jsonld` | W3C SKOS content classification taxonomy |
| `metadata/taxonomy/compound-taxonomy.skos.jsonld` | W3C SKOS compound classification taxonomy |
| `metadata/taxonomy/iptc-mapping.yaml` | IPTC Media Topics mapping |
| `metadata/taxonomy/classification-rules.yaml` | Content classification rules |
| `metadata/schema/socialmediaposting.jsonld` | Schema.org SocialMediaPosting mapping |

#### project.json

Main project configuration file. Contains:

- **Project metadata**: ID, name, status
- **Research scope**: Geographic, topical, and population definitions
- **Data sources**: X, YouTube, Instagram, TikTok, Google Trends, etc.
- **Query design**: Standardized queries for each compound × media type
- **THC isomers**: Quick reference (details in knowledge graph)
- **Data coverage**: Summary of compound × media coverage

#### thc-regulatory-knowledge-graph.json

Comprehensive knowledge graph for THC isomer regulation. Contains:

- **Nodes**: Chemical compounds, treaties, schedules, institutions, jurisdictions
- **Relations**: Regulatory relationships between entities
- **THC isomer details**: 7 positional isomers, 30 stereoisomers, nomenclature mapping
- **Natural occurrence**: Confirmed vs unconfirmed in cannabis
- **Treaty status**: 1961/1971 Convention schedules
- **International notes**: Canada, Germany, Japan, USA regulatory status

### Data lifecycle

```text
Source
  ↓
Collection
  ↓
Raw data
  ↓
Validation
  ↓
Processing
  ↓
Processed dataset
  ↓
Analysis
  ↓
Publication
  ↓
GitHub Release
  ↓
DOI archive
```

Raw data is not automatically considered publishable.

Platform terms, copyright, privacy, contractual restrictions, and applicable law must be evaluated before publication.

## Dataset Layers

### Raw

Original collected data.

```text
data/raw/<source>/<run-id>/
```

Raw data exists primarily for reproducibility and internal verification.

It may be excluded from public releases when redistribution is restricted or inappropriate.

Raw retention is a Repository Storage (Git tracking) state, not a statement about a local copy: `git_tracked` means the payload is committed and a clone can substantiate it; `git_untracked` means it is not committed, a local copy may exist in an ignored directory, and the repository keeps only non-content provenance (query, request conditions, timestamps, counts, hashes when available, aggregates, and the decision reference). The vocabulary and the decision record are defined in `docs/specs/raw-data-policy.md` §5. This is a storage/reproducibility status, not permission to publish; publication review is a separate decision.

### Interim

Intermediate outputs generated during cleaning, normalization, deduplication, or transformation.

```text
data/interim/
```

### Processed

Data intended for analysis or publication.

```text
data/processed/
```

Published datasets should preferentially use this layer.

## Methodology

Each dataset must document at least:

* research question
* observation period
* source
* collection date
* query or selection criteria
* collection method
* API/tool/software used
* pagination or collection limits
* retry strategy
* deduplication method
* transformations
* known missing data
* known platform/API instability
* limitations
* validation procedure

The distinction between **observed facts**, **derived values**, and **researcher interpretation** should be maintained.

## Reproducibility

Where technically and legally possible, this repository publishes the code required to reproduce:

* collection
* normalization
* deduplication
* aggregation
* validation
* statistical analysis

Collection results should not be assumed to be deterministic.

APIs, ranking algorithms, search results, platform availability, and historical-data access may change over time.

For this reason, collection timestamps, parameters, software versions, and relevant execution metadata should be preserved.

## Provenance

Every published dataset should make it possible to determine:

```text
Where did the data come from?
        ↓
How was it collected?
        ↓
What transformations were applied?
        ↓
What was excluded?
        ↓
How were published values calculated?
```

Derived datasets should retain sufficient provenance to trace published observations back to their collection methodology.

## Current Research

### Cannabinoid Platform Trends Dataset

The current dataset-release track is `datasets/cannabinoid-platform-trends/`.
It asks:

> 日本国内において、各カンナビノイド成分のトレンドと、Google Trends / YouTube で観測できる差異は何か？

The first release slice uses Google Trends and adopted YouTube aggregate
evidence only. X is excluded from this release scope by owner decision
(2026-10-15), and per-post / per-video records are not redistributed.

Regenerate the processed tables with:

```text
make platform-trends
```

### CBX Liquid Trend Study

Initial research tracks the emergence of the Japanese search phrase:

`CBX リキッド`

across a 26-week observation period in 2026.

Initial X collection covered:

**2026-03-19 — 2026-09-17**

The study is being expanded to additional data sources.

Detailed methodology and datasets will be maintained under the corresponding dataset directory.

## Data Quality

Known limitations must be documented rather than silently corrected.

Examples include:

* incomplete API results
* changing search algorithms
* non-deterministic results
* unavailable historical observations
* duplicated records
* deleted content
* sampling bias
* query bias
* platform-specific ranking effects

Absence of collected observations must not automatically be interpreted as absence of real-world activity.

## Privacy and Redistribution

Public availability of a source does not automatically imply unrestricted redistribution.

Before raw records are published, contributors should evaluate:

* personally identifiable information
* platform terms
* API terms
* copyright
* database rights
* contractual restrictions
* applicable law

Where appropriate, publication should use aggregated, anonymized, transformed, or derived datasets instead of raw records.

## Citation

Citation metadata is maintained in `CITATION.cff`.

Versioned research releases are intended to be archived in a DOI-supporting research repository.

When citing a specific analysis, use the corresponding dataset version rather than an unspecified snapshot of the `main` branch.

## Versioning

Dataset releases use semantic-style version identifiers where practical.

Example:

```text
v0.1.0
v0.2.0
v1.0.0
```

Published releases should be immutable.

Corrections should result in a new version with the change documented in `CHANGELOG.md`.

## Status

This repository is under active development.

Collection methodologies, schemas, and publication policies may evolve before the first stable research release.
