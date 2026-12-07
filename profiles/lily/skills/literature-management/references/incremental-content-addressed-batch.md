# Incremental central-library batches over a copied pilot catalog

Use this pattern when importing a bounded batch into a new candidate catalog while preserving an older SQLite pilot and immutable legacy PDFs.

## Data model

- Copy the accepted/pilot database into a new candidate path; never migrate the original in place.
- Treat a content hash as the immutable **file object** and each legacy index/path as a **file observation**. When the core `files` table enforces one row per SHA-256, add a separate observation table keyed by source/version so multiple source observations can point to the same bytes.
- Store canonical PDF paths as content-addressed symlinks such as `objects/sha256/<first-two>/<sha256>.pdf`; retain the original absolute path in source provenance.
- For every symlink, independently verify target identity, size, PDF magic, EOF marker, and SHA-256. A valid symlink count must equal the batch source-observation count, not merely the distinct file-object count.

## Metadata and authors

1. Apply explicit curator corrections before identity resolution.
2. Prefer existing curator-reviewed canonical metadata for overlapping papers; preserve legacy and authoritative-service disagreements as queryable issues instead of overwriting them silently.
3. Keep corrected published DOI canonical and retain an earlier preprint DOI as noncanonical with an explicit work relation.
4. Import ordered author lists only from an authoritative metadata source. Store source URL, verification timestamp, and status on the paper-author link.
5. If authoritative author metadata is unavailable, preserve the citation-derived author string as unverified/unstructured text; do not fabricate given/family names.

## Incremental extraction state

- Preserve all pre-existing extraction pages, blocks, reviewed evidence, claims, and validation issues in the copied catalog.
- A new source observation remains `unprocessed` even when the same canonical paper has a previously extracted version. File availability, version processing state, and paper-level prior evidence are separate facts.
- Report both batch-version readiness and the number of collection papers that inherit prior extracted versions.

## Deterministic acceptance

- Ingest once, then ingest the same manifest again and require an explicit idempotent no-op.
- Rebuild derived search in a separate database copied from the accepted catalog candidate.
- Assert collection cardinality, source/version cardinality, distinct file-object cardinality, and file-observation cardinality separately.
- Parse every export format and require one logical record per canonical paper with ordered authors and lossless aggregated memberships/roles.
- Snapshot every immutable source before and after: source metadata files, batch PDFs, baseline catalogs, frozen search files, and accepted-release files.
- Exercise real exact, fuzzy, lexical, and curation queries through the public search wrapper.

## Historical baseline warnings

A copied baseline may contain known stale paths unrelated to the new batch. Do not repair those rows opportunistically or hide the audit result. Capture the public audit's nonzero exit and exact output, classify only a frozen allowlist of pre-existing warnings as expected, and independently prove that every new batch observation is valid. Any unexpected warning, changed allowlist, hash failure, or new missing path must fail acceptance.

The resulting artifact remains a **candidate batch**, not a complete collection release, until later batches and independent promotion review are finished.
