# Central library collection and project views

Use this reference when converting a legacy lab corpus or a project bibliography into the central literature library.

## Scope discovery before migration

1. Inventory the complete source root before defining collection size. A small SQLite pilot or extraction database may represent only a test subset; never describe it as the full collection without checking the source manifest and file tree.
2. Compare metadata-row count, unique source indexes, local file count, DOI coverage, and missing-file count.
3. Validate each present PDF by magic, EOF, byte count, and SHA-256. Treat stale `downloaded` flags and recorded paths as observations, not current truth.
4. Before declaring a file missing, search the original source root and test conservative path aliases. When a current source file is found, re-hash it and record the resolution without rewriting the original source metadata.
5. Preserve the legacy manifest and its errors as provenance; build corrected additive manifests rather than normalizing the source in place.

## Canonical library model

- One central catalog owns papers, identifiers, versions, files, authors, extraction, and evidence.
- Exact PDF bytes are represented once by SHA-256 in a content-addressed object layer.
- When canonical storage and archive storage are on different filesystems, use verified symbolic links rather than pretending hard links are possible or copying bytes unnecessarily.
- Keep the original archive immutable. Store both the source path and canonical object path.
- A collection is a many-to-many membership view over stable `paper_id` values; it is not a duplicate database or PDF folder.
- A paper shared by Gao lab, Chen lab, and a scientific project remains one canonical paper with several memberships.
- Same DOI/different PDF bytes become separate version/file observations under one paper. Same SHA-256 from several sources shares one file object while retaining every source observation.
- Preprint and published records remain related versions; do not collapse them silently.

## First accepted baseline

A verified first batch can be promoted as the library's `accepted-starting-baseline` even before the entire legacy corpus is migrated. Promotion requires:

- exact-path catalog and search integrity;
- all catalog file paths reopen with matching hashes;
- corrected metadata and explicit conflict relations;
- authors and author order with provenance;
- collection exports with one row per canonical paper;
- idempotent re-ingestion;
- representative exact, fuzzy, lexical, and curation queries asserting expected sources within a cutoff;
- immutable-source before/after equality.

Do not weaken acceptance by allowing known missing-path audit exceptions in the candidate. Resolve valid source aliases into content-addressed links while preserving the stale path in provenance.

## Scientific-project literature views

A project receives a view over the central library, not a private copy:

- Central catalog owns bibliographic truth, PDFs, extraction, and global evidence.
- Project membership owns relevance, inclusion/exclusion, priority, roles, questions, and project-specific notes.
- Recommended project roles remain `background`, `mechanistic`, `methods`, `benchmark`, `translational`, `contradictory`, `null`, `protocol`, `dataset-source`, and `excluded`.
- Project exports contain one paper row with aggregated roles.
- If a project supplies a paper already present in a lab collection, add project membership and source provenance only; reuse its file object and extraction.
- If a project supplies a different PDF of the same work, add a version/file observation under the same `paper_id`.
- Place only project-specific evidence tables, search strategy, synthesis, and a central-library pointer in the scientific-project workspace. Do not copy canonical PDFs there by default.
- Closing or restarting a project must not alter central paper ownership.

## Cleanup and presentation

Cleanup is subordinate to building the library. Classify and obtain exact path-level approval before deletion, but do not make routine cache-cleanup reports part of the canonical library baseline unless the user explicitly requests them. Canonical reports should focus on library content, provenance, ingestion, retrieval, and acceptance.
