# Blind holdout authoring for bounded literature retrieval

Use this procedure when independently creating a frozen holdout set without running retrieval.

## Authoring sequence

1. **Freeze scope before writing queries.** Record the only permitted catalog/database, prior evidence-review file, prior gold set, and source PDF/page artifacts that may be opened for evidence verification. Do not inspect retrieval implementation, candidate outputs, reports, tests, or previous holdouts.
2. **Inventory the pilot truth set.** From the permitted catalog/database, summarize canonical paper identities, source/pilot IDs, titles, identifiers and identifier relations, document/extraction states, validation issues, and available full-text routes. Do not carry scientific-project membership, paths, relevance prose, or lifecycle state into global retrieval artifacts.
3. **Reserve the distribution explicitly.** Assign contiguous holdout IDs and pre-allocate every mode/outcome cell before drafting. Keep a live counter so the final total and per-mode quotas cannot drift.
4. **Draft positive queries independently.** Use transformed identifiers, typo-heavy title forms, unseen lexical paraphrases, curation questions over structured state, and evidence questions tied to a concrete page/block route. Do not copy prior gold query strings.
5. **Draft difficult negatives, not random nonsense.** Prefer near-neighbor identifier mutations, fused-title decoys that mix two real records, and claims that share pilot terminology but reverse or contradict the supported direction. Every negative must have empty expected IDs and a note explaining why the pilot cannot support it.
6. **Verify evidence routes directly.** For every positive evidence row, reopen the permitted page JSON (and PDF when needed), confirm pilot ID, one-based PDF page, block ID, exact block text, and the claimed section hierarchy. Require claim-bearing terms in the block. A correct paper without a reopenable route is not enough.
7. **Emit one canonical judgment model twice.** Build JSONL rows first, then flatten the same in-memory rows into CSV. Encode arrays as compact JSON, booleans consistently, and null location fields as blanks in CSV; parse the CSV back and compare semantic equality with JSONL.
8. **Write a manifest.** Record authoring constraints, permitted sources actually inspected, prohibited sources not inspected, counts, exact-string deduplication against the prior gold set, isolation audit, retrieval-not-executed status, and exact UTF-8 byte counts/SHA-256 hashes for JSONL and CSV.
9. **Validate without retrieval.** Parse all artifacts; assert contiguous IDs, uniqueness, quotas, location rules, negative-field rules, JSONL/CSV agreement, evidence-route reopenability, project isolation, hashes, and bytes. Reopen the final manifest after any patch.

## Evidence-location conventions

- `expected_pdf_page` is the one-based PDF page index, not a printed page label.
- `expected_section` is a human-readable hierarchy such as `Results > Mechanism heading`.
- `expected_block_id` must exist in the page artifact for the expected pilot/source record.
- Set `location_required=true` only for positive evidence rows; all other rows keep page, section, and block fields null.

## Correction-only repair of blind authorship artifacts

When a parent requests repair of already-authored blind artifacts, keep the repair inside the original authorship boundary:

1. Open only the explicitly permitted truth sources plus the artifacts being corrected. Do not inspect retrieval implementations, thresholds, freezes, reports, tests, candidate outputs, or an exposed holdout.
2. Treat JSONL as the canonical judgment model and regenerate or semantically synchronize CSV from it. Validate typed equality after parsing CSV fields (JSON arrays, booleans, integers, and blank-as-null locations), not byte or string similarity.
3. Enforce the evaluator's exact outcome vocabulary everywhere. For schemas using `matches` and `no_confident_match`, reject the tempting singular `match` in JSONL, CSV, manifest distributions, totals, and validation summaries.
4. If a query must be replaced because of accidental exposure or collision, derive a fresh transformation only from allowed catalog metadata. Verify that identifier normalization maps to the intended canonical/source record and that the new query has zero exact-string overlap with the permitted prior gold set; never probe retrieval to choose the replacement.
5. Reapply location invariants after every correction: `location_required=true` only for positive evidence judgments, with page/section/block populated; every other row must use `false` with all location fields null or blank.
6. Reopen each positive evidence page artifact and confirm pilot ID, one-based PDF page, block ID/text, artifact hash, and database route. Evidence verification is truth-source validation, not retrieval execution.
7. Recompute distribution labels/counts and artifact byte counts/SHA-256 only after JSONL and CSV are final. Patch the manifest last, explicitly recording top-level `retrieval_executed=false` and a plain statement that no retrieval/search/evaluation command ran.
8. Perform one final parent-preflight validation that reopens the manifest, checks embedded artifact integrity against disk, and reports the manifest's own external byte count/hash. Do not claim candidate acceptance; report only authorship-artifact readiness.

## Pitfalls

- Do not treat a noncanonical identifier relation as a separate work; exact queries may legitimately target the relation while expecting the canonical record.
- Do not use `any expected ID found` semantics for multi-record curation judgments; all expected source records must be present at the cutoff.
- Do not author negatives merely because wording is absent verbatim. The underlying scientific claim must be unsupported by the bounded pilot.
- Do not call the search CLI while authoring or validating a blind set. Database/page inspection establishes ground truth; retrieval execution leaks implementation behavior into the holdout.
- Record generic skills/checklists loaded during authoring separately from system-specific sources. Generic procedural guidance does not reveal actual thresholds, but silently omitting it makes the isolation manifest inaccurate; actual source/tests/DB/results access invalidates blindness.
- A manifest that only lists planned checks is weaker than one recording completed validation results. Patch the result summary, then reopen and revalidate hashes/bytes.
