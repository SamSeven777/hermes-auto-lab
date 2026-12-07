# Publication report and figure revision from frozen spatial-analysis outputs

Use this when an analysis is already biologically frozen but the integrated report and figures need publication-level revision.

## Scope boundary

- Freeze and record the active cohort, segmentation, annotation, score definitions, statistical tables, and effect estimates before replotting.
- State explicitly whether the task is **replot-only** or includes reanalysis. Do not silently recompute effects while changing aesthetics.
- Preserve the prior report/figure directory; write a new versioned report, figure root, renderer, manifest, and handoff.

## Audit before rendering

Review every embedded figure, preferably in a numbered contact sheet, for:

- point visibility at final size;
- categorical-color consistency and color-vision separation;
- title/subtitle collision;
- clipped axis labels;
- legends overlapping data;
- zero versus NA ambiguity;
- annotation contrast on dark heatmap cells;
- excessive label density, rotation, or whitespace;
- visible sample/cell counts and the correct inference boundary.

A contact sheet is an audit aid only. Inspect release-blocking figures individually because thumbnail padding can mimic whitespace and long audit labels can be clipped without affecting source figures.

## Publication rendering defaults

- Use a fixed palette registry for cell type, sample, condition, and tumour/normal compartment across every figure.
- Use 9–13 pt typography at final output size, 400-dpi PNG, and vector PDF with embedded TrueType text.
- Enlarge UMAP/spatial points enough to survive reduction; rasterize point layers but retain vector text.
- Put long legends in a dedicated non-data axes/panel. A nominal `bbox_to_anchor` outside the main axes can still visually overlap data after tight/constrained layout. Verify the exported raster, not just the plotting code. For many labels, a single-column legend in a clearly shaded/separated panel is safer than a wide multi-column legend.
- Use short left-aligned titles and place methodological context on a separate subtitle line with reserved vertical space.
- For signed effects, use a symmetric diverging scale centered at zero. Render missing values in a distinct neutral grey and label `NA` when feasible.
- Choose heatmap annotation color from cell luminance so text switches between dark and white automatically.
- Put legends and colorbars outside data-bearing regions; shorten long colorbar labels and define formulas in subtitles/captions.
- For Xenium spatial panels, preserve equal aspect, invert y, hide coordinate ticks, and visually verify orientation.

## Statistical communication

- Put the biological replicate boundary near the figures, not only in Methods.
- If every condition has one mouse, state that animal-level CI and confirmatory p-values are not estimable.
- Distinguish direct observations, within-sample permutation structure, descriptive cross-mouse contrasts, and biological hypotheses in the report.
- Do not present gene-set permutation q-values as animal-level evidence.

## Verification loop

1. Run the renderer in the production environment.
2. Require scheduler `COMPLETED` and `ExitCode=0:0` before artifact checks.
3. Verify expected PNG/PDF counts, decode all PNGs, require non-empty PDFs, and generate SHA-256 manifests.
4. Build a contact sheet and visually audit all figures.
5. Inspect any flagged figures individually; patch and rerun until no release blocker remains.
6. Recheck report-relative links and selected headline numbers against their source tables.
7. Record the final successful run—not an earlier superseded render—in the report, handoff, and project state.

## Common pitfalls

- A plotting command that places a legend “outside” can still overlap the data after export; use a dedicated legend axes and verify pixels.
- Title and subtitle both near `y=1` will collide; reserve separate vertical lines.
- White heatmap cells are ambiguous unless NA has a separate color.
- Fixed black annotations fail on saturated cells; calculate luminance-based text color.
- Repeatedly rerendering after visual QA can leave stale job IDs or manifests in the report; update provenance only after the final accepted render.
