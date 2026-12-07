# Runyu Lab Central Literature Library

This directory is the canonical starting point for the lab-wide literature library.

## Baseline

- Status: `accepted-starting-baseline`
- Initial collection: `gao_lab_batch_001`
- Coverage: Gao legacy indexes G129–G153
- Canonical works in the initial collection: 25
- Canonical catalog: `/srv/literature/library/catalog/library_v1.db`
- Rebuildable search database: `/srv/literature/library/search/library_search_v1.db`
- Acceptance report: `/srv/literature/library/reports/gao_lab_batch_001_acceptance.json`

## Layout

- `objects/sha256/` — canonical content-addressed regular PDF files
- `catalog/` — authoritative SQLite catalog
- `manifests/` — reproducible source and metadata manifests
- `collections/` — collection views and bibliographic exports
- `search/` — rebuildable retrieval indexes
- `reports/` — current acceptance reports

## Operating rules

1. Papers are represented once by stable `paper_id`; collections are many-to-many views over those papers.
2. Exact PDF bytes are represented once by SHA-256. Source paths and provenance remain recorded.
3. A paper shared by Gao lab, Chen lab, or a future project receives multiple memberships, not duplicate canonical records.
4. Preprints, accepted manuscripts, publisher versions, corrections, and supplements remain separate version observations under the appropriate work identity.
5. Metadata and file identity are authoritative in the catalog. Search databases and exports are derived and rebuildable.
6. New full text is marked `unprocessed` until page-aware extraction is completed and verified.
7. No collection-specific annotation overwrites another collection's annotation or provenance.
8. Historical source paths are retained only as provenance. Canonical PDF bytes are verified regular files under `objects/sha256/`; the old Gao archive PDF tree has been removed after hash-verified migration.
9. The 151 Gao archive PDFs and the separately downloaded Science Immunology publisher PDF are represented by 152 immutable content-addressed objects. The legacy `/srv/literature/pdfs/` folder is no longer used.

## Next growth step

Subsequent Gao, Chen, or other lab collections should be imported as numbered batches through the same manifest, content-addressed object, catalog, collection, extraction, search, and acceptance workflow.
