# Full-corpus migration and Lily-assisted retrieval

Use this reference when expanding a small retrieval pilot into a real lab publication library.

## Do not confuse the pilot with the corpus

- A pilot DB is a regression fixture, not evidence of total library size.
- Before estimating scope, inspect the original publication manifest, source PDF directory, and any legacy registry.
- Report both counts explicitly: full corpus records/files and the smaller catalog/extraction pilot subset.

## Resolve legacy paths before declaring files missing

1. Test the recorded path.
2. Search the preserved archive by exact filename/index.
3. Compare plausible path aliases (for example a duplicated directory component) without rewriting the source DB.
4. Recompute SHA-256 and byte size against catalog values.
5. Record the alias/resolution in collection provenance; do not move or copy a verified source merely to repair a stale pointer.

A stale path is not a missing PDF. A stale downloaded flag is not evidence that a file is absent.

## Immutable object layout

- Keep archive PDFs unchanged.
- Use `/srv/literature/library/objects/sha256/<prefix>/<sha256>.pdf` for canonical file-object links.
- If source and destination are on different devices, use verified symbolic links rather than hardlinks or duplicate copies.
- Catalog both the immutable archive source path and canonical object-link path.
- Verify link target, PDF magic, EOF, bytes, and SHA-256 before catalog promotion.

## Batch migration pattern

1. Snapshot immutable metadata and PDF paths/hashes before changes.
2. Choose a bounded batch (for example 25 newest records) with deterministic source IDs.
3. Start a candidate DB from the accepted catalog/extraction baseline so prior annotations remain available.
4. Prefer curator-verified canonical metadata over legacy metadata, but preserve every discrepancy as provenance/validation data.
5. Deduplicate works by normalized DOI and files by SHA-256.
6. Mark newly added records without extraction as unprocessed; never imply full-text readiness.
7. Add collection membership separately from paper identity.
8. Export one row per canonical paper with aggregated memberships/roles.
9. Rebuild search as derived state and run exact-path acceptance, idempotency, integrity/FK, and immutable-source checks.

## Assisted retrieval contract

Unattended lexical/fuzzy rules are candidate generators, not final scientific judges. The operational workflow is:

1. Generate broad candidate packets without hidden expected answers.
2. Lily reviews paper identity, metadata state, source passages, contradictions, and absence claims.
3. Emit a structured verdict: match/no-match, selected source IDs, support state, evidence routes, rationale, and provenance.
4. Validate every selected ID and reopen exact page/block routes.
5. Reveal gold only after verdict creation for evaluation.

Label evaluations honestly:
- a new frozen one-shot set may be blind acceptance;
- a set exposed before workflow changes is assisted regression only.

## Cleanup boundary

Inventory and classify paths first. Never interpret “remove unnecessary files” as permission to delete broad categories. Produce an exact path list, exclude canonical sources/accepted releases/active tools/current outputs, patch references, then obtain path-level approval before deletion.

## Communication preference

When explaining this system in Chinese, use ordinary language. Separate “the database/search tool” from “Lily’s curator judgment,” avoid unexplained acronyms, and state concrete counts and file locations before architecture detail.