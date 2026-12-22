Issue directory layout
======================

This directory stores repository-local issue evidence records and a milestone index. GitHub Issues are the authoritative tracker for issue status and owner actions. Keep a local Markdown record only when it preserves repository-specific provenance, detailed evidence, a resolution record not fully represented in GitHub, or a stable path referenced by another artifact. Do not mirror a GitHub issue verbatim: use a short pointer stub when only the path must remain resolvable. Retained local records should link to their GitHub issue when one exists.

`validation.cli audit-issues` scans retained Markdown issue records recursively under this directory. Non-issue index files intentionally use non-Markdown extensions so they are not confused with issue records.

Layout
------

active/00-needs-user-confirmation/
  User confirmation, owner action, external service action, or adoption decision
  required before implementation can continue.

active/01-time-gated/
  Work that is blocked by an explicit date or measurement interval.

active/10-publication-release-readiness/
  Publication and release readiness before public release.

active/20-cbd-publication-corrections/
  CBD-specific publication corrections.

active/30-production-collection-expansion/
  Production pipeline / collection / window expansion.

active/40-provenance-storage-reproducibility/
  Provenance, storage, readers, and reproducibility.

active/50-taxonomy-standards/
  Taxonomy and standards alignment.

active/60-privacy-identity-governance/
  Privacy and identity governance.

closed/resolved/
  Resolved issues.

closed/documented/
  Documented issues with no follow-up action.

closed/mitigated/
  Mitigated issues whose residual risk remains documented.

closed/archived/
  Archived issues.

milestones.json
  Local grouping index for retained issue records. GitHub is authoritative for
  tracker status; the index is not a second issue tracker.

Rules
-----

- Every Markdown file under docs/issues/ must be an issue record with **ID:**,
  **優先度:**, and **ステータス:**.
- Terminal statuses (RESOLVED, DOCUMENTED, MITIGATED, ARCHIVED) must carry a
  decision date.
- OPEN / PENDING issues belong under active/.
- RESOLVED / DOCUMENTED / MITIGATED / ARCHIVED issues belong under closed/.
