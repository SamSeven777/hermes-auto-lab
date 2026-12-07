# Central-library storage, collections, and migration acceptance

Use this reference when converting a legacy paper corpus into the lab-wide library or adding a lab/project collection.

## Scope discovery before design

1. Inventory the complete source tree and source metadata before treating any pilot database as the corpus.
2. Label pilot IDs and pilot counts explicitly as test fixtures/subsets. Never extrapolate a 20-record pilot into the size or completeness of the source collection.
3. Compare source metadata rows, physical PDF count, unique hashes, DOI coverage, and missing-file indexes.
4. Treat stale `downloaded` flags and recorded paths as observations, not current truth; re-open files and recompute magic, EOF, size, and SHA-256.

## Canonical storage policy

Choose and record one policy before building catalogs:

- **Self-contained regular objects (preferred for the Runyu Lab baseline):** `/srv/literature/library/objects/sha256/<prefix>/<sha256>.pdf` contains regular files owned by the library.
- Symbolic links are only acceptable when the user explicitly accepts continued dependence on the source mount.
- Hard links require the same filesystem and must not be assumed.

The current Runyu Lab convention is self-contained regular objects under `/srv`; legacy source paths are provenance only.

## Scholarly identity versus file identity

- DOI/PMID/title curation resolves the scholarly `paper_id`.
- SHA-256 resolves exact file bytes.
- A paper present in Gao lab, Chen lab, and a project remains one `paper_id` with multiple collection/project memberships.
- Different-byte PDFs of the same paper (publisher copy, author copy, repository copy) remain separate file/version observations under that one paper.
- Exact-byte duplicates share one file object but retain all source observations.

## Collection and project views

Collections and projects are many-to-many views over canonical papers. Do not copy PDFs into project folders.

Store project-specific relevance, role, priority, inclusion/exclusion, and evidence usage on the membership/annotation layer—not in canonical bibliographic metadata. Recommended roles include `background`, `mechanistic`, `methods`, `protocol`, `benchmark`, `translational`, `dataset-source`, `contradictory`, `null`, and `excluded`.

A project-facing folder may contain exports, evidence tables, synthesis, and a pointer to the central collection. Canonical PDFs, extraction, and global metadata remain central.

## Safe source-to-object migration

For each source PDF:

1. Verify source size, `%PDF-` magic, EOF, and SHA-256.
2. Copy to a temporary file in the destination object directory.
3. Flush and `fsync` the temporary file.
4. Re-verify bytes, magic, EOF, and SHA-256.
5. Atomically `os.replace` into the content-addressed path and sync the directory.
6. Reject an existing regular object whose bytes/hash do not match; accept a verified matching object idempotently.
7. Build a migration manifest mapping historical source path to canonical object path.
8. Update catalog file paths, current file observations, extraction-document source paths, and derived search routes to canonical objects. Preserve historical paths only in raw provenance.
9. Prove all current catalog/search routes avoid the retiring path.
10. Delete only the exact source list explicitly approved, after destination and database verification.
11. Mark migration provenance completed and run post-deletion acceptance. Do not leave a pre-deletion report as the current acceptance state.

## Rebuild safety

- Rebuild routines may remove only derived catalog/search/export/report outputs.
- They must never recursively delete the library root once canonical objects live under it.
- Preserve the object store, README, authoritative metadata caches/manifests, storage migration manifests, and reconstructed source snapshots.
- A post-migration rebuild must succeed with the legacy source tree absent.

## Metadata preservation when retiring a source tree

Before deletion, preserve all source metadata required to rebuild ingestion manifests: index, title, year, citation, DOI and source, source page, old file path/hash, and discrepancy flags. If the old metadata tree disappears, create a clearly labeled reconstructed snapshot from the verified full-corpus inventory rather than silently depending on a missing source file.

## Acceptance gates

Require machine-checked evidence for:

- exact canonical object count, unique hashes, total bytes, regular-file status, magic, EOF, and SHA-256;
- catalog/search integrity and zero foreign-key failures;
- every current `files.path`, file observation, extraction-document path, and search evidence route resolving through canonical storage;
- source/provenance fields distinguished from current paths;
- collection membership and one-row-per-paper exports;
- idempotent second ingest;
- representative exact, fuzzy, lexical, curation, and evidence queries;
- immutable object snapshot unchanged across a derived rebuild;
- post-deletion operation without the old source mount or transitional PDF folder.

## User-facing framing

Once the user declares the result the starting lab library, describe it as the accepted baseline rather than foregrounding cleanup history. Keep migration provenance internally, but do not retain or emphasize routine cleanup evidence as a canonical library deliverable unless requested.
