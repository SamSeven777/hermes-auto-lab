# Treatment-cohort compartments and effect design

Use this reference when moving from a global Xenium atlas to treatment-focused HCC analysis.

## Separate atlas construction from treatment inference

- Build a joint, same-panel atlas from all QC-passed samples to obtain a shared broad cell-type vocabulary.
- Restrict treatment analyses to coherent treatment-relevant cohorts. Healthy baselines, unmatched conditional knockouts, no-tumour specimens, and unrelated time points remain reference context—not pooled treatment controls.
- Record the authoritative segmentation/input version. Technical integrity of a resegmented dataset does not establish biological suitability; if boundary review or paired QC indicates over-segmentation, preserve it as a technical artifact and continue with the user-designated primary segmentation. Never silently switch inputs.

## Cohort decomposition

For an early pharmacodynamic sequence, include a pre-treatment/time-matched reference plus D1/D5 post-treatment samples. If each time point is one mouse, present effect sizes and trajectories descriptively; do not manufacture replication from cells.


## Tumour/normal compartment assignment

When pathology labels are absent but broad malignant-hepatocyte and normal-hepatocyte labels are reviewable:

1. Use reviewed HCC/tumour-like cells as tumour anchors and reviewed hepatocyte-like cells as normal anchors.
2. Compute a local tumour-anchor fraction per cell in native micron coordinates using a predeclared nearest-anchor rule (for example, 30 nearest anchors).
3. Predeclare conservative classes (example: tumour ≥0.70, normal ≤0.30, intermediate = boundary/mixed) and a maximum kth-anchor distance for unassigned cells.
4. Keep direct HCC/hepatocyte anchors in their reviewed compartment.
5. Use localization only for tissue-compartment assignment, never to infer immune subtype when the assay cannot support that.
6. Export per-sample spatial maps and anchor-fraction diagnostics. Confirm coherent territories and thin mixed interfaces before effect analysis.
7. Treat an all-normal or all-tumour sample as an observed result requiring tissue review—not automatically as a classifier failure or therapeutic effect. If a sample has zero HCC anchors, say so explicitly.
8. Exclude boundary/unassigned cells from primary compartment contrasts but retain them for sensitivity analyses.

## Immune-state analyses within compartments

- Use reviewed marker-supported immune labels and keep `background_high`/`ambiguous` categories separate.
- Exclude `Liver_background_high_ambiguous` from primary immune-subtype comparisons unless a documented rescue rule is met.
- Analyze cDC1-like cells with cGAS–STING, type-I IFN, NF-κB, and antigen-presentation modules, reporting panel coverage.
- Analyze T-cell state with marker-supported programs (cytotoxicity, TCF7/IL7R-like state, activation/exhaustion, Treg-like evidence) rather than forcing CD4/CD8/Treg subtype labels when the panel/cluster evidence is mixed.
- Quantify tumour/liver background programs without subtracting raw counts blindly.

## Statistical boundaries

- Mouse is the biological replicate; compartments and cells are nested observations.
- With one mouse per condition/time point, do not report confirmatory p-values/FDR for treatment effects. Use sample-level composition, pseudobulk log-fold change, module-score summaries, and clearly labeled descriptive uncertainty/sensitivity analyses.
- Do not treat different tumour/normal areas or cell counts as extra replicates.
- Tabulate target-cell counts for every mouse×compartment. Recompute summaries after requiring minimum target-cell counts (for example ≥50 and ≥100). If an estimate reverses or disappears, label it unstable and keep it out of mechanistic claims.
- For one-mouse pseudobulk contrasts, extreme gene log2FCs often reflect sparse/zero expression plus a pseudocount. Preserve the table but use curated module-gene concordance and prevalence checks as the primary interpretation layer.

## Implementation and plotting pitfalls

- Heatmap reshaping keys must uniquely identify every row. When tumour and normal compartments share the same cell type/module names, include `compartment` in the row key (or in the column key) before `pivot`; otherwise pandas raises duplicate-index errors after the numerical analysis has completed.
- Write quantitative tables before figures into staging, but do not promote them if the figure/reproducibility gate fails. Retry from clean job-specific staging after fixing the presentation bug.
- A background monitor printing `VERIFIED` does not override `sacct=FAILED`. Success requires the scheduler state, current job logs, job-specific outputs, and reopened artifacts to agree; stale final paths can otherwise create false positives.

## Review gate

Before D1/D5 or WT/KO treatment calculations, obtain approval for the compartment maps, especially samples with extreme tumour/normal balance. Record the approval and input decision in the project manifest/report.
