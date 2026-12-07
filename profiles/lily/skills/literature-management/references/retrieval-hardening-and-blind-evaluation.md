# Retrieval hardening and blind evaluation

Use this after an exact/lexical/fuzzy/evidence pilot passes its development queries but before production promotion or deployment of an LLM paper-reading worker.

## Core sequence

1. **Freeze the accepted release first.** Snapshot the candidate DB, reports, judgments, source/config hashes, tests, and implementation. Verify every copied hash. Never overwrite the accepted candidate while hardening it.
2. **Remove fixture-aware retrieval.** Evidence ranking must index reviewed evidence records generically; it must not branch on development query IDs, known query wording, or paper-specific keyword conditions. Test this with a synthetic reviewed-evidence row carrying an unseen query ID and a new paraphrase.
3. **Add truthful no-match outcomes.** Supported modes should distinguish `matches` from `no_confident_match`; unsupported semantic mode should return `unsupported`. Return the decision rule and threshold. Test exact, fuzzy, lexical, curation, and evidence negatives separately.
4. **Keep evidence routes stronger than paper hits.** For evidence questions, require paper/version/file hash, one-based PDF page, section, block ID, offsets, quote, and page artifact. Prefer concrete Results/protocol-step evidence over generic abstracts when the question asks for a mechanism or procedure. Reopen the page JSON and rendered PDF.
5. **Freeze retrieval code and thresholds before holdout authorship.** Record hashes for retrieval source, tests, DB, evidence review input, and threshold values. Evaluation-only code may be added afterward, but retrieval code must remain unchanged.
6. **Author holdout independently.** The holdout author may inspect catalog/extraction/evidence sources and development queries only to avoid duplicates. They must not inspect retrieval code, thresholds, search reports, or run the search system. Require answerable and deliberately unanswerable queries with fixed mode/outcome counts.
7. **Evaluate exactly once.** Verify frozen hashes, then run the unseen holdout without tuning. Separate metrics for answerable retrieval (Recall@1/5, MRR, route validity) from unanswerable-query abstention (correct-abstention rate and false-positive queries). If gates fail, report failure; do not tune against the blind set and relabel it blind.
8. **Run an independent ad-hoc verifier.** Use an OS-generated `/tmp/hermes-verify-*` script to test changed behavior, route reconciliation, freeze hashes, DB integrity/FKs, and baseline immutability. Delete it afterward. Report ad-hoc verification separately from canonical suite results.

## Suggested holdout composition

For a small pilot, 40–50 unique queries is sufficient to expose overfitting. Include:

- exact identifiers and normalized identifier forms;
- misspelled and partial titles;
- lexical mechanism/method queries;
- curation conflicts, missing full text, and OCR/manual-review states;
- evidence questions requiring concrete Results or protocol blocks;
- absent identifiers, absent papers, unsupported claims, and tempting shared-terminology negatives.

## Acceptance principles

- Exact answerable queries should normally be 100% rank 1.
- Other answerable modes should have a declared top-k gate fixed before evaluation.
- Required evidence routes must be 100% artifact-valid; fabricated locations must be zero.
- Unanswerable queries need an explicit abstention-accuracy gate (for example >=95%).
- Preserve development regression, but never treat development success as blind evidence.
- Keep literature infrastructure independent of scientific-project state, paths, hypotheses, or conclusions. Bibliographic terms such as STING or Xenium are valid paper content; project membership or project-specific relevance text is not.

## Common pitfalls

- A paper-level hit is not sufficient for a question asking for a concrete code/protocol step.
- OR-based FTS often returns plausible-looking one-token matches; require a documented confidence rule.
- Fuzzy title matchers always return a nearest title unless a threshold is enforced.
- Curation scorers can return every paper unless overlap is bounded.
- A holdout authored after reading thresholds or tuned after first evaluation is no longer blind.
- Do not place global literature handoffs in a scientific-project workspace merely because that project currently consumes related papers; use a literature-owned handoff area.
