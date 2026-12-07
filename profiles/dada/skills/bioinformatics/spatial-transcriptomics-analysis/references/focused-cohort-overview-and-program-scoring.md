# Focused-cohort overview and pathway-expression scoring

Use this pattern after a global atlas has stable reviewed labels and treatment-relevant cohorts have been explicitly selected.

## Focused AnnData checkpoints

Create separate, versioned checkpoints for each scientific estimand (for example, early pharmacodynamics and genotype-specific endpoint comparisons), plus an optional combined focused object for overview figures. Preserve:

- raw counts in `layers['counts']`;
- the reviewed global cell-type label;
- sample/genotype/treatment/time metadata;
- native spatial coordinates;
- the global/native UMAP embedding when the purpose is to show where focused cells lie in the established atlas.

Do not silently recompute a new embedding when the stated goal is an overview against the global reference. If the user explicitly requests a focused-only embedding, create a new versioned cohort and recompute an unintegrated PCA/neighbour/UMAP on exactly those samples; store it under a distinct key such as `X_umap_focused_v2` and keep the global embedding intact.

When a sample is declared nonrepresentative or the baseline changes:

1. create a new contrast manifest and output version;
2. subset before HVG/PCA/UMAP and assert the excluded sample contributes zero cells to every active checkpoint;
3. regenerate all dependent UMAP, composition, spatial, pathway-score, pseudobulk, and effect outputs—not just figure labels;
4. reopen each H5AD and verify sample identities and new embedding dimensions;
5. place a prominent `SUPERSEDED` marker in prior output directories/reports instead of deleting provenance.

Reopen every focused H5AD and confirm dimensions, sample identities, layers, embeddings, and coordinates.

## UMAP and spatial overview

Generate complementary views:

1. UMAP colored by reviewed cell type.
2. UMAP colored by sample.
3. One sample-highlight panel per mouse over a common pale-gray focused-cohort reference.
4. One native-coordinate spatial cell-type map per mouse, plus a montage.

Keep cell-type colors identical across UMAP, spatial, and composition figures. Use a high-contrast highlight for every sample, explicitly explain gray-reference versus highlighted points, and do not treat sample localization on UMAP as a treatment effect.

For spatial figures:

- preserve equal x/y aspect;
- for this user's Xenium maps, invert the y axis and hide x/y ticks by default while retaining native micron coordinates in the data/checkpoint;
- place the shared legend outside all data-bearing axes;
- export individual per-sample PNG/PDF maps when a montage becomes crowded;
- visually reopen the montage and representative individual maps to check clipping, legend overlap, spelling, color consistency, and geometry;
- verify y-axis inversion from plotting code or axis state (`ax.yaxis_inverted()`), because a tick-free raster alone cannot establish orientation.

## Two composition denominators

Always provide absolute counts and both normalized views:

- **Cell-type composition per sample:** denominator is all included cells in that sample.
- **Sample contribution per cell type:** denominator is all included cells of that cell type across the focused cohort.

Label both as descriptive. The first is confounded by sampled tumour/normal area and tissue composition; the second is additionally sensitive to core size and total recovered cells. Neither is an animal-level treatment test.

## Separate STING expression from pathway response

Do not use one score to answer both “which cells express STING?” and “which cells respond downstream?”

### Direct STING transcript evidence


- fraction of cells with raw count >0;
- mean normalized/log expression;
- cells contributing to each sample×cell-type summary.

A dot plot can encode positive fraction as size and mean expression as color. Sparse transcript positivity is descriptive, not protein abundance or activation. A conditional knockout may retain detectable transcript if probes do not overlap the deleted exon or if the allele disrupts function without eliminating every transcript.

### STING-core component score


### Downstream IFN-response score

Use a predeclared downstream module supported by the measured panel, for example `Stat1`, `Stat2`, `Irf7`, `Irf9`, `Isg15`, `Ifit1`, `Ifit3`, `Oasl2`, `Ifi44`, `Rsad2`. Intersect at runtime, report the exact present and missing genes in provenance, and never repeat the requested list as if every member were measured (for example, `Rsad2` may be absent even when the rest of the IFN module is present). Keep raw gene-level summaries available.

Provide two heatmaps:

- absolute sample×cell-type mean score, which allows magnitude comparisons but can reflect RNA-content and lineage baselines;
- within-cell-type z score across samples, which answers which sample is relatively high for the same cell type. Never compare z-score color between different rows as absolute pathway activity.

Mark absent sample×cell-type combinations as missing/NA, not zero. Tabulate cell counts and avoid interpreting rows driven by tiny or background-high populations.

## Interpretation boundaries

- Each mouse/core remains the biological replicate; cells only improve within-mouse characterization.
- Whole-core overview scores and fractions are not substitutes for compartment-stratified, sample-level effect estimates.
- Transcript modules do not establish phosphorylation, protein localization, ligand engagement, or causal STING dependence.
- Use overview plots as a visual checkpoint before detailed pseudobulk, state, or spatial-neighborhood analyses.
