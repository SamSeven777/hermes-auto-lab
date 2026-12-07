# Question-only assisted verdicts for bounded literature evaluation

Use this procedure when independently adjudicating an existing question set against a bounded literature database and source-page artifacts, without hidden gold or retrieval-system outputs. This is assisted curation, not blind holdout authorship and not retrieval evaluation.

## Inputs and isolation

1. Freeze the exact permitted inputs before inspection: question JSONL, canonical/pilot database, explicitly allowed review tables, and source page/PDF artifacts.
2. Do not inspect hidden judgments, holdout manifests, search indexes, retrieval implementations, thresholds, candidate packets, reports, logs, failure analyses, or search outputs.
3. Record both permitted sources actually inspected and prohibited source classes not inspected. State explicitly that retrieval/search was not executed and that no blind-acceptance claim is being made.

## Verdict model

Emit exactly one row per question with:

- `query_id`
- `assisted_outcome`: `matches` or `no_confident_match`
- `selected_pilot_ids`: all required source observations, not merely one overlapping result
- `support_state`: `supported`, `contradicted`, `absent`, or `unknown`
- `evidence_routes`: exact reopenable routes only for supported concrete evidence answers
- `rationale`: concise truth-source justification
- `provenance_paths`: permitted artifacts that support the judgment

Use `contradicted` when the bounded evidence states the reverse direction or polarity. Use `absent` when no bounded record supports the identifier, fused concept, curation state, or claim. Use `unknown` only when the bounded sources genuinely cannot decide. For `no_confident_match`, require empty selected IDs and empty evidence routes.

## Adjudication patterns

- Normalize DOI wrappers and case before comparing identifiers. A noncanonical preprint/conflict identifier may legitimately resolve to the canonical published work when the database records that relation.
- Treat typo-heavy title descriptions as matches only when the bounded catalog identifies a unique work.
- Reject compositional decoys that fuse concepts from multiple real papers into a nonexistent single work; classify them as absent rather than selecting partial matches.
- For reversed scientific claims, return `no_confident_match` with `contradicted`, even when the query shares many terms with the correct paper.
- For curation questions, answer from structured database state. Multi-record answers must include every qualifying pilot/source observation.
- Distinguish paper identity from source observation: distinct-byte files of one DOI-defined work can require multiple pilot IDs.

## Evidence-route verification

For every supported evidence question:

1. Identify the claim-bearing page and block from database extraction tables.
2. Reopen the exact page JSON.
3. Verify pilot ID, one-based PDF page, block ID, exact block text, and a meaningful section path.
4. Confirm the page artifact SHA-256 against the database.
5. Include `{pilot_id, pdf_page, section_path, block_id, page_artifact_path}`.

Unsupported, contradicted, or absence questions must have empty evidence routes. Their provenance may still cite a page artifact that demonstrates the reverse claim.

## Validation and manifest sequencing

1. Write the verdict JSONL first and hash it.
2. Write a manifest containing distributions, isolation declarations, inspected/prohibited sources, unresolved ambiguities, and the verdict artifact hash.
3. Validate row count, contiguous unique IDs, exact schema/vocabularies, negative invariants, selected IDs against the database, and database integrity.
4. Reopen every evidence route and compare page JSON text with the extraction-block row.
5. Hash-check all registered page artifacts when feasible.
6. Treat unavailable archived PDF paths as an explicit availability limitation, not as a hash mismatch. Verify every accessible PDF, report inaccessible counts/paths, and do not claim all source PDFs were rehashed.
7. Patch the manifest with completed validation results last, then reopen it and report the manifest's external byte count and SHA-256. Do not attempt to embed the manifest's own hash recursively.

## Pitfalls

- Do not run retrieval merely to see what the system would return; that compromises independent adjudication.
- Do not populate evidence routes for a contradicted claim just because a page proves the opposite.
- Do not downgrade a supported scientific answer solely because the source record has a documented provenance conflict; preserve that curation caveat separately.
- Do not silently erase curator uncertainty, such as a publication type flagged for confirmation; include it under unresolved ambiguities.
- A missing historical absolute PDF path does not invalidate a verified, hash-matching page artifact, but it limits claims about source-PDF revalidation.
