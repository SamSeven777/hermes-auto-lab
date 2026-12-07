# Project core-paper designation

Use this workflow when the PI says one or more papers are **core papers** for a scientific project.

## Meaning

“Core” is project priority, not a bibliographic publication type and not necessarily a catalog role. Preserve canonical paper identity and PDFs centrally; represent the designation in the project’s many-to-many literature view.

## Workflow

1. Resolve project governance and confirm it is active before writing.
2. Verify each work by DOI and authoritative metadata (PubMed/PMC, Crossref, publisher); capture PMID/PMCID when available.
3. Confirm one canonical `paper_id` per work and validate every referenced PDF by current path, byte count, PDF magic/EOF, and SHA-256.
4. Add the project to the central catalog if absent, then add each paper to `paper_projects` using scientific roles such as `mechanistic` or `translational`.
5. Record **core priority** separately in membership notes and the project registry/index. Do not invent a `core` role if the role vocabulary does not contain it.
6. Export a one-row-per-paper project view (JSONL/CSV/BibTeX) into the project literature area. Include a compact registry and human-readable paper cards with DOI/PMID, methods, findings, limitations, accessions, relevance, source URLs, and verification date.
7. Rebuild the derived search database from the updated canonical catalog. Verify catalog and search integrity, foreign keys, exact project paper/role counts, deduplication, and DOI retrieval.
8. Preserve frozen evidence packages. A new PI priority designation is additive unless the PI explicitly requests a versioned evidence-package revision.
9. Register the project artifact, append the PI decision and project status, create the standard Lily handoff, and append the milestone to shared project state.
10. Before reporting success, reopen every claimed artifact, verify the checksum manifest, and distinguish task-focused verification from any broader test-suite result.

## Recommended project artifact set

- `README.md` — scope, central-library pointer, and no-PDF-copy rule.
- `CORE_PAPERS.md` — full paper records and interpretation boundaries.
- `core_papers_vN.tsv` — compact priority registry.
- `canonical_project_view_vN.{jsonl,csv,bib}` — deterministic central-catalog exports.
- authoritative metadata snapshot(s).
- `validation_vN.json` and `checksums.sha256`.

## Pitfalls

- A paper cited in reports is not the same as formal central-catalog project membership; check both.
- A central-library record is not automatically a scientific-project record.
- Do not duplicate canonical PDFs inside the project.
- Do not overwrite an accepted evidence bundle merely to add project priority.
- Keep model/system boundaries explicit: a mouse or in-vitro core paper can guide interpretation without becoming an observed project result.
