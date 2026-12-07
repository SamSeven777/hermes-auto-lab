# Runyu Lab Literature Library Policy v1

**Effective:** 2026-07-30  
**Owner:** Lily, lab librarian  
**Scope:** `/srv/literature/` and all project views that reference it

## Purpose

Maintain one trustworthy lab-wide library of papers, full text, provenance, annotations, and evidence locations. Projects consume database views and exports; they do not create independent canonical paper stores.

## Invariants

1. **One immutable file object per SHA-256.** Identical bytes are stored once; friendly paper paths may link to the object.
2. **Stable paper identity.** Every work has an internal `paper_id`. DOI, PMID, PMCID, arXiv/bioRxiv identifiers, and title fingerprints are identifiers, not mutable folder names.
3. **Versions are retained, not overwritten.** Preprint, accepted manuscript, version of record, correction, retraction notice, supplement, and protocol relationships are explicit.
4. **No silent replacement or deletion.** Suspect legacy artifacts remain preserved and flagged until Runyu approves lifecycle action.
5. **Catalog is authoritative; indexes are derived.** SQLite records, manifests, and immutable files are canonical. FTS5, Qdrant, extracted text, sheets, BibTeX/RIS, and other exports must be rebuildable.
6. **Evidence must be locatable.** Every quoted or retrieved claim resolves to paper/version, PDF SHA-256, PDF page index, printed page label when available, section path, paragraph/span, source URL, and extraction version.
7. **Projects are many-to-many views.** Adding or removing project membership never copies, relocates, or mutates the canonical PDF.
8. **Subscription access remains internal.** Publisher PDFs obtained through UTSW access are research-internal unless their license explicitly permits redistribution.
9. **Metadata requires authoritative verification.** DOI/PMID/title/year/journal are checked against PubMed, Crossref, publisher, repository, or another authoritative record. Conflicts are recorded, not silently resolved.
11. **Human/model systems remain separate.** Human, mouse, other animal, organoid, cell-line, and in-vitro evidence are tagged independently.
12. **Null and contradictory findings are preserved.** Retrieval and synthesis must expose negative, null, and conflicting evidence.
13. **No monolithic RAG platform dependency.** Lily/Hermes uses the catalog and retrieval interfaces directly.

## Canonical versus derived artifacts

### Canonical

- Verified bibliographic records and identifier mappings.
- Immutable PDF/source objects and provenance records.
- Version relationships.
- Controlled tags and project membership.
- Curator annotations/evidence records.
- Dataset accessions and citation relationships after verification.

### Derived and rebuildable

- Extracted Markdown/text/TEI/layout JSON.
- OCR output.
- FTS5 indexes and Qdrant collections.
- Embeddings, reranking caches, thumbnails, sheets, BibTeX/RIS, and reports.

## Ingestion states

`discovered → metadata_verified → file_verified → extracted → curator_reviewed → indexed`

A file-bearing manifest may enter the catalog temporarily as an unclassified `source-observation`; Lily must later curate it into a scholarly version type such as publisher VOR, accepted manuscript, preprint, author copy, or repository copy.

Exceptional states: `metadata_conflict`, `access_blocked`, `invalid_artifact`, `needs_ocr`, `needs_manual_review`, `superseded`, `retracted`.

A record may exist without full text, but its state must never imply that full text was acquired.

## Duplicate and version resolution

Resolution order:

1. Exact file SHA-256.
2. Normalized DOI/PMID/PMCID or repository identifier.
3. Version relationship from publisher/repository metadata.
4. Normalized title + first author + year with manual review.

Files with identical scholarly work but different bytes remain separate `paper_version`/`file` records. Supplements are related files, not independent papers unless they have their own citable identity.

## Retrieval contract

Every content hit must return:

- `paper_id`, `version_id`, `chunk_id`;
- title and DOI/PMID when available;
- study type and organism/system;
- source PDF path and SHA-256;
- page, section, paragraph/span, and quote;
- retrieval mode and score;
- extraction confidence/warnings.

Unsupported questions should produce an explicit abstention rather than a plausible uncited answer.

## Project workflow

Each project may maintain:

- `collection.yaml` with query rules and pinned papers;
- `papers.csv` as a review sheet;
- `references.bib`/RIS;
- an evidence table or frozen release manifest.

These files point to central `paper_id` and `version_id` values. A frozen release includes hashes; it does not redefine canonical identity.

## Change control

- Schema and taxonomy changes are versioned.
- Bulk ingestion occurs in reviewed batches with manifests and audit reports.
- Parser, embedding, chunker, and reranker model revisions are pinned and recorded.
- Retrieval regressions are evaluated against Lily’s gold query set before promotion.
