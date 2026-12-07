# Blind retrieval failure analysis and v3 remediation

Use this after a frozen literature-retrieval system fails a one-shot holdout. The purpose is to preserve the failure as valid evidence and define the next deterministic infrastructure phase without laundering the exposed holdout into a second “blind” pass.

## Immediate closeout after a failed holdout

1. Preserve the frozen implementation, thresholds, candidate DB, holdout inputs, raw query outputs, evaluator report, and shell log.
2. Set the machine-readable result to `success: false`; do not weaken gates or rerun after inspecting failures.
3. Produce a per-query failure table separating:
   - answerable miss;
   - wrong-paper rank;
   - expected-route mismatch;
   - false positive on an unanswerable query;
   - evaluator/judgment defect.
4. Recheck frozen hashes and accepted baseline hashes after evaluation.
5. Mark the exposed holdout as development-only. Any remediated v3 requires a newly authored holdout.
6. Block production promotion and any local-LLM reading worker until a new blind acceptance passes.

## Failure classes exposed by bounded FTS/fuzzy systems

### Identifier normalization gaps

Exact lookup can still miss legitimate resolver forms such as bare `doi.org/<doi>` even when `https://doi.org/<doi>` works. Normalize resolver hosts, DOI prefixes, case, surrounding whitespace, and legacy `dx.doi.org` forms through one tested function. Keep exact equality after normalization; never fuzzy-match identifiers.

### Biomedical token normalization gaps

Simple exact token-overlap gates can miss variants such as `Ser404` versus `S404`, `mTOR complex 1` versus `mTORC1`, or hyphenation/Unicode forms. Add a controlled alias/normalization layer with provenance. Do not lower global overlap thresholds merely to recover one missed query; that usually increases false positives.

### Compositional fuzzy-title decoys

A single RapidFuzz/WRatio threshold can accept a query assembled from fragments of several real titles. Add title-token coherence or aligned token coverage: the accepted result should explain most informative query tokens within one title, not merely contain a high-scoring substring. Test fused-title negatives explicitly.

### Polarity and absence blindness

Lexical overlap cannot establish:

- increased versus decreased;
- enabled versus abolished;
- `obsm` versus `varm` when the rest of the code phrase matches;
- successful OCR versus OCR-blocked;
- presence versus absence of an identifier/state;
- primary causal mechanism versus a rejected alternative.

Do not claim that stricter BM25 or token counts solve these semantics. Represent curated facts structurally with fields such as `subject`, `relation`, `object`, `polarity`, `status`, `evidence_block_id`, and `verification_status`. Queries asking for absence, contradiction, or state polarity should use those records or abstain.

### Reviewed-evidence coverage gaps

A generic reviewed-evidence index can only retrieve routes that are actually registered. Before freezing, inventory coverage by paper and claim type; record the number of reviewed routes per expected evidence paper. A holdout should not silently expect curator routes for papers absent from the reviewed-evidence index unless the purpose is explicitly to test coverage failure.

## Evaluator correctness

- For a query with multiple expected source IDs, top-k success requires **all expected IDs** to be represented after canonical-paper aggregation. Do not use “first result with any intersection” as the only hit condition.
- Report both paper-level retrieval and route-level validity. A correct paper with the wrong page/block is a route failure.
- Separate answerable Recall@1/5 and MRR from unanswerable abstention accuracy and false-positive count.
- Preserve the evaluator’s real exit code. If output is piped through `tee`, enable `set -o pipefail` or inspect `${PIPESTATUS[0]}`; otherwise a failed evaluator may appear as shell exit 0.
- Include `success: false` in the persisted report even if a surrounding shell pipeline masks the exit code.

## Blind-author isolation audit

A manifest should disclose every source class inspected. Mandatory generic skill loading may be unavoidable; distinguish generic procedural references from system-specific leakage. Blindness is compromised by access to actual retrieval source, tests, thresholds, candidate DB, prior search outputs, or executing retrieval—not merely by reading a generic evaluation checklist. Record the distinction explicitly rather than claiming no extra source access.

## v3 remediation order

1. Fix exact identifier normalization.
2. Expand and verify reviewed-evidence coverage.
3. Add structured supported/contradicted/absent/state-polarity records.
4. Add biomedical aliases with provenance.
5. Replace one-score fuzzy acceptance with coherence-aware title matching.
6. Re-run development and exposed-holdout diagnostics only as development tests.
7. Freeze v3.
8. Independently author a new holdout and evaluate once.

Do not add embeddings or an LLM merely to hide deterministic false positives. A later local worker should consume verified routes and structured claims after retrieval passes blind acceptance; it should not become the mechanism that retrospectively makes a failed retrieval layer look sound.

## Curator-input boundary for v3

- Define structured claim and reviewed-evidence import contracts before populating scientific assertions. A useful claim contract separates `subject`, `relation`, `object`, `polarity`, `assertion_status` (`supported`, `contradicted`, or `absent`), `processing_state` (`successful`, `blocked`, or `not_applicable`), `evidence_block_id`, and `verification_status`.
- Accept scientific claim rows only from an explicitly curator-owned input and validate enums, canonical paper foreign keys, and any evidence block route during import. Never infer or copy scientific claims from an exposed holdout, its notes, or failure analysis merely to make regression rows pass.
- If curator input is unavailable, build the schema and query path with neutral synthetic fixtures, import zero production claim rows, and return `unknown`/`no_confident_match` rather than fabricating supported, contradicted, or absent facts.
- Keep assertion truth separate from processing state: OCR success does not prove a claim, and OCR blockage is not evidence that a biological assertion is absent.
- Preserve review labels exactly. Machine-extracted or unreviewed routes may remain discoverable under their real status, but must never be relabeled curator-reviewed.

## Test-first and acceptance sequencing under a bounded run

1. Add one behavior test, observe the expected RED failure, implement the minimum generic change, and rerun both the focused test and complete current suite.
2. Make the evaluator's all-expected-ID rule an early RED→GREEN slice. A canonical hit containing only some expected source IDs is a miss; route validation must inspect the result that contains the complete expected set.
3. Create the candidate-copy and report runner before the final verification phase so DB creation, exposed-holdout regression, integrity/FK checks, deterministic reruns, exact commands, exit codes, and hashes are reproducible rather than assembled manually at the end.
4. Treat any newly added RED test as a hard stop on completion claims. If execution is interrupted after RED, report the work as incomplete and do not generate a success manifest.
5. Run the exposed holdout only as a labeled development regression. Its failures may guide engineering, but it cannot be promoted back into blind acceptance or silently used as production curator input.
