---
name: scientific-figure-qa
description: "Use for scientific figure generation and QA."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [scientific-figures, visualization, qa, provenance, png, pdf, semantic-validation]
    related_skills: [systematic-debugging, requesting-code-review, scientific-manuscript-review]
---

# Scientific Figure QA

## When to use

Use when producing, correcting, or reviewing scientific figures, figure panels, plots, annotations, legends, or PNG/PDF presentation packages—especially when a user requires source-table traceability, semantic panel mapping, full-canvas review, frozen hashes, or candidate-only lifecycle handling.

## Core rule

**Technical success, semantic correctness, and visual legibility are separate gates.** A successful render, a passing checksum manifest, or a plausible-looking image is not sufficient by itself.

For computational scientific successors, separate **package readiness** from **scientific execution**. Static compilation, workflow manifests, and a prepared scheduler script are not evidence of a completed analysis. If the target scheduler, frozen environment, or immutable input mount is unavailable, create the additive package and handoff, but explicitly mark job IDs, cluster counts, result hashes, and visual QA as pending; never synthesize them from a predecessor or from expected output.

## Workflow

1. **Freeze scope and lifecycle first.** Identify immutable inputs, predecessor/successor versions, owner, next owner, and whether the artifact is candidate, accepted, failed, or released. Never overwrite a failed predecessor merely to make the registry look clean.
2. **Write the semantic contract before rendering.** For every panel, record the source object/layer, intended title, category field, point-cloud source, and source table. Define the panel order explicitly. For shared embeddings, assert that every panel uses the same coordinates and cell count.
3. **Render with presentation-safe defaults.** Reserve legend space outside data axes; use human-readable display labels while retaining full machine labels in TSV; keep unresolved/NA categories explicit; use CVD-aware colors; reduce point size and alpha for dense clouds; rasterize large scatter layers; avoid contours unless explicitly required; label UMAP axes or provide an explicit axis-free caption.
4. **Make dotplot encodings mathematically explicit.** Use one exact color formula and make the colorbar label consistent with it. Define a numeric size legend whose example areas use the exact same area mapping as the data points. Put source-table paths and measured/requested gene coverage in the caption.
5. **Run technical QA.** Reopen tables and checkpoints; verify exact sample IDs and counts; verify source-table manifest links; check PNG dimensions, PDF page count/page size, manifest row counts, and every listed SHA-256. Confirm scheduler job state, elapsed time, exit code, and no-mail policy when applicable.
6. **Run semantic QA independently of visual QA.** Inspect source code/data contracts and verify panel order, layer mapping, observed-only legend membership, point-cloud cardinality, unresolved retention, and machine-label preservation. Do not infer semantics from filenames.
7. **Run fresh visual QA on every final image.** Review all PNGs and PDFs, not just a contact sheet. Check clipping, panel separation, legend placement, readable labels, point visibility, captions, color/size legends, and compactness. For wide dotplots or dense legends, inspect the standalone image at native resolution and make left/middle/right crops; a contact sheet or dimension check can pass while the individual panel still contains legend/text collisions. For multi-gene feature panels, render standalone gene panels first and retain a combined layout only if both forms pass. If a visual tool may cache by basename, copy to uniquely named render paths before review.
8. **Resolve disagreements explicitly.** If visual review conflicts with source code or PDF text, generate a fresh uniquely named render, inspect PDF text/bounding boxes and raster dimensions, and record the discrepancy. Do not silently claim pass based on only one channel.
9. **Freeze and hand off conservatively.** Recompute hashes after the final render, update report/handoff/registry as candidate only, preserve failed predecessors, state exact job/path/hash evidence, and never claim acceptance unless the designated owner has independently accepted it.

## Single-cell embedding and annotation gate

For sc/snRNA-seq figures, **an embedding is not a clustering result and a per-cell module winner is not an annotation**. Before accepting an annotated UMAP:

1. Require an explicit graph-clustering contract (neighbors, Leiden/Louvain grid, fixed seeds, cluster sizes, stability/selection rule). If no stable resolution passes, report that the data do not support a stable cluster solution rather than forcing one for appearance.
2. Annotate clusters—not individual cells—using ranked markers, detection prevalence, pseudobulk/cluster means, counterevidence, and an unresolved fallback. Every final label must map one-to-one to a selected cluster and a frozen evidence rule.
3. Treat UMAP, Leiden, marker evidence, QC, and sample/genotype composition as separate panels/gates. UMAP visual separation is not independent validation because it derives from the same neighbor graph.
4. Respect the experimental sort/gate as the primary cohort universe. Unexpected lineage RNA may justify a descriptive `*-like RNA program` and an ambient/doublet/sort-purity/sample-map audit, but must not silently override the registered sort or be called contamination without adequate evidence.
5. Do not universalize QC cutoffs. A specimen-specific high mitochondrial fraction may be an intrinsic limitation rather than an exclusion or lineage label. Freeze the PI/QC contract first; apply thresholds as declared sensitivity cohorts unless exclusion is explicitly authorized.
6. Expose perfect confounding: with one pooled library per genotype, genotype and library are inseparable and cells are not replicates. A sample-colored UMAP and cluster-by-sample table are mandatory; integration cannot repair the inferential design.
7. Prefer native plotting APIs such as `sc.pl.umap` for standard single panels. If custom Matplotlib/GridSpec is used, add a semantic regression assertion for panel order/layer/cardinality and inspect pixels; successful code and correct coordinates do not prevent swapped, blank, clipped, or overlapping panels.
8. After repeated cosmetic render failures or a user reports “no reasonable clusters,” stop rerendering. Return to analysis architecture and test whether clustering/marker/QC gates ever existed.

See `references/single-cell-cluster-annotation-contract.md` for the reusable acceptance checklist and failure triage.

## Required evidence bundle

- Semantic panel contract and source-table manifest
- Technical validation JSON/report
- Fresh visual QA record for every PNG and PDF
- Output SHA-256 manifest and run-record hash
- Exact scheduler evidence
- Report and handoff naming the next owner and decision boundary
- Registry/current-file update preserving predecessor state

## Pitfalls

- **Same basename during visual review:** may expose a stale predecessor; use unique render copies.
- **Legend attached to a data axis:** long labels can intrude into neighboring panels; use dedicated legend axes/columns.
- **Long rotated colorbar title between two legends:** can collide with size-legend symbols even when canvas geometry and contact-sheet QA pass; move semantics to a horizontal heading or footer and inspect native-resolution right-side crops.
- **Human labels replacing machine labels:** display labels belong in figures; TSVs must retain full machine labels.
- **Repeated or contradictory color formulas:** define the formula once in the caption and use a matching colorbar description.
- **Unresolved categories omitted from legends or tables:** observed-only legends may omit zero-count categories, but unresolved observed categories and full machine labels must remain traceable.
- **Visual reviewer and source contract disagree:** do not guess; reproduce, inspect, and document the unresolved discrepancy.

## Support files

- `references/figure-qa-checklist.md` — compact reusable checklist and evidence schema.
- `references/single-cell-cluster-annotation-contract.md` — cluster-first acceptance checklist and failure triage.
- `references/native-resolution-dotplot-layout-qa.md` — standalone/native-crop QA for wide dotplots, feature panels, bubble geometry, colorbars, and size legends.
