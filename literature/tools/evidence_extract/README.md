# evidence-extract pilot

Bounded, page-aware PyMuPDF extraction for the accepted 20-record literature pilot. It reads source PDFs without modifying them, writes rebuildable page/block JSON, and migrates only a copied candidate catalog. OCR and malformed-font recovery are explicit blocked/review states when their mature backends are unavailable.

## Reproducible environment

The repository pins `uv 0.8.14` under `.bootstrap/` and dependencies in `uv.lock` (`PyMuPDF==1.26.3`). Recreate/import-check without system installation:

```bash
cd /srv/literature/tools/evidence_extract
UV_LINK_MODE=copy ./.bootstrap/uv sync --locked
.venv/bin/python -c 'import fitz, evidence_extract; print(fitz.version[0], evidence_extract.__version__)'
```

## CLI

```bash
./evidence-extract validate --manifest /srv/literature/pilots/pilot_v1/verified_manifest.jsonl
./evidence-extract run --db /srv/literature/pilots/extraction_v1/library_extraction_pilot.db --manifest /srv/literature/pilots/pilot_v1/verified_manifest.jsonl --out-root /srv/literature/pilots/extraction_v1 --pilot-id extracted
./evidence-extract show --out-root /srv/literature/pilots/extraction_v1 --pilot-id extracted --page 1
./evidence-extract audit --db /srv/literature/pilots/extraction_v1/library_extraction_pilot.db --out-root /srv/literature/pilots/extraction_v1
```

## Tests and acceptance

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tests/run_extraction_acceptance.py
```

The acceptance runner snapshots all 18 source PDFs and the accepted baseline DB before/after, copies the DB to the candidate path, runs extraction twice, independently reopens SQLite, reconciles PDF/page counts, verifies output hashes/FKs, and computes the report success flag from observed checks.
