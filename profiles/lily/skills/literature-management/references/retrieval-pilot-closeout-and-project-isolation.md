# Retrieval pilot closeout and scientific-project isolation

Use this checklist when a lab-wide literature catalog, extraction, retrieval, evaluation, or paper-reading pilot coexists with active scientific projects.

## Isolation audit

1. Treat `/srv/literature/` infrastructure as independent of every scientific project.
2. Search implementation, evaluation inputs, reports, documentation, registries, and handoffs for project identifiers, project paths, project-state fields, and project-specific relevance language.
3. Distinguish legitimate paper-content terms (for example, a paper title mentioning STING or Xenium) from contamination such as “our HCC project,” a project root, project cohort assumptions, or project conclusions.
4. Make registry relevance project-neutral unless a many-to-many project membership is explicitly recorded in the catalog.
5. Store global literature handoffs under `/srv/literature/handoffs/`. Do not recreate or write into a restarted scientific project's inbox merely because an older administrative handoff once lived there.
6. Verify the isolation search returns zero project dependencies. Do not delete scientific-project history while cleaning literature infrastructure.

## Immutable evaluation evolution

- Preserve accepted gold/evaluation v1 inputs as immutable.
- Add corrected curator judgments as v2 rather than editing v1 in place.
- Record hashes and explain which historical fields remain unresolved in v1.
- Make acceptance consume the additive current judgments explicitly.

## Evidence-query acceptance

A paper-level hit or abstract overview is insufficient when the query asks for a concrete result or protocol step.

- For a mechanistic result, prefer the Results block that directly reports the comparison/outcome over an abstract summary.
- For a protocol query, require the actual numbered step or code block, not the overview.
- Assert paper/version identity, one-based PDF page, section path, block ID, character offsets, quote, source PDF, and page artifact.
- Reopen the page JSON and check exact block text and offsets.
- Render the original PDF page and visually verify the visible heading and evidence before marking a location curator-final.
- Add a RED regression for the specific evidence route before changing retrieval behavior.

## Pilot closeout sequence

1. Run exact/lexical/fuzzy/curation/evidence tests and baseline regressions.
2. Evaluate only the declared scored modes; semantic rows must explicitly abstain and remain outside the denominator.
3. Reopen SQLite and check integrity, foreign keys, index counts, idempotent rebuild, and every indexed route.
4. Verify immutable catalog/extraction/source hashes before and after.
5. Run a fresh focused ad-hoc verifier from an OS-generated `/tmp/hermes-verify-*` path; remove it after execution and report it as ad-hoc evidence rather than substituting it for a canonical suite.
6. Write the final global handoff and update its artifact hashes after the last acceptance run.

## Local-LLM sequencing

Do not deploy a local paper-reading worker merely because the development retrieval set passes. First freeze the deterministic pilot, finalize curator evidence locations, and evaluate a blind holdout containing no-answer, misleading, ambiguous, contradictory, metadata-only, and OCR-blocked cases. A future local worker should receive only verified page/block candidates and must emit citations, quotes, routes, uncertainty, and explicit abstention; it is not the metadata authority or truth layer.
