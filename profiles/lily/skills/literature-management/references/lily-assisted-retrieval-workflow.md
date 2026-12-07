# Lily-assisted literature retrieval workflow

Use this pattern when software should broaden literature candidates for Lily, validate her independent curation, and score only after curation.

## Separation of stages

1. Treat accepted extraction/search databases, frozen search code, source PDFs, accepted releases, and scientific-project artifacts as read-only.
2. Candidate generation consumes question-only rows. Reject recursively any key beginning with `expected_`, `gold`, or `hidden_`; a top-level-only check is insufficient because labels can leak inside candidates, routes, or metadata.
3. Optimize packets for curator recall rather than autonomous decisions. Include every bounded canonical paper when the corpus is small, then expose exact identifiers, title similarity, catalog/curation state, source versions, validation issues, extraction state, top full-text routes, reviewed evidence, and structured claims. Rankings are navigation aids, not verdicts.
4. A human curator authors a separate verdict with: query ID, assisted outcome, selected source IDs, support state, evidence routes, rationale, and existing provenance paths. Never synthesize these verdicts merely to complete the pipeline.
5. Validate before evaluation. Enforce exact fields and enums; unique known source IDs; nonempty IDs for `matches`; empty IDs and routes for `no_confident_match`; nonempty rationale/provenance; and exact page/block/offset/quote reopening against the database and page artifact. Reviewed routes may carry a database section; exact full-text block routes may carry a curator section annotation, but page/block/offset/quote must still reopen byte-for-byte.
6. Only validated real curator verdicts may meet hidden gold. Require the union of selected source IDs in each verdict to contain every expected source ID, score no-match cases separately, and require exact expected page/section/block routes when location is required. Label every result `assisted-regression-only`; it is never blind acceptance.
7. If no real curator verdict exists, stop after packet generation, validator fixture tests, and audit. Record evaluator status as skipped; do not invent a curator verdict or run hidden-gold scoring.

## Audit and acceptance discipline

- Audit both databases read-only with SQLite integrity and foreign-key checks.
- Reopen every reviewed route and recursively scan complete packet objects for hidden-gold keys.
- Exercise public candidate, validator, and audit wrappers with real behavior, not `--help`. A validator acceptance fixture must be explicitly labeled test-only and must not be stored or reported as a curator verdict.
- Produce machine-readable commands, exit codes, counts, hashes, route checks, write boundaries, and protected-freeze hash comparisons.
- Regenerate the acceptance report only after the final source/test/schema edit. Any later edit makes the prior report stale even if it was green. If a final RED test or patch cannot be rerun, report the latest worktree as unaccepted rather than citing the earlier green report.
- For a report that prints its own SHA-256, compute that digest after writing it; do not embed a self-hash that changes the file being hashed.

## TDD tracer bullets

Use vertical slices: packet generation → verdict validation → evaluator → recursive audit guard → public wrappers. For every added safeguard, first demonstrate the focused RED failure, implement the minimum fix, rerun the focused test, then rerun the full suite and regenerate acceptance artifacts.

## Route and ranking refinements

- Let curators provide a concise route (`pilot_id`, one-based PDF page, section path, block ID, page artifact path). The validator should look up and append paper/version IDs, file hash, offsets, source path, and exact quote, then reopen the page JSON. Do not make curators manually copy database-owned route fields.
- For evidence ranking, first choose the preferred route within each paper, then compare papers by query support. A single global section-priority sort can rank an unrelated Results section above the correct paper's Abstract.
- A structured contradiction/absence guard must require sufficiently specific overlap. Incidental words such as “record” and “PDF” can otherwise suppress valid positive curation queries; preserve positive overlap regression tests.
- When a query expects multiple source records, score coverage over the union of selected source IDs. Some IDs are duplicate observations of one canonical work, while others represent several distinct expected papers.

## Interpreting failure and explaining the system

A failed unattended holdout is not proof that literature retrieval is unsolvable. Deterministic rules are candidate generators; Lily decides paper identity, support versus contradiction, absence, and evidence sufficiency. Operationally, report unattended-search performance separately from curator-assisted performance.

When explaining this workflow to Runyu, start in plain language: automatic search proposes possible papers, and Lily checks which paper and passage are actually correct. Avoid unexplained implementation shorthand, and state directly whether a result is blind acceptance, exposed regression, or operational assisted evidence.