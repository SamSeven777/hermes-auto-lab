# Spatial mechanism and panel-aware GSEA for focused Xenium treatment studies

## Purpose

Use after hierarchical immune reannotation has produced high-confidence cDC1, macrophage/Kupffer, and strict CD3 T-cell labels. The goal is a descriptive mechanism that uses Xenium's spatial strengths without pretending that cross-sectional positions are migration trajectories or that cells are biological replicates.

## Feasibility triage

### Feasible with native micron coordinates

- cDC1–T proximity at several radii (for example 25/50/100 µm);
- T-state comparison for cells near versus far from cDC1;
- TAM and high-suppressive-TAM neighborhoods around T cells;
- sample- and compartment-specific label-permutation neighborhood enrichment;
- approximate tumour depth from reviewed compartment labels;
- HCC response programs near immune co-neighborhoods;
- targeted, panel-supported ligand–receptor contact evidence;
- compartment-specific animal-level pseudobulk ranking and exploratory preranked GSEA.

### Defer or label explicitly approximate

- direct migration trajectories;
- cells/mm² without validated tissue/compartment polygons;
- a pathology-grade tumour boundary inferred only from nearest cells;
- unscreened ligand–receptor discovery on a targeted panel;
- TCR specificity/clonality and direct cytolytic activity;
- confirmatory treatment or genotype interactions when each condition has one mouse.

## Spatial interaction workflow

1. Run every distance/graph calculation within one sample using `spatial_native` in microns; never concatenate coordinates across mice.
2. Report radius sensitivity rather than choosing one convenient scale. A useful default is 25, 50, and 100 µm.
3. For each strict T cell, calculate nearest cDC1 distance and counts of cDC1 within each radius. Repeat reciprocally for cDC1-to-T.
4. At a predeclared primary radius (often 50 µm), compare continuous T-state scores for cDC1-near versus cDC1-far cells. Always report `N_near` and `N_far`; do not interpret a cell-level p-value as mouse-level evidence.
5. Define high-suppressive TAMs within mouse (for example top quartile of a panel-supported `Gpnmb/Mmp12/Hmox1/Lpl/Axl/Mertk/Tgfb1/Il10` score), then analyze T cells near any TAM and near high-suppressive TAMs separately.
6. For neighborhood enrichment, build the radius graph within sample and compartment, permute labels while preserving coordinates and label counts, and report observed edges, null mean, z-score, and empirical spatial p-value. This tests within-sample spatial structure only.
7. Use a focused label set for permutations (cDC1, strict T, TAM, Kupffer, cDC2/moDC, activated DC) so a huge tumour-cell class does not dominate the null.

## Tumour-depth approximation

When pathology polygons are unavailable, one usable but explicitly approximate metric is distance from each tumour-region cell to the nearest normal-region cell.

- Predeclare bands such as 0–25 µm, 25–75 µm, and >75 µm.
- Within each band, report cDC1/T/TAM numerator and all tumour-cell denominator.
- Also report distance to the nearest HCC-like cell.
- Call this an approximation to compartment depth, not a true boundary or migration trajectory.
- Do not calculate cells/mm² unless validated area geometry exists.

## Targeted ligand–receptor support

A targeted panel usually cannot justify an omnibus interaction screen. Restrict analysis to biologically motivated pairs whose ligand and receptor are both measured, such as:

- `Cd80/Cd86–Cd28`, `Cd40–Cd40lg`, `Icam1–Itgal`;
- `Il12b–Il12rb1/2`, `Cxcl9/Cxcl10–Cxcr3`;
- `Cd274–Pdcd1`, `Tgfb1–Tgfbr1/2`.

Require three layers of evidence:

1. sender-ligand expression;
2. receiver-receptor expression;
3. sender–receiver spatial contact at a predeclared radius.

A contact-support index may summarize these components, but it is not proof of signaling. Check for a concordant receiver program before making a biological claim.

## Tumour-cell response around immune neighborhoods

For HCC-like cells, compare predeclared modules near versus far from:

- cDC1–T co-neighborhoods;
- cDC1 alone;
- strict T alone;
- TAMs;
- high-suppressive TAMs.

Useful HCC modules include type-I IFN, IFNγ/AP, apoptosis/stress, proliferation, hypoxia/glycolysis, and immune evasion. Report group counts and within-mouse mean differences. These are local associations, not causal effects.

## Panel-aware pseudobulk GSEA

1. Aggregate raw counts to one pseudobulk vector per mouse × compartment × target cell type.
2. Require a predeclared minimum cell count on both sides (for example 20 for exploratory work; show 30/50 sensitivity for sparse targets).
3. Convert to CPM and rank genes with a low-expression-moderated effect, e.g. `log2FC × log10(mean CPM + 2)`.
4. Intersect every gene set with the validated panel and require at least five measured members. Exclude unsupported MHC, OXPHOS, phagolysosome, complement, or other sets rather than padding or guessing.
5. Run preranked GSEA with a fixed seed and sufficient gene-set permutations. Report NES, permutation q-value, leading-edge genes, and target-cell N.
6. Gene-set permutation q-values do not create biological replication. With one mouse per condition, all pathway results remain descriptive.
7. Sparse cDC1/T targets may yield high q-values and single-gene leading edges. In that situation, predeclared direct module scores and constituent-gene review remain primary; GSEA supplies directional sensitivity only.
8. Reject pathway claims driven by one leading-edge gene when the direct multi-gene module disagrees.

## Integrative interpretation pattern

Separate physical presence from functional licensing:

- cDC1 localization/proximity;
- cDC1 identity, STING, IFN, maturation, and AP;
- T-cell TCR/costimulation, cytotoxicity, checkpoint, memory, and cycling;
- TAM inflammatory/repair/suppressive programs;
- HCC response in local immune neighborhoods.

A useful descriptive model may be: T cells remain physically present or cycling, but without coordinated TCR/costimulation and `Prf1/Gzmb/Fasl` machinery when nearby cDC1 lacks STING/IFN/AP. State explicitly that Xenium cannot prove priming, antigen specificity, migration, or killing.

## Reconciling a prior report

When a previous PDF or notebook exists:

1. Extract its study design, input dimensions, count provenance, sample mapping, annotation rules, denominators, and conclusions.
2. Use it as historical framing and a source of candidate hypotheses.
3. Do not transplant quantitative claims when the authoritative segmentation, cohort, raw-count provenance, annotation, or denominator has changed.
4. Explicitly list which hypotheses replicate, which are revised, and which are unsupported in the current analysis.
5. State that the current version supersedes conflicting numerical conclusions.

## Final organization

Create a curated final-results directory rather than moving or deleting provenance outputs. A reusable structure is:

- `01_annotation_qc/`
- `02_abundance_localization/`
- `03_functional_programs/`
- `04_spatial_mechanism/`

Include:

- numbered copies of publication/review PNG+PDF figures;
- a figure manifest with source path, curated path, role, format, and SHA-256;
- a table manifest with source path, curated path, role, and SHA-256;
- a compact key-result/effect-size/limitation registry;
- a README with the active cohort, baselines, and exclusions;
- one integrated Markdown report separating observation, descriptive effect, hypothesis, and required validation;
- all original H5AD checkpoints and provenance-bearing outputs retained in versioned source folders.

Before delivery, verify every relative report link resolves, every curated file is nonempty and checksum-matched, figures open, and the report explicitly distinguishes current results from any superseded prior report.
