# Runyu Lab `libraryctl` pilot

A dependency-free Python 3.12 CLI backed by SQLite. The pilot stores canonical paper identities, source observations, immutable file hashes and paths, validation issues, and project memberships. It does not copy or modify source PDFs.

## Commands

```bash
./libraryctl init --db /path/to/catalog.db
./libraryctl validate-manifest /path/to/manifest.jsonl
./libraryctl ingest --db /path/to/catalog.db /path/to/manifest.jsonl --dry-run
./libraryctl ingest --db /path/to/catalog.db /path/to/manifest.jsonl
./libraryctl paper show --db /path/to/catalog.db 'paper:doi:10.1126/sciimmunol.adj3945'
./libraryctl project add --db /path/to/catalog.db project_id paper_id --role mechanistic
./libraryctl project export --db /path/to/catalog.db project_id --format csv --out /path/to/export.csv
./libraryctl project export --db /path/to/catalog.db project_id --format bibtex --out /path/to/export.bib
./libraryctl project export --db /path/to/catalog.db project_id --format jsonl --out /path/to/export.jsonl
./libraryctl audit --db /path/to/catalog.db
```

All command output is JSON. Validation reads each referenced PDF and checks size, `%PDF-` magic, and SHA-256. Ingest validates before opening a write transaction, is keyed by the manifest SHA-256, and returns `idempotent_noop: true` on a repeated completed ingest.

Project exports contain one record per canonical paper, even when a paper has multiple project roles. Roles are sorted lexicographically for deterministic output. JSONL stores them in `project.roles` and preserves the complete role membership rows in `project.memberships`. CSV stores the same arrays in `roles_json` and `memberships_json`. BibTeX emits one entry per paper and stores the semicolon-delimited role list in `project_roles`.

## Tests

```bash
cd /srv/literature/tools/libraryctl
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Schema decisions kept neutral

Each manifest row becomes a `paper_versions` source observation. The catalog does not infer publisher/repository version semantics absent an explicit manifest field. Metadata-only rows have a version observation but no file. P06 retains the publisher DOI as canonical and records its explicit legacy preprint DOI as a noncanonical conflict identifier. Controlled project roles come from `/srv/literature/schema/project_roles.yaml`.
