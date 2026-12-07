# Multi-collection migration and batch ingestion

Use this workflow when turning one or more legacy lab paper folders into the central literature library.

## 1. Establish full scope before selecting a pilot

- Inventory the complete source collection first: metadata rows, index range, file count, valid-PDF count, DOI coverage, missing files, duplicate hashes, and total bytes.
- Explicitly label any earlier 20-ish record catalog as a **pilot subset**. Never present pilot counts as corpus counts.
- Preserve the source metadata and source directory unchanged; snapshot paths, sizes, hashes, inodes/mtime where useful.
- Treat old `downloaded` flags, paths, MIME types, hashes, and annotations as claims to validate, not facts.

## 2. Central-library layout

Recommended structure:

```text
/srv/literature/library/
  objects/sha256/<first2>/<sha256>.pdf
  catalog/library_vN.db
  collections/<collection_id>/<batch_id>/
  manifests/<collection_id>_<batch_id>.jsonl
  search/library_search_vN.db
  reports/
```

- Store one immutable file object per SHA-256.
- If source and canonical roots are on different filesystems, use verified symbolic links rather than hard links or silent copies. Record both canonical object path and original source path.
- A second lab collection adds memberships and source observations to the same catalog; it does not create a parallel truth database.
- Same bytes across collections share one file object. Same scholarly work with different bytes shares one paper identity with multiple file/version observations.

## 3. Batch construction

- Choose deterministic source IDs and version IDs (for example `G129`, `version:gao:g129`).
- Start a candidate database from the accepted catalog/extraction baseline so prior evidence routes and annotations remain available.
- Import legacy metadata as raw provenance. Prefer curator-verified or authoritative metadata for canonical title, DOI, journal, year, author order, and publication type.
- Preserve corrected identifiers as validation issues or relations. For preprint→publication cases, keep the preprint DOI noncanonical and link it explicitly.
- Mark new file-bearing versions `unprocessed` until extraction actually runs. Never infer full-text readiness from file presence.
- Populate collection membership separately from paper identity. Exports must emit one work per canonical paper with all memberships/roles aggregated.

## 4. Metadata verification

- Crossref can verify DOI identity, titles, journal, year, and ordered authors, but its generic `journal-article` type is not enough to distinguish review from primary research.
- Verify publication type with PubMed/Europe PMC/publisher records and curator judgment; record provenance for overrides.
- If an authoritative service is unavailable, retain citation-derived author text as explicitly unverified rather than fabricating structured authors.
- Reuse previous annotations only when their source record and evidence route remain traceable; retain incorrect legacy values as discrepancy records.

## 5. Repair stale paths in the candidate, not the immutable baseline

- A migrated path may contain a systematic historical error (for example an extra directory segment). Search for the actual file, verify size/magic/EOF/hash, then create the content-addressed object link and update only the candidate catalog path.
- Keep the original stale path in raw source/provenance.
- Require every catalog file path to reopen; do not whitelist known missing paths in final acceptance when the files are actually recoverable.

## 6. Derived search

- Build search from the candidate catalog into a separate rebuildable database.
- Preserve prior page/block extraction for overlapping works.
- Index metadata for unprocessed works but do not invent content routes.
- Acceptance must assert expected source IDs within an explicit cutoff for exact, fuzzy, lexical, and curation smoke queries; exit code alone is insufficient.

## 7. Exact-path acceptance

Require a deterministic acceptance runner that rebuilds the candidate and records:

- immutable source before/after hashes;
- manifest validation and idempotent second ingest;
- SQLite integrity and foreign keys;
- paper/version/file/source-observation/collection counts;
- symlink target, bytes, PDF magic, EOF, and SHA-256;
- identifier corrections and version relations;
- author and publication-type provenance;
- one-row-per-work JSONL/CSV/BibTeX exports;
- search integrity, index counts, and query-specific expected hits;
- final artifact hashes and independent reopen checks.

After any code or test change, regenerate the candidate and acceptance report. Supplement with an OS-temporary ad-hoc verifier and remove it afterward.

## 8. Cleanup

- Inventory before deleting. Classify canonical, active derived, historical regression dependency, cache, superseded, and unresolved paths.
- Search active tools, reports, handoffs, releases, and evaluation files for references before calling an old pilot superseded.
- Obtain path-level approval. A safe default scope is the exact listed `__pycache__` directories only.
- Run tests before deleting caches so tests do not regenerate them afterward.
- Record deleted paths, bytes freed, and protected hashes before/after. Never delete source PDFs, accepted releases, evaluation inputs, or referenced historical pilots merely to make the workspace look cleaner.
