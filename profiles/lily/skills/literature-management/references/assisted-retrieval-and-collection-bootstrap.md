# Assisted retrieval and collection bootstrap

Use this reference when deterministic retrieval is useful for recall but cannot safely decide scientific support, contradiction, absence, or exact evidence.

## Assisted retrieval contract

1. Create a question-only input that hides expected outcomes, paper IDs, and evidence locations.
2. Generate a broad candidate packet rather than forcing the first automatic hit to be the answer. Include canonical identity, all source observations, identifiers, title similarity, metadata/curation state, text routes, reviewed evidence, and structured claims.
3. Have Lily make the final literature judgment: `supported`, `contradicted`, `absent`, or `unknown`; select every required source observation; and inspect original page artifacts for concrete evidence questions.
4. Validate curator output before evaluation or delivery:
   - `matches` requires nonempty known source IDs;
   - `no_confident_match` requires empty IDs and routes;
   - minimal page/block locators should be enriched from the database, then reopened against page JSON;
   - provenance paths must exist.
5. Reveal gold only after verdicts are frozen. Score answerable and no-match rows separately, require all expected source IDs across the cutoff, and require the exact expected route when the test specifies one.
6. Label post-exposure runs as regression only. A perfect assisted regression is operational evidence, not a new blind acceptance.

## Why this layer is needed

Keyword and fuzzy rules are good candidate generators but are not reliable final judges for:
- reversed biological direction;
- absence questions;
- compositional title decoys;
- multiple expected records;
- claims outside a small reviewed-evidence index.

Do not interpret a deterministic-search failure as an unsolvable literature problem. Escalate to curator review before concluding that no paper can be found.

## Ingestion-worker sequencing

A local LLM may later draft provisional article type, methods, entities, claims, limitations, and evidence candidates. It must not own canonical identifiers, deduplication, publication status, retractions, or final claim support. First resolve file access and OCR; then run a shadow benchmark against curator-verified records. Keep all model output provisional until Lily reviews the source passage.

## Bootstrapping a lab/author collection

1. Start from canonical papers, not file rows; aggregate duplicate source observations.
2. Verify authorship against authoritative DOI metadata and, when available, first-page author text.
3. Distinguish all coauthored papers from lab-led/corresponding-author work and collaborations; do not silently equate them.
4. Before reacquiring a supposedly missing PDF, search known legacy roots by filename and verify candidate bytes against the recorded SHA-256. A stale path is not evidence that the file was never downloaded.
5. Record readiness separately from file existence: text-ready, OCR-required, layout/font recovery, or metadata-only.
6. Preserve files in place; record resolved paths and hashes rather than moving legacy artifacts.

## Communication preference

When explaining retrieval infrastructure to Runyu, use plain language first. Define any necessary term at first use and clearly separate: (a) what the automatic database does, (b) what Lily reviews, and (c) what has actually been verified.