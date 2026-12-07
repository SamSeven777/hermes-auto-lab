# Central-library collection, storage, and project-view lessons

Use this reference when promoting a pilot corpus into the lab-wide library, migrating PDFs, or attaching literature to a scientific project.

## Establish scope before promotion

- Inventory the complete supplied collection before treating a pilot subset as the collection. Report separately: source records, canonical works, local PDFs, metadata-only rows, DOI coverage, duplicate hashes, and extraction-ready rows.
- Label pilot IDs and pilot counts as fixtures. Never infer full-corpus size from the retrieval or extraction pilot.
- Search the central catalog by DOI/title and the incoming collection manifest before downloading. A publisher PDF may already represent a paper in a lab collection.

## Separate work identity, file identity, and membership

- One scholarly work gets one stable `paper_id` even when it appears in multiple lab collections or projects.
- Different byte streams for the same work remain separate file/version observations. Exact SHA-256 equality deduplicates file objects; DOI/work identity deduplicates papers.
- A publisher version and a lab-supplied PDF of the same DOI can both be retained under one paper identity, with provenance and preferred-version status.
- A project paper already present in Gao, Chen, or another collection receives an additional project membership; do not copy or re-extract it.

## Canonical storage policy must be explicit

Before migration, ask which policy is canonical: regular files owned by `/srv`, symbolic links to an archive, or another approved store. Do not silently choose symlinks merely because they avoid copying.

For a self-contained `/srv` library:

1. Use content-addressed regular files at `objects/sha256/<prefix>/<sha256>.pdf`.
2. Stage each copy in the destination directory, fsync, check size, `%PDF-`, EOF, and SHA-256, then atomically replace.
3. Treat an existing verified regular object as an idempotent success; reject nonmatching collisions.
4. Preserve historical source paths in provenance, not as active catalog paths.
5. Update catalog files, file observations, extraction-document PDF paths, and search payloads to canonical object paths.
6. Rebuild derived catalog/search/export artifacts without deleting `objects/`, storage manifests, or the library README.
7. Verify the exact object count/hash set and all public retrieval routes before deleting approved source files.
8. Delete only the exact source set the user approved, then prove all canonical paths reopen and no active route depends on the removed location.

Hard links are not possible across filesystems. If source and destination devices differ, use verified copy-then-delete for a move, or explicit symlinks only when the chosen policy permits continued archive dependency.

## Transitional directories

- A flat `pdfs/` folder is transitional once the content-addressed object layer exists.
- Migrate each file into the object store, update active references, verify, then remove the old file and empty directory when explicitly approved.
- Historical reports may retain old paths as provenance, but current catalog/search/evidence routes must resolve through canonical storage.

## Project literature views

- Central library owns paper identity, files, versions, metadata, extraction, and global provenance.
- Projects own questions, inclusion/exclusion, relevance, roles, evidence tables, and analysis implications.
- Represent projects with many-to-many memberships over `paper_id` values. Keep project-specific claims out of canonical bibliographic metadata.
- Put only project-facing manifests, evidence tables, syntheses, and pointers in the scientific project; avoid copied PDF trees.

## Keep the starting library legible

- Treat accepted initial batches as a growing baseline, not a disposable pilot.
- Keep the canonical root focused on `objects/`, `catalog/`, `manifests/`, `collections/`, `search/`, `reports/`, and a README explaining ownership and rebuild boundaries.
- Routine cleanup logs should not become permanent first-class library artifacts unless the user requests them. Preserve migration provenance and acceptance evidence; avoid cluttering the library with maintenance-only reports.

## Acceptance checks

- Inventory and object counts are exact and independently recomputed.
- All objects are the intended type (regular file versus symlink) for the declared policy.
- Catalog/search integrity and foreign keys pass.
- Every current file path reopens with matching bytes and SHA-256.
- Search results expose canonical PDF paths, not removed storage paths.
- Same-work/different-file and multi-collection/project membership tests pass.
- Derived rebuild leaves canonical objects byte-identical.
- Source deletion happens only after copy verification and exact path approval.
