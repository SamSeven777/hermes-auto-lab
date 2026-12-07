# Bounded SQLite FTS5 retrieval pilot acceptance

Use this checklist for lab-library exact/lexical/fuzzy pilots over an accepted catalog and extraction database.

## Vertical implementation order

1. Snapshot and hash immutable catalog/extraction inputs.
2. Copy the extraction database to a candidate path; never migrate the accepted baseline in place.
3. Add an exact-identifier slice first: DOI prefix/URL/case normalization, canonical-work deduplication, source/version exposure, and metadata-only behavior.
4. Add lexical FTS5 as a derived, rebuildable index. Construct MATCH expressions from tokenized user text; do not pass raw user syntax to FTS5. Assert malformed syntax and SQL-like strings produce controlled results.
5. Add fuzzy title ranking with a pinned mature component and report its name/version in results.
6. Add curation retrieval over structured states, validation issues, identifier relations, and extraction status. Do not assume ordinary article-text BM25 will rank metadata conflicts or no-full-text records correctly.
7. Add evidence retrieval and reopen every returned page artifact to verify block ID, quote, offsets, page, file hash, and section path where available.
8. Add semantic mode only as a truthful unsupported response unless an actual semantic backend is in scope.
9. Implement the public CLI and audit command before final evaluation, not as cleanup after retrieval logic.
10. Test the wrapper with a dependency-requiring operation (for example a fuzzy query), not only `--help`. A wrapper may display help successfully under the system interpreter and still fail at runtime because pinned packages live only in the project environment. Prefer a wrapper that explicitly executes the pinned environment.
11. After every new RED→GREEN slice, run the full suite. The latest worktree—not an earlier green run—is the acceptance state.

## Evaluation correctness

- Preserve query modes and score only the explicitly scoped set.
- Report unsupported semantic rows separately and exclude them from every success denominator.
- For each query emit ranked results, expected source IDs, first relevant rank, Recall@1, Recall@5, MRR, inclusion status, and source-route validity.
- If a query expects multiple records (for example two metadata-only records), acceptance must verify that **all expected records** occur within the required cutoff. An intersection with any one expected ID is insufficient.
- Compute mode gates independently before computing the overall value. Do not let strong exact/lexical performance hide a failed curation or evidence gate.
- Evidence acceptance requires a concrete, reopenable page/block route, not merely the correct paper.

## Result-contract pitfalls

- Select canonical identifiers explicitly. Building a dictionary from canonical and noncanonical identifier rows can accidentally let the later noncanonical DOI overwrite the canonical DOI.
- Rank one row per canonical `paper_id`; expose all source pilot IDs and version IDs inside that row.
- Metadata-only results must omit page/block/file-route fields rather than filling placeholders.
- Keep stable tie-breaking explicit, usually component score then `paper_id`, followed by route coordinates for block selection.
- FTS tables may contain only derived state and must rebuild idempotently from catalog/extraction rows.

## Final acceptance bundle

Before reporting success, produce and reopen:

- candidate search database;
- complete evaluation report;
- representative query samples;
- machine-readable test report containing exact commands, exit codes, stdout/stderr summaries, baseline hashes, candidate hashes, integrity/FK checks, index counts, and gate assertions.

A partial implementation with a newly added failing or unexecuted test must be reported as incomplete even if earlier slices were green.
