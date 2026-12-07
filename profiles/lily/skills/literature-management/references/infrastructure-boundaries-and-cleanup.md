# Infrastructure boundaries and safe cleanup

Use this checklist when global literature work temporarily intersects a scientific project workspace or when obsolete `/srv/literature/` artifacts are removed.

## Identifier vocabulary

- `paper_id`, DOI, PMID: scholarly identity.
- Pilot IDs such as `P01`: rows/fixtures in a literature pilot manifest. Multiple pilot IDs may represent different files or versions of one paper.
- Query IDs such as `Q039`: retrieval/evidence evaluation fixtures.
- Project sample/cohort IDs: separate scientific namespaces; never infer equivalence from similar labels.

## Ownership classification

| Class | Examples | Default action |
|---|---|---|
| Canonical | verified metadata, immutable PDF, file hash, provenance, annotations | preserve |
| Active derived | accepted DB/report, current extraction outputs, active source tree | preserve and verify |
| Project view | collection manifest, project roles, BibTeX/CSV export | keep separate from central ownership |
| Superseded/failed | broken pointer, placeholder review, failed candidate backup after acceptance | delete only with explicit scope |
| Cache | `__pycache__`, rebuildable temporary output | delete after tests |
| Unresolved | artifact with uncertain provenance or consumers | stop and clarify |

A handoff's physical folder does not determine ownership. If a lab-wide literature handoff is temporarily placed in a project inbox, state both the canonical owner (`/srv/literature/`) and that the inbox placement is temporary/non-project.

## Deletion sequence

1. Enumerate exact paths and inspect references to them.
2. Identify active workers and exclude their roots.
3. Obtain approval for a concrete path set, not a category label alone.
4. Patch dangling registry/handoff references.
5. Delete only approved paths.
6. Run relevant tests with bytecode suppression where possible.
7. Delete regenerated caches last.
8. Verify deleted paths are absent and protected paths are non-empty, parseable, and hash-stable.
9. Record a concise global-infrastructure cleanup milestone.

## Common pitfalls

- Treating `P01`/`Q039` as scientific sample or biological-question IDs.
- Calling central-library engineering part of a consumer scientific project because its handoff was stored there.
- Deleting a report's referenced exports while retaining a report that claims they exist.
- Removing an obsolete artifact but leaving registry or handoff pointers to it.
- Running tests after cache cleanup and then claiming no caches remain.
