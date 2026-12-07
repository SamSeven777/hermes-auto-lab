---
name: literature-management
description: Umbrella skill for managing literature maps, primary papers, and automated summaries for research projects.
category: research-literature
version: 2.0
---

Overview
- Purpose: standardize how the lab discovers, verifies, stores, curates, retrieves, and reuses literature across projects.
- Scope: primary research, reviews, protocols, preprints, commentaries, corrections, and retractions; maintain one central library with project views, versioned source files, evidence locations, and reproducible search indexes.
- Reuse mature open-source components instead of rebuilding them. Lily owns literature semantics and retrieval quality; delegate complex database/service/integration coding to Coco through a bounded handoff with schemas, pilot fixtures, and acceptance tests.
- Keep the canonical library and retrieval workflow independent of monolithic RAG platforms.

Science-first modes:
- **Claim mode (default for an active paper):** register the exact claim/question, retrieve nearest direct evidence and contradiction, stop when the next scientific/manuscript decision is supportable, and return one compact claim/evidence/gap table plus residual uncertainty.
- **Library mode:** use complete-corpus inventory, migration, deduplication and full acceptance only when the task is explicitly collection/library infrastructure.
- Do not delay an experiment, analysis or manuscript for corpus-wide cleanup that cannot change the current decision.

Detailed Runyu Lab architecture, identity/version rules, retrieval contract, component choices, and pilot-first workflow: `references/runyu-lab-central-library.md`.

For expanding a pilot into a full legacy corpus, resolving stale source paths, content-addressed PDF links, batch migration, Lily-assisted retrieval, and safe cleanup boundaries, see `references/full-corpus-migration-and-assisted-curation.md`.

When canonical PDFs must survive planned archive cleanup, use the atomic regular-file copy, selective-rebuild preservation, path-promotion, and pre-deletion readiness workflow in `references/non-destructive-pdf-storage-migration.md`.

For the consolidated class-level rules learned from establishing the accepted central-library baseline—complete-source scope discovery, regular-object ownership, cross-collection/project identity, same-work/different-byte handling, source-independent rebuilds, exact deletion, and post-deletion acceptance—see `references/central-library-storage-and-collection-migration.md`.

When the PI designates papers as core to a scientific project, use `references/project-core-paper-designation.md`: distinguish citation use from formal project membership, store core priority separately from controlled scientific roles, enrich authoritative identifiers, export the project view, preserve frozen evidence packages, and verify every claimed artifact.

For verified DOI records with accessible XML but no validated PDF, use `references/metadata-only-open-access-registration.md`; preserve the limitation explicitly and register a future PDF as a successor observation.

Workflow
1) Governance: inspect `/srv/shared/project_registry.yaml`, the target project's `AGENTS.md`, and current status before writing. Project lifecycle can change; resolve it dynamically and never rely on a prior session's active/closed state.
2) Ingest: accept DOI/PMID/title/URL; fetch and cross-check bibliographic metadata; identify publication and preprint status.
3) Retrieve: follow the `paper-search-download` retrieval ladder. Prefer publisher version of record using legitimate UTSW campus-IP access; use legal OA fallbacks when needed.
4) Validate: reject HTML masquerading as PDF; verify magic/EOF/size, title/DOI match, hash, source URL, access method, and timestamp.
5) Record: update the central lab catalog first. Represent each project as a many-to-many view over stable `paper_id` values; do not copy canonical PDFs into project folders. Preserve legacy files by default and never overwrite/delete/relocate them implicitly. When the user explicitly chooses a storage migration, use verified content-addressed copy → catalog/search repointing → source-independent rebuild → exact-path deletion → post-deletion acceptance; retain historical paths only as provenance. If a legacy artifact is invalid, create a distinct verified replacement and flag both records.
6) Curate and summarize: classify study type and organism/system; record methods, findings, null/contradictory evidence, limitations, accessions, relevance, source URLs, verification date, and exact evidence locations when full text is available.
7) Index and evaluate: treat lexical/semantic indexes as rebuildable. Before bulk migration, use a difficult pilot and gold queries covering identifiers, fuzzy titles, multilingual semantic search, aliases, contradictions, and page-level evidence. Evaluate each mode independently; when a query expects multiple records, require all expected records within the cutoff rather than counting any overlap as success. Unsupported semantic rows must abstain explicitly and remain outside all success denominators. After development acceptance, freeze the accepted release, remove query-ID/fixture-aware ranking, add explicit `no_confident_match` decisions, freeze retrieval code and thresholds, and then run an independently authored holdout exactly once without post-result tuning. Report answerable retrieval metrics separately from unanswerable-query abstention metrics.
8) Reference and handoff: store reproducible provenance. Delegate complex coding to Coco only through a precise handoff containing schemas, immutable inputs, expected counts, realistic edge cases, and commands/tests that must pass; independently reopen and verify every returned artifact. After every new RED→GREEN slice, rerun the complete suite: only the latest worktree is the acceptance state, and public CLI/audit/report generation must be implemented before claiming completion. Global literature handoffs belong in `/srv/literature/handoffs/`, not in a scientific-project workspace.

Detailed retrieval hardening, generic reviewed-evidence ranking, truthful no-match behavior, and blind-evaluation procedure: `references/retrieval-hardening-and-blind-evaluation.md`.

For the authoring side of a frozen blind holdout—quota reservation, difficult negative construction, evidence-route verification, JSONL/CSV agreement, and manifest validation—see `references/blind-holdout-authoring.md`.

For independently adjudicating an existing question-only set against a bounded literature database—verdict/support-state semantics, compositional-decoy handling, exact evidence routes, isolation declarations, and validation when archived PDFs are unavailable—see `references/question-only-assisted-verdicts.md`.

For post-holdout failure preservation, polarity/absence limitations, compositional fuzzy decoys, evaluator exit-code correctness, and v3 remediation order, see `references/blind-failure-analysis-and-v3-remediation.md`.

For the complete freeze → isolated authorship → one-shot evaluation → exposed-regression → remediation → new-freeze lifecycle, including union-based multi-ID scoring, structured contradiction/absence claims, evidence-route ranking, and OS-safe temporary ad-hoc verification, see `references/blind-retrieval-remediation-and-freeze.md`.

For a compact operational checklist covering parent-side preflight, exact multi-ID cutoff semantics, one-shot exit-code preservation, failure categorization, and structured claim-guard safeguards, see `references/blind-holdout-governance-and-evaluator-semantics.md`.

Assisted retrieval and author/lab collections
- Treat deterministic exact/lexical/fuzzy search as a candidate generator, not the final scientific judge. Escalate paraphrase, contradiction, absence, multiple-record, and evidence-route questions to Lily curator review instead of calling the problem unsolvable.
- In assisted evaluation, hide gold fields from the curator, freeze verdicts before revealing gold, validate all source IDs, and reopen evidence routes. Post-exposure results remain regression-only even when perfect.
- Never infer collection size from a pilot DB. Inspect the original publication manifest, source PDF directory, and legacy registry, then report full-corpus counts separately from pilot-subset counts.
- When bootstrapping an author or lab collection, aggregate source observations under canonical papers, verify authorship against DOI metadata, and distinguish lab-led papers from collaborations.
- Before reacquiring a supposedly missing legacy PDF, search likely storage roots by filename and compare bytes to the recorded SHA-256. A stale database path or downloaded flag does not prove that the file was never downloaded; record a resolved path without moving the legacy artifact.
- Decide canonical storage policy explicitly before migration. For a self-contained `/srv` library, use verified content-addressed regular copies and remove only the exact approved source set after catalog/search repointing and end-to-end checks. Use archive-dependent symlinks only when the user explicitly chooses that policy.
- Keep source-file existence separate from processing readiness (`text-ready`, `OCR-required`, `font/layout recovery`, `metadata-only`).
- Migrate a bounded batch into a candidate DB copied from the accepted baseline so prior annotations remain available. Preserve legacy metadata as raw provenance while recording corrected canonical metadata and conflicts.
- A local LLM ingestion worker should begin only as a shadow annotator after file access and OCR are stable; its claims remain provisional until curator review.
- See `references/assisted-retrieval-and-collection-bootstrap.md` for the verdict contract, ingestion-worker sequencing, and collection-bootstrap checklist.
- For incremental batches over a copied pilot catalog—including content-addressed symlinks, separate file observations, authoritative author provenance, overlap extraction state, immutable-source checks, and classified baseline warnings—see `references/incremental-content-addressed-batch.md`.

Communication preference for this task class: when explaining the literature system to Runyu in Chinese, distinguish Lily's curation role from the retrieval software, use plain Chinese, avoid unexplained specialist shorthand, and state limitations and promotion status directly.

Data hygiene and pitfalls
- Do not treat preprints as equivalent to final peer-reviewed results; preserve explicit preprint↔published-version relations.
- Do not overwrite existing records. Use an internal stable `paper_id`; normalize DOI/PMID/PMCID and deduplicate file objects by SHA-256.
- A metadata-only record is not a full-text record. Processing state must never imply that a PDF was acquired.
- Same-work/different-byte files remain separate file/version observations; exact duplicate bytes should share one immutable file object.
- A paper may have multiple project roles, but CSV/JSONL/BibTeX exports must emit one bibliographic paper record with aggregated roles, not duplicate entries.
- Do not accept a coding subagent's self-reported success without independent tests, database reopen/integrity checks, real CLI edge cases, and artifact hash/path verification. Inspect the current test tree first: a subagent may generate a passing report and then leave a newer assertion in RED.
- Exercise public wrappers with dependency-requiring behavior, not only `--help`; help may pass under the wrong interpreter while fuzzy/parser/runtime commands fail because pinned packages exist only in the project environment.
- Do not treat BM25 overlap or one fuzzy-score threshold as proof that a claim is supported. Contradiction, direction, absence, extraction-state polarity, and compositional title decoys require structured curator facts or explicit abstention; see the blind-failure reference.
- Preserve the actual exit status of one-shot evaluators. When piping through `tee`, use `set -o pipefail` or `${PIPESTATUS[0]}` so a failed evaluator cannot appear successful at the shell layer.
- A failed or exposed holdout becomes development-only. Freeze the failure artifacts, remediate under a new version, and author a completely new holdout; never tune and rerun the same set as “blind.”
- For evidence-location acceptance, reopen or render the original PDF and verify the quoted span against the claimed page/block route. Distinguish one-based PDF page index from the printed page label (they may differ), and record both when available. A generic hit is insufficient when the query asks for a concrete protocol/code step; acceptance must assert that specific passage and a nonempty section path.
- Always cite DOI or PMID when available; include journal and year.
- Include dataset accession numbers if present (GEO/SRA/etc.) and link where possible.
- Ensure reproducible PDF paths, source URLs, retrieval method, verification timestamps, and registry edits.

Infrastructure/project boundaries
- Treat catalog, extraction, retrieval, evaluation, and pilot records under `/srv/literature/` as lab-wide infrastructure unless a project-specific deliverable is explicitly requested. A scientific project may consume a literature collection without owning the central library implementation.
- Store global literature handoffs under `/srv/literature/handoffs/`. Do not write into or recreate a scientific-project inbox for infrastructure work merely because an older administrative handoff once lived there; restarted projects must remain free of old literature-infrastructure state.
- Before closeout, search code, evaluation inputs, reports, docs, registries, and handoffs for project identifiers, project paths, project-state fields, and project-specific relevance prose. Distinguish legitimate paper-content terms from actual project dependencies, and make registry relevance project-neutral unless an explicit catalog membership records otherwise.
- Explain QA identifiers at first use: pilot-record IDs such as `P01` and evaluation-query IDs such as `Q039` are library test identifiers, not biological samples or project analyses.
- Never infer complete collection scope from a pilot database. Inventory the original manifest and source-file tree before reporting collection size or migration status.
- Represent lab collections and scientific projects as many-to-many views over stable `paper_id` values. If a project paper already belongs to Gao, Chen, or another collection, add project membership and provenance rather than re-ingesting or copying its PDF.
- Reuse canonical extraction and evidence across collections/projects. Store project relevance, roles, inclusion/exclusion, and notes only in the project view; do not write project conclusions into canonical paper metadata.
- When source and canonical storage are on different filesystems, hard links are unavailable. Ask which dependency model is intended: explicit symlinks to retained sources, or verified copy-then-delete into canonical regular objects. Never silently choose archive-dependent symlinks when the user expects `/srv` ownership.
- Resolve valid stale-path aliases before promotion instead of accepting missing-file audit exceptions; retain the stale path as provenance.
- Routine cache-cleanup evidence is not part of the canonical library starting baseline unless Runyu explicitly requests it.
- See `references/retrieval-pilot-closeout-and-project-isolation.md` for the isolation audit, immutable evaluation-versioning rule, concrete evidence-route gates, and local-LLM sequencing.
- See `references/central-library-collection-and-project-views.md` for full-corpus discovery, content-addressed source handling, accepted starting baselines, cross-collection deduplication, and scientific-project literature views.
- See `references/central-library-collections-storage-and-project-views.md` for explicit storage-policy selection, regular-file copy-then-delete migration, transitional `pdfs/` retirement, same-work/different-byte handling, and final acceptance gates.

Cleanup of superseded literature artifacts
1. Inventory candidate paths and classify each as canonical, active derived, superseded/failed, cache, or unresolved before deletion.
2. Ask for an exact deletion scope when “old” or “unneeded” could include valid PDFs, catalogs, manifests, reports, or active work.
3. Delete only approved failed/superseded paths; preserve canonical PDFs, current catalog/manifest/schema/provenance, and active implementation roots.
4. Remove or update dangling registry fields, handoff rows, indexes, and documentation references that pointed to deleted artifacts.
5. Verify approved paths are absent, protected artifacts still exist with expected hashes, machine-readable registries parse, and the relevant tests remain green. Run tests before final cache cleanup because subprocesses may regenerate `__pycache__`.
6. Record cleanup under global literature infrastructure, not an unrelated scientific project.

See `references/infrastructure-boundaries-and-cleanup.md` for the reusable classification and verification checklist.

For bounded exact/FTS5/fuzzy retrieval implementation, evaluation semantics, evidence-route checks, and final acceptance artifacts, see `references/bounded-fts5-retrieval-acceptance.md`.

For migrating complete legacy lab collections into one central catalog—including full-corpus discovery before pilot selection, content-addressed PDF links, multi-collection deduplication, batch ingestion, metadata correction, search rebuilding, exact-path acceptance, and path-approved cleanup—see `references/collection-migration-and-batch-ingestion.md`.

For recall-oriented Lily candidate packets, recursive hidden-gold isolation, curator-verdict validation, post-curation scoring, and stale-report prevention, see `references/lily-assisted-retrieval-workflow.md`.

Umbrella integration points
- The skill.md should include a pointer to any references files created by session so future users know where to find per-paper notes.
- If an update to an existing paper is needed, patch under the same paper_id, not by removing and re-adding.

Notes for the curator
- This is an evolving skill; patch it when new patterns emerge (for example multi-paper ingestion, batch processing, hybrid retrieval, or project views over the central library). Keep the canonical library and retrieval workflow independent of monolithic RAG platforms.
