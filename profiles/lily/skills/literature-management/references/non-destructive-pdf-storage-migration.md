# Non-destructive PDF storage migration and deletion readiness

Use this procedure when canonical PDF objects must become independent regular files before historical/archive sources may be removed.

## Storage-mode decision

- A symbolic link is acceptable only while its target is guaranteed to remain available for the canonical object's lifetime.
- If source cleanup is planned or even contemplated, the canonical object must be a regular file. A symlink is not an independent copy and must not be reported as deletion-ready.
- Keep historical source paths in raw provenance, but use the canonical object path in current catalog, file-observation, extraction, and search-route fields.

## Atomic verified copy

For every inventory row with a local PDF:

1. Validate the source's expected byte count, `%PDF-` magic, trailing `%%EOF`, and SHA-256.
2. Compute `/srv/literature/library/objects/sha256/<first2>/<sha256>.pdf`.
3. Copy to a temporary file created in the destination directory. Flush and `fsync` it.
4. Revalidate the temporary file against all source invariants.
5. Atomically install it with `os.replace`, then `fsync` the destination directory.
6. Reopen and validate the installed object, requiring a regular file rather than a symlink.
7. If a regular destination already exists, accept it idempotently only after complete validation. Reject any hash/size/type collision. If a symlink occupies the correct object path, replace it atomically only after the temporary regular copy passes validation.
8. Never unlink, rename, rewrite, or normalize the historical source during this phase.

## Inventory and provenance versioning

- Preserve inventory v1 byte-for-byte.
- Emit inventory v2 with both `historical_archive_path` and `canonical_pdf_path`, storage state, object type, size/hash/magic/EOF results, and verification timestamp.
- Emit a storage-migration manifest with one source→destination record per copied PDF and `source_removal_status: pending-parent-deletion`.
- Emit provenance v2 with hashes and sizes of inventory v1, inventory v2, and the migration manifest.
- Keep records with no source PDF in inventory v2 as explicit no-local-file rows; do not invent objects.

## Rebuild safety

Never rebuild by removing the library root. Rebuild only explicit derived paths such as catalog, search, batch exports, and ordinary acceptance reports. Preserve by construction:

- `objects/sha256/`;
- the library README;
- metadata caches needed for reproducibility;
- storage-migration manifests;
- the current pre-deletion readiness report.

Encode this behavior in a focused test with sentinels in protected and derived paths. After the real copy, snapshot every object before a full rebuild and prove that the complete object snapshot is unchanged afterward.

## Catalog and search path promotion

Update current operational paths wherever the PDF hash maps to a canonical object:

- `files.path`;
- file-observation canonical and current-source fields;
- extraction-document source PDF paths;
- derived search route fields and query output.

Historical archive paths belong in raw source records/provenance and migration artifacts, not in current retrieval routes. Rebuild search from the updated catalog/extraction state and exercise a real page-aware query whose returned `source_pdf_path` is canonical.

## Pre-deletion readiness report

Generate a machine-readable report, but do not delete anything. It must contain:

- the exact authorized source path list, never a broad directory glob;
- source and destination paths, expected/observed hashes, bytes, regular-file status, and source existence for every item;
- exact object count, unique-hash count, total bytes, and missing/unexpected object lists;
- catalog/search integrity and foreign-key checks;
- current-path checks showing no archive paths in canonical catalog, observation, extraction, or search-route fields;
- representative exact/fuzzy/lexical/curation smoke results, including a canonical page-aware route;
- immutable archive snapshots and an unchanged object snapshot across rebuild;
- `destructive_cleanup_performed: false` and `source_removal_status: pending-parent-deletion` for every source;
- a computed `ready_for_parent_deletion` boolean derived from all hard checks.

A true readiness flag authorizes only the exact listed paths for an independent parent verification/deletion phase. It does not mean this phase performed deletion or that the overall migration is complete.

## TDD and acceptance slices

Use vertical RED→GREEN slices:

1. Symlink replacement, regular-file idempotency, and collision rejection.
2. Inventory/provenance emission while proving the source remains.
3. Selective rebuild preservation.
4. Current-path promotion and canonical search routes.
5. Readiness-report computation.

Then run the whole suite, exact-path acceptance, independent database reopen/integrity checks, report parse/hash checks, and a final direct count of both surviving sources and canonical regular objects.
