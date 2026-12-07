# Focused-cohort revision and supersession pattern

Use this when a stakeholder changes which specimens are biologically representative after focused analysis has already been generated.

## Core rule

Technical validity does not make a specimen representative for a biological contrast. If the PI designates a sample as nonrepresentative because of model time, disease severity, or extreme tumour/normal coverage, do not average it into the baseline merely to increase nominal `n`.

## Revision procedure

1. Freeze a new versioned active-cohort/contrast manifest stating included samples, excluded samples, representative baseline, reason, and effective date.
2. Exclude rejected samples from **every focused derivative**: focused H5ADs, PCA/neighbors/UMAP, sample-highlight panels, composition tables, spatial montages, module summaries, pseudobulk, and treatment contrasts.
3. Preserve the global annotation atlas unless the annotation vocabulary itself changed.
4. If the stakeholder explicitly asks for a focused embedding, recompute PCA/neighbors/UMAP on the revised focused cohort and store it under a new explicit key such as `X_umap_focused_vN`; never relabel a subset of the old embedding as recalculated.
5. Regenerate both composition denominators and absolute counts. Verify excluded sample IDs are absent by reopening every focused H5AD and inspecting manifests/tables.
6. Recalculate pathway scores and effect tables from the revised cohort. If treatment removes a compartment, keep that contrast `not_estimable` rather than encoding zero expression.
7. Remove old focused outputs only after explicit stakeholder direction. Otherwise retain them with prominent `SUPERSEDED` markers and replacement paths.
8. Verify Slurm state, success markers, H5AD reopening, hashes after copy, and figure rendering.

## Spatial review convention

For Xenium tissue maps, preserve native micron coordinates and equal aspect. When image-style orientation is requested, call `invert_yaxis()` and hide x/y ticks and labels. Put the legend outside all data axes and generate individual per-sample PNG/PDF maps if a montage becomes crowded.

## Generalized lesson

When a PI changes representative baselines or excludes technically valid but biologically unsuitable specimens, regenerate every dependent focused artifact from a new cohort manifest rather than changing labels in an existing table. Keep the prior version superseded unless deletion is explicitly authorized.
