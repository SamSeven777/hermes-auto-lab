# Cohort-specific immune / parenchymal ratio and occupied-area density

Use when a PI asks to compare immune populations across a new, explicit set of samples, often after an earlier focused cohort was frozen.

## 1. Treat a new cohort display as additive

- Do not silently re-enable or overwrite a prior focused cohort.
- A user may request several valid cohort displays in parallel (for example a time course and a genotype/treatment endpoint overview). Do not average the cohorts or substitute an earlier baseline.

## 2. Make the numerator definition explicit

The same biological word can refer to different operational populations. Examples:

- **all reviewed T cells:** `celltype_reviewed == T_cell_like`;
- **strict CD8 T-like:** reviewed T-cell label + at least two raw-count CD3 genes + `Cd8a` or `Cd8b1`;
- **conservative cDC1-like:** reviewed cDC1-like label + `Xcr1` + `Clec9a` + DC backbone (`Irf8` or `Flt3`) + negative macrophage evidence;
- **conservative NK-like:** reviewed T-cell-like label + NK receptor/cytotoxic evidence + low CD3 evidence.

If the PI corrects the numerator (for example, "all T cells, not strict T"), write a new versioned output rather than changing the old table/figure. State that numerator-specific results should not be compared as if they were the same population.

## 3. Use lineage-matched denominators

For sample-compartment displays, calculate both numerator and denominator counts and label every bar `numerator/denominator`.

- normal region: immune cells per 1,000 hepatocyte-like cells;
- tumour region: immune cells per 1,000 HCC-tumour-like cells.

Exclude boundary/mixed and unassigned cells from these denominators, tabulate them separately, and mark a zero denominator as **not estimable (NE)**, never a zero rate.

## 4. Area density without pathology polygons

If validated pathology/compartment polygons are unavailable, do not call the result tissue area or exact anatomical density. A defensible fallback is **sampled occupied-compartment area**:

1. use native coordinates in microns and run each sample independently;
2. bin cells in a fixed grid (e.g. 50×50 µm);
3. sum unique grid-square areas containing at least one cell assigned to the compartment;
4. report immune cells / occupied area in cells/mm²;
5. repeat at finer and coarser grids (e.g. 25, 50, 100 µm) and retain the sensitivity table.

This density is sensitive to cell recovery, segmentation, grid resolution, and compartment assignment. Report it as sampled occupied-area density, not as physical cell density in a pathology-defined region.

## 5. Figure QA and delivery

- Make separate normal/hepatocyte and tumour/HCC panels.
- Label the primary grid side and area units (`mm²`).
- Print `N` and grid-estimated area for density bars, and numerator/denominator for lineage-normalized bars.
- Use independent y-scales only when necessary, and state that cross-panel bar heights are not directly comparable.
- Verify output table arithmetic, NE logic, PNG signatures, and visual legibility before reporting.

## Interpretation boundary

With one mouse per condition, report per-mouse descriptive values only. A ratio/density shift cannot establish recruitment, migration, killing, treatment effect, genotype interaction, or organism-level abundance.