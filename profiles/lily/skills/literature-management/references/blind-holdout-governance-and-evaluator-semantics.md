# Blind holdout governance for bounded literature retrieval

Use this procedure when a deterministic or hybrid literature-search candidate must be evaluated without development-set leakage.

## Roles and isolation

1. Freeze implementation, thresholds, curator inputs, candidate database, and public wrappers **before** holdout authorship begins.
2. Give the isolated author an allowlist: accepted catalog/extraction data, existing development queries for exact-string avoidance, and source PDF/page artifacts needed for evidence verification.
3. Explicitly deny the author access to candidate source, tests, database, thresholds, freeze, reports, logs, prior exposed holdouts, and retrieval commands.
4. The implementation owner may validate structure programmatically before the run, but must not edit query content. Return content defects to the still-isolated author for correction.

## Authoring contract

- Use a fixed schema and exact enum values; validate enums, not just counts.
- Require unique contiguous IDs and unique query strings.
- Compare exact strings against both development queries and every exposed prior holdout.
- Negative rows must have empty expected IDs and no location fields.
- Positive evidence rows must identify one-based PDF page, section path, block ID, and a reopenable page artifact whose text and offsets match extraction storage.
- Record inspected and prohibited paths, `retrieval_executed=false`, bytes, and SHA-256 digests.
- Keep scientific-project paths and state out of global infrastructure evaluations.

## Parent-side preflight before the one-shot run

Programmatically verify, without printing query bodies unless a defect requires diagnosis:

1. JSONL and CSV parse and are semantically identical.
2. IDs, modes, outcomes, quotas, nullability, and location rules are exact.
3. Query strings have zero exact overlap with development and exposed holdouts.
4. Every expected evidence route reopens in source page JSON.
5. Holdout hashes match the authoring manifest.
6. Every frozen file still matches the freeze manifest.
7. The evaluation output path does not already exist.

If preflight fails, do **not** run retrieval. Send only the defects back to an isolated author; do not expose candidate behavior.

## Evaluator semantics

- For a query expecting multiple source IDs, success at cutoff requires the union of source IDs across all top-k results to contain **every** expected ID.
- This covers both cases: several source observations collapsed into one canonical result, and several distinct expected papers spread across multiple results.
- Do not count any-overlap as success.
- Compute first-rank/MRR consistently, but gate recall only when all expected IDs are present within cutoff.
- Evidence success requires the exact expected page/section/block route and a reopened page artifact. A correct paper or alternate supporting block is not sufficient when the gold route is specific.
- Unsupported modes must abstain and remain outside all success denominators.
- Score answerable retrieval, no-match abstention, and evidence-route validity separately.

## One-shot execution

- Verify freeze immediately before execution.
- Run exactly once. Capture stdout, stderr, and the evaluator's logical exit code without losing it through a shell pipeline; use `set -o pipefail` or avoid `tee` on the evaluator process.
- Preserve the report even when the evaluator exits nonzero.
- Do not tune or rerun after seeing results. The holdout becomes exposed immediately.

## Failure handling

Create machine-readable failure analysis that separates:

- identifier normalization misses;
- fuzzy threshold/coherence misses;
- lexical synonym misses;
- contradiction or direction false positives;
- curation absence/state and multi-record ranking failures;
- reviewed-evidence coverage gaps;
- evidence route mismatches.

Recompute report metrics independently, recheck freeze hashes, record the no-rerun decision, and issue a clear promote/do-not-promote handoff. Any later candidate needs a completely new isolated holdout.

## Claim guards and structured curation

When structured `supported`, `contradicted`, or `absent` claims guard ordinary retrieval:

- require curator ownership and provenance;
- distinguish paper-level from collection-level absence;
- require enough distinct query-term support to avoid incidental two-term suppression of valid queries;
- represent processing state separately (`successful`, `blocked`, `not_applicable`);
- test both true contradiction abstention and valid queries sharing incidental vocabulary.
