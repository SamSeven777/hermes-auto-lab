# Publication stacked annotation–signaling maps

## Use when

A user asks to show pathway/signaling hotspots together with annotated spatial cell-type context for Xenium or similar imaging-based spatial transcriptomics.

## Scientific boundaries

- Keep the computation and the publication rendering separate. First freeze the grid-score table, cell-type grid annotation, color-scale registry, and cohort/sample list. A later publication-layout revision must be explicitly `render-only` and must not recompute scores, labels, hotspots, or statistics.
- A dominant-cell-type grid is **context**, not expression attribution. A signal hotspot in an HCC-dominant grid does not prove HCC cells express the module; a grid can contain multiple cell types.
- Grid hotspot composition/enrichment is descriptive spatial context. It does not prove cell contact, ligand–receptor signaling, recruitment, migration, cellular source, or causality.
- Use within-sample, module-specific signal scales. State prominently that colors are comparable within a module only.

## Recommended input contract

1. Native-coordinate module grid scores, with columns: sample, grid_x/grid_y, x/y micron centers, module, local mean score, number of cells.
2. A sample-specific dominant major-cell-type annotation for the exact same grid bins.
3. A panel-coverage registry for every module and a fixed per-module visual scale.
4. An explicit mapping from detailed labels to major categories. Preserve the detailed label table separately.

## Major-category map

Aggregate reviewed labels only for visual context, for example: HCC tumour, hepatocyte, vascular, fibroblast/ECM, myeloid, reviewed cDC1-like, reviewed T-cell-like, other immune, other epithelial/ambiguous. Assign each grid to the most frequent category among cells in the grid; do not call it a tissue segmentation mask.

Use color-vision-aware categorical colors. Avoid two similar blue/green hues for rare categories. Include a bordered white legend swatch for `outside tissue / unoccupied bin`.

## Paired publication layout

For four modules, pair each major-cell-type map directly above its corresponding signal map. A robust compact layout is two columns by two vertical pairs:

- annotation IFN | annotation STING
- signal IFN | signal STING
- annotation chemokine | annotation cytotoxicity
- signal chemokine | signal cytotoxicity

Every panel should preserve equal aspect, native coordinates, inverted y-axis, hidden ticks, and a physical scale bar. Use the same tissue frame/limits for paired annotation and signal panels.

## Export QA loop

1. Render from frozen tables into a new versioned figure directory.
2. Export PNG and vector PDF.
3. Visually inspect at least one map from each cohort and any dense/large sample.
4. Treat the following as release blockers: right/bottom clipping; legend/footer over data panels; colorbar overlap; missing scale bars; ambiguous white space; incomplete last module/panel; unreadable rare-category colors.
5. If layout fails, create a new render-only version rather than overwriting the prior render. Reserve a dedicated bottom margin for legend and footer with explicit `subplots_adjust(bottom=...)`; do not rely on a negative legend anchor together with tight/constrained layout.
6. Recheck that all sample PNGs and PDFs are nonempty, map panels are complete, and the render provenance declares `no_values_recomputed: true`.

## Example conservative wording

> The stacked maps show local transcriptional-score distribution in the context of dominant major-cell-type grid locations. They support spatial context and hypothesis generation, but do not assign the score to the dominant category, demonstrate direct cell–cell signaling, or establish causal treatment effects.
