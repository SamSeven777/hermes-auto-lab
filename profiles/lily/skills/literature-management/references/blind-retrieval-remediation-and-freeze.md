# Blind retrieval remediation and freeze lifecycle

Use this for deterministic literature-search pilots that move from development evaluation to blind acceptance.

## Lifecycle

1. Freeze implementation, thresholds, curator inputs, and candidate DB before holdout authorship; hash every frozen file.
2. Assign holdout authorship to an isolated curator who may inspect only the accepted catalog/extraction DB, approved evidence artifacts, source pages/PDFs, and development gold used for duplicate checking. Explicitly prohibit search source, tests, candidate DB, thresholds, freeze, reports, handoffs, logs, prior exposed holdouts, and retrieval execution.
3. Validate authored JSONL/CSV independently: exact fields, contiguous IDs, required mode/outcome distribution, semantic agreement, unique strings, no development-gold overlap, and reopenable evidence routes.
4. Run retrieval exactly once against frozen bytes. Record the evaluator's logical exit code directly; do not hide it behind `tee` without `pipefail`.
5. Once results are visible, label that holdout **exposed regression only**. Never reuse it as blind acceptance, even after fixes.
6. Remediate with strict RED→GREEN slices, rebuild a new candidate DB, rerun development plus exposed regression, then freeze a new version.
7. A new blind acceptance requires a different isolated author and a completely new holdout.

## Evaluation semantics

- For a query expecting several pilot IDs, success at cutoff requires the union of source IDs across all returned canonical results to contain every expected ID.
- This handles both same-work source observations (several IDs in one canonical result) and genuinely separate expected records (IDs spread over several results).
- Any-overlap scoring is too lenient; requiring all IDs in one result is too strict for multi-record queries.
- Keep first-relevant-rank reporting separate from the all-expected-within-cutoff success rule.
- Evidence acceptance requires the expected page, section, block, quote, offsets, and reopenable page artifact—not merely the correct paper.

## Structured claim and absence layer

Represent curator-reviewed assertions outside Python with at least: stable claim ID, optional paper ID (nullable for collection-level claims), subject, relation, object, polarity, assertion status (`supported`, `contradicted`, `absent`), processing state (`successful`, `blocked`, `not_applicable`), evidence block where applicable, and verification status.

Use structured claims as a conservative guard for lexical, curation, and evidence modes:

- sufficiently specific contradicted/absent matches should abstain;
- supported claims should not suppress ordinary retrieval;
- collection-level absence must not be falsely attached to an arbitrary paper;
- require a stronger distinct-term threshold for the guard than for claim discovery so incidental overlap does not erase valid positive results;
- test both sides: contradiction/absence suppression and positive queries that share only incidental claim terms.

## Evidence ranking

When several reviewed routes exist:

1. choose the preferred route within each paper using section specificity, matched terms, score, and stable coordinates;
2. rank papers using query-term support and deterministic score/tie-breaking;
3. emit one route per canonical paper.

Do not let a generic section-priority rule make an unrelated Results paragraph outrank a substantially better-supported Abstract from the correct paper.

## Verification bundle

Before freezing, independently exercise:

- real CLI build, audit, exact, fuzzy, claim, and evidence queries;
- full tests plus focused ad-hoc checks for every changed behavior;
- SQLite integrity and foreign keys;
- FTS/source count parity and every page/block route;
- development-set preservation;
- exposed-regression results clearly labeled non-blind;
- file byte counts and SHA-256 hashes.

For focused ad-hoc checks, use an OS-safe temporary `/tmp/hermes-verify-*` script, run it under the pinned interpreter, and delete it after execution. Report this as ad-hoc verification, not as a canonical suite result.

## Communication to Runyu

When explaining the system in Chinese, distinguish Lily's curation role from the retrieval software, use plain Chinese, avoid unexplained specialist shorthand, and state limitations and promotion status directly.