# Runyu Lab central literature library — design reference

This reference captures the durable architecture and operating lessons from the 2026-07-30 library design/pilot session. It supplements the class-level `literature-management` workflow; paths and pilot counts are examples, not universal assumptions.

## User workflow preference

- Reuse mature open-source components; do not rebuild reference managers, PDF parsers, vector databases, citation engines, or monolithic RAG platforms.
- Lily owns discovery, metadata verification, version identity, tags, provenance, evidence quality, and retrieval evaluation.
- Hand complex database/service/integration coding to Coco with a precise schema, pilot manifest, and acceptance tests.
- The library must work directly through its catalog/retrieval interfaces; Dify is not part of the architecture or workflow.

## Durable architecture

Use one central lab library and project views over it:

1. **Immutable source layer** — verified PDFs/source files, one object per SHA-256, with provenance and access scope.
2. **Authoritative catalog** — SQLite (or a later relational replacement) for papers, identifiers, versions, files, authors, tags, projects, accessions, annotations, and ingestion/audit records.
3. **Evidence layer** — page/section/paragraph-aware extracted text with PDF page index, printed page label, character span, and optional bounding boxes.
4. **Derived search layer** — lexical/FTS and semantic indexes that can be rebuilt from canonical records and extracted evidence.

A vector database is never the bibliographic source of truth. Project sheets, BibTeX/RIS, search indexes, extracted text, and UI exports are derived artifacts.

## Identity and version rules

- Stable internal `paper_id`; DOI/PMID/PMCID/repository IDs are normalized identifiers.
- Exact SHA-256 deduplicates file objects, not scholarly works.
- Preserve preprint, accepted manuscript, publisher VOR, author copy, repository copy, correction, retraction, and supplementary relationships.
- An unclassified file-bearing manifest may temporarily use `source-observation`, but Lily must later assign a scholarly version type.
- Metadata-only records are valid catalog entries but must never imply that full text is present.
- Same-work/different-byte PDFs remain distinct file observations under one paper identity.
- Null, contradictory, and retracted evidence remains discoverable and explicitly labeled.

## Project model

Projects reference central `paper_id` values through many-to-many membership. A paper can have multiple roles in one project (for example `mechanistic` and `background`) but bibliographic exports must emit one paper record with aggregated roles, not duplicate entries.

Recommended roles: `background`, `mechanistic`, `methods`, `benchmark`, `translational`, `contradictory`, `null`, `protocol`, `dataset-source`, `excluded`.

## Retrieval contract

Every content result should expose:

- paper/version/chunk identity;
- title and DOI/PMID when available;
- study type and organism/system;
- source PDF path and SHA-256;
- PDF page, printed page, section path, paragraph/span, and quote;
- retrieval mode/score and extraction warnings.

Support exact identifier lookup, fuzzy title/author matching, lexical full-text search, metadata/tag/project filters, multilingual semantic association, and explicit abstention when evidence is absent.

## Open-source division of labor

- Zotero: optional human-facing collections, annotations, and citation workflow.
- GROBID: primary scholarly PDF structure, references, citation contexts, and coordinates.
- Docling: OCR/complex layout/table/image fallback.
- SQLite/FTS5: authoritative lightweight catalog and lexical search for the initial scale.
- Qdrant: rebuildable semantic index with payload filters.
- PaperQA2/Haystack: patterns for evidence selection, hybrid retrieval, reranking, and grounded citations.

Do not let any one of these become the only canonical store.

## Pilot-first implementation pattern

Before bulk migration:

1. Create policy, controlled tag taxonomy, project roles, and paper/evidence/project schemas.
2. Select a deliberately difficult 20-ish record pilot: clean PDFs, same-work/different-file, preprint/VOR conflict, metadata-only, OCR failures, malformed fonts, review/protocol/primary research, human/mouse/in-vitro, supplements/accessions.
3. Verify metadata against authoritative sources and validate every local PDF hash/magic/size.
4. Build a gold query set covering exact DOI, fuzzy title, English lexical, Chinese→English semantic, aliases, contradictions/nulls, and exact evidence location.
5. Give Coco a bounded handoff for catalog/CLI only; defer parser/vector/UI scope.
6. Independently re-run tests and audits. Never accept a subagent’s completion claim without reopening artifacts.
7. Exercise multi-role export and other realistic edge cases beyond the provided smoke test.
8. Promote only after identity counts, file integrity, transaction rollback, idempotency, and project export semantics pass.

## Session example (non-normative)

The initial Runyu Lab pilot used 20 source records representing 19 scholarly identities, 18 PDF observations, and 2 metadata-only records. It intentionally surfaced DOI recovery, preprint/VOR conflicts, OCR needs, and a multi-role export duplication bug. These counts are regression fixtures for that pilot only, not global library invariants.
