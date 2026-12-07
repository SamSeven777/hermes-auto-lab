# Cell-identity UMAPs and macrophage polarity in a focused Xenium cohort

## Scope correction

When a user requests identity gene/module UMAPs after discussing macrophage polarity, do not assume the UMAP request is macrophage-only. Separate the deliverables:

1. **Macrophage polarity bars:** only predeclared macrophage-like annotations.
2. **Cell-identity UMAPs:** all reviewed annotation classes.

## M1/M2-like program workflow

- Define panel-aware M1-like and M2-like marker sets before scoring; export requested/present/missing genes.
- Use normalized expression for scores and retain raw counts unchanged.
- Standardize M1-like and M2-like scores within the macrophage-like candidate set, then define an explicit signed polarity index, e.g. `z(M1) - z(M2)`.
- Predeclare thresholds, e.g. `>=0.5` M1-like, `<=-0.5` M2-like, otherwise mixed/intermediate.
- Summarize counts and fractions by mouse × tumour/normal compartment; optionally retain TAM-like versus Kupffer-like strata in a companion table.
- Add `N` above each stacked bar. A missing compartment is NA, not an all-zero phenotype.
- State that M1/M2 is an oversimplified program axis and not a validated discrete state or lineage annotation.

## Full annotation identity UMAP workflow

Use the same approved focused UMAP coordinates for every gene and module panel. Create:

- one grid of multi-gene identity modules spanning every reviewed class;
- epithelial/tumour constituent-gene grid;
- stromal/vascular constituent-gene grid;
- immune constituent-gene grid;
- optional M1-like and M2-like program panels.

For this user's requested presentation, use a `Reds` colormap, plot low/zero values first so high-expression cells remain visible, hide UMAP ticks, and export PNG+PDF. Keep labels such as `background_high` or `ambiguous` explicit.

## Verification

- Assert active cohort membership before plotting.
- Check module coverage and reject empty modules.
- Reopen any scored H5AD checkpoint.
- Open every montage and verify titles, color bars, unused axes, label clipping, and that all panels share the same embedding.
- Keep cell-identity evidence separate from treatment-effect inference.
