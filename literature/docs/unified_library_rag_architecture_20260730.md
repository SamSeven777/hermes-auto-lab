# Unified Lab Literature Library and Project-Reference Architecture

**Audit date:** 2026-07-30  
**Legacy system inspected:** `/archive/home.old/home/s441857/project/rag_corpus/`  
**Scope:** Read-only inspection; no archived file was modified.

## Executive recommendation

Maintain **one central, immutable lab paper library** and treat projects as database-backed views/collections over it. Do not copy the same PDF into each project and do not use a vector database as the authoritative catalog.

Use four layers:

1. **Immutable source layer:** verified PDF/version files and publisher provenance.
2. **Catalog layer:** SQLite as the authoritative registry for papers, versions, files, tags, projects, annotations, and accessions.
3. **Evidence layer:** page/section/paragraph-aware extracted text that preserves a route back to the original PDF location.
4. **Search layer:** SQLite FTS5 for exact/lexical search plus Qdrant for semantic/associative retrieval; both are derived and rebuildable.

Projects should reference central `paper_id` values through many-to-many relations and may export a project-specific sheet, BibTeX/RIS, and evidence pack without duplicating the canonical PDF.

## Findings from the legacy RAG corpus

### Assets worth preserving

- 153 publication metadata records.
- 151 files under `full_text/`; all 151 begin with a valid PDF header.
- No duplicate PDF hashes were found.
- PDF size range: 59,751–16,295,713 bytes; median 929,498 bytes.
- PDF page range: 2–50 pages; median 9 pages.
- 123 records have validated DOI metadata and no duplicate DOI was found.
- The Qdrant collection uses 1,024-dimensional cosine vectors, consistent with `BAAI/bge-large-en-v1.5`.
- README reports 6,897 embedded chunks.
- The separation between metadata, source PDF, ingestion code, and vector storage is conceptually sound.

### Problems that prevent it from serving as the lab-wide canonical library

1. **Numeric filenames are not stable identities.** `147.pdf` is meaningful only while paired with one specific `publications.json`. Use normalized DOI/PMID or an internal UUID as `paper_id`.
2. **Metadata state is stale relative to files.** For example, record 147 says `downloaded: false`, while `full_text/147.pdf` exists and is valid.
3. **`docs/*.txt` are metadata cards, not full text.** All 153 exist, but their sizes are only 477–910 bytes. The README wording can incorrectly imply they are normalized article text.
4. **Two records lack PDFs.** Indices 1 and 2 fall back to metadata-only text, yet a corpus-level ingestion can still report zero skipped records.
5. **Four PDFs need OCR/layout recovery.** Files 010, 108, and 130 yielded essentially no text on the first two pages; 044 produced text but did not match the expected title, so it needs manual/title validation.
6. **Character chunking destroys evidence coordinates.** `ingest.py` normalizes all whitespace and slices every 1,200 characters with 200-character overlap. Payloads have chunk index but no page, section, paragraph, table/figure, or bounding box.
7. **Retrieval is dense-only top-5.** There is no DOI/title/author exact search, BM25/lexical retrieval, fuzzy title matching, synonym/acronym expansion, metadata filtering, hybrid fusion, or reranking.
8. **The API does not return citations.** It passes title/year to the generator but does not return DOI, PDF path, page, section, quoted span, or retrieval score to the user.
9. **Qdrant is being asked to carry too much meaning.** It is suitable as a derived semantic index, not as the authoritative bibliographic/provenance database.
10. **Operational environment is archived/broken.** No Qdrant, Uvicorn, or vLLM listener is active. The archived virtual environment is 7.3 GB and lacks a usable `venv/bin/python` at its new path.
11. **English-only embedding limits Chinese and mixed-language queries.** `bge-large-en-v1.5` is strong for English semantic retrieval but is not the best default for Chinese query → English paper retrieval.

## Proposed canonical filesystem

```text
/srv/literature/
├── library.db                     # authoritative SQLite catalog + FTS5
├── schema/
│   ├── schema.sql
│   └── tag_taxonomy.yaml
├── objects/                       # immutable source objects
│   └── sha256/ab/cd/<hash>.pdf
├── papers/                        # human-readable stable links/manifests
│   └── <paper_id>/
│       ├── paper.json
│       ├── source.pdf -> ../../objects/...
│       ├── provenance.json
│       └── versions.json
├── extracted/                     # derived, rebuildable
│   └── <paper_id>/
│       ├── document.md
│       ├── pages/page-0001.txt
│       ├── layout/page-0001.json
│       ├── sections.json
│       ├── references.json
│       └── extraction_report.json
├── annotations/                   # curator-owned evidence records
│   └── <paper_id>.jsonl
├── indexes/                       # derived, rebuildable
│   ├── qdrant/
│   └── manifests/
├── projects/                      # lightweight views, not PDF copies
│   └── <project_id>/
│       ├── collection.yaml
│       ├── papers.csv
│       └── references.bib
├── tools/
└── docs/
```

The existing `/srv/literature/` files should be preserved. Migration should be additive: hash and register existing artifacts, create stable object entries, and leave compatibility links where needed.

## Authoritative relational model

Recommended SQLite tables:

- `papers`: internal UUID, normalized DOI, PMID, PMCID, title, journal, year, publication type, status.
- `paper_versions`: version of record, accepted manuscript, preprint, correction/retraction relationships.
- `files`: SHA-256, byte size, MIME, path, source URL, retrieval method, license/access scope, verification time.
- `authors` and `paper_authors`: ordered authors and ORCID.
- `projects` and `paper_projects`: many-to-many membership, project role, inclusion status, priority, notes.
- `tags`, `paper_tags`, and `project_tags`: controlled hierarchical tags and provenance of tag assignment.
- `accessions`: GEO/SRA/BioProject/ArrayExpress/Zenodo/etc.
- `fulltext_pages`: paper/version/page text and page label.
- `sections`: structured headings and page ranges.
- `chunks`: chunk text plus `page_start`, `page_end`, `section_id`, paragraph range, character offsets, and optional bounding boxes.
- `annotations`: claim, quoted evidence, interpretation, limitation, curator, and exact source location.
- `citations`: outgoing references and resolved internal target paper IDs.
- `retrieval_runs`: embedding model/version, chunker version, extraction hash, and index timestamp.

Critical constraints:

- Unique normalized DOI when present.
- Unique PMID/PMCID when present.
- Unique file SHA-256.
- Project membership never changes canonical paper identity.
- Every annotation/evidence claim must resolve to a paper version and original location.

## Tags and sheets

Use tags as controlled facets rather than directories. Suggested top-level namespaces:

- `topic:` STING, cDC1, acidity, HCC, immunotherapy.
- `mechanism:` type-I-IFN, antigen-presentation, trafficking.
- `system:` human, mouse, organoid, cell-line, in-vitro.
- `study:` primary, review, protocol, preprint, commentary.
- `method:` Xenium, scRNA-seq, flow, IHC, mouse-model.
- `evidence:` mechanistic, correlative, null, contradictory.
- `status:` unread, screened, included, excluded, annotated, needs-OCR.
- `access:` publisher-VOR, PMC, accepted-manuscript, preprint.

A “sheet” should be an export/view, not the database itself. Each project sheet can include title, DOI/PMID, year, project role, tags, inclusion decision, evidence grade, curator note, PDF link, and last verification date.

## Full-text extraction and evidence location

Use a tiered extraction pipeline:

1. Validate the PDF artifact.
2. Extract with a layout-aware parser. Prefer GROBID for scholarly structure and references; use PyMuPDF/pdfplumber for page text and coordinates.
3. Detect low-text/image pages and run OCR only where needed.
4. Preserve page boundaries and section hierarchy.
5. Generate chunks on semantic boundaries (section/paragraph), not fixed raw character windows.
6. Store every chunk with exact provenance:
   - paper and version ID;
   - PDF SHA-256;
   - printed page label and PDF page index;
   - section/subsection;
   - paragraph IDs;
   - character offsets;
   - optional bounding boxes;
   - extraction/chunker version.

A search hit must be able to open the original PDF at the correct page and display the quoted text. Retrieval snippets without a recoverable source location should not be used as evidence.

## Search design

### Fast exact and fuzzy search

Use SQLite for:

- DOI/PMID/accession exact lookup.
- Title, author, journal, tag, year, organism, and project filters.
- FTS5 BM25 over titles, abstracts, headings, page text, annotations, and accessions.
- A trigram/title-normalization index plus RapidFuzz for misspellings and “did you mean” suggestions.

### Semantic and associative search

Keep Qdrant as a derived vector index, but rebuild it with richer payloads and a multilingual model. A strong default is BGE-M3 or another validated multilingual biomedical-capable embedding model. Use separate indexes or payload types for:

- article-level title/abstract embeddings;
- section/paragraph chunks;
- curator annotations and evidence claims.

Retrieve with hybrid fusion:

1. normalized metadata/exact matches;
2. FTS5 BM25 lexical hits;
3. dense semantic hits;
4. optional sparse embedding hits;
5. reciprocal-rank fusion;
6. cross-encoder reranking;
7. diversity control so one paper does not occupy every result slot.

Query expansion can include spelling correction, acronym expansion, MeSH/UMLS synonyms, gene aliases, citation neighbors, co-tagged papers, and “similar papers.” This supports quick search, fuzzy search, and associative discovery without sacrificing precise evidence location.

## Project integration

A project should contain only a small manifest such as:

```yaml
project_id: project_x
collection_query:
  any_tags: [topic:STING, system:mouse]
pinned_papers:
  - paper_id: doi:10.1126/sciimmunol.adj3945
    role: mechanistic-background
    status: included
    note: cDC1-intrinsic STING evidence
```

Project workflows resolve `paper_id` to the central PDF and extracted evidence. If a project needs a frozen release, export a manifest containing paper/version IDs and file hashes. Do not copy the PDFs unless an offline release or external handoff specifically requires a snapshot.

## Migration from the legacy corpus

1. Keep the archive read-only.
2. Import 153 metadata records into staging tables; normalize DOI/PMID and verify authoritative metadata.
3. Hash all 151 PDFs and register them as immutable file objects.
4. Match each numeric file to the metadata record and validate title/DOI.
5. Flag files 010, 108, and 130 for OCR; manually verify 044.
6. Mark records 1 and 2 as metadata-only until full text is legitimately acquired.
7. Extract page-aware text and build structured chunks.
8. Create project/tag memberships such as `collection:Gao-lab-publications` instead of treating the corpus as a standalone library.
9. Build SQLite FTS5 and a new Qdrant collection from the same canonical chunk manifest.
10. Create retrieval tests with exact, fuzzy, Chinese→English, page-location, and contradiction queries before replacing the old index.

## Recommended implementation order

### Phase 1 — catalog and artifact integrity

- Finalize schema and controlled tag taxonomy.
- Import current `/srv/literature/` plus the archived corpus read-only.
- Deduplicate by DOI/PMID/SHA-256.
- Add project membership views and spreadsheet exports.

### Phase 2 — full-text evidence layer

- Page-aware extraction, OCR fallback, section/reference parsing.
- Chunk provenance and PDF page links.
- Curator annotations/evidence tables.

### Phase 3 — hybrid retrieval

- SQLite FTS5, fuzzy suggestions, filters.
- Multilingual semantic index in Qdrant.
- Fusion/reranking and citation-rich results.

### Phase 4 — project and human-facing delivery

- Project manifests and frozen releases.
- Search UI/API supporting metadata, lexical, fuzzy, and associative modes.

## Acceptance criteria

- A DOI, PMID, partial title, misspelled title, Chinese concept query, gene alias, or project tag finds the expected paper.
- Every content result returns paper title, DOI/PMID, PDF path, section, page, and quoted span.
- Clicking/opening the result reaches the correct original page.
- The same paper can belong to multiple projects without duplicate canonical PDFs.
- Updating project membership never re-ingests or relocates a PDF.
- SQLite alone can rebuild all FTS and Qdrant indexes.
- Invalid HTML artifacts cannot enter the PDF collection.
- OCR and low-confidence extraction are explicitly flagged.
- Project exports are reproducible from manifest and hashes.
