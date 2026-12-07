# Macrophage polarity and annotation rescue under liver/tumour background

## Trigger

Use when explicit TAM/Kupffer counts look implausibly low in Xenium liver/HCC data, especially when broad immune clusters carry hepatocyte/tumour transcripts.

## Diagnostic sequence

1. **Audit the denominator first.** Report current TAM/Kupffer N and fraction by mouse × tumour/normal compartment. A sample may be adequate in tumour but nearly empty in normal.
2. **Probe raw multi-gene evidence across every current label**, not only immune labels. Count detected pan-macrophage genes (e.g. `Ptprc`, `Csf1r`, `Adgre1`, `Cd68`, `Aif1`, `Fcgr1`, `Mertk`, `Ms4a7`; use only measured panel genes) at ≥2 and ≥3 thresholds.
3. Cross-tab candidates by reviewed cell type, global cluster, sample, and compartment. Plot current TAM/Kupffer versus marker-supported candidates on the shared UMAP and native spatial map.
4. Inspect per-gene prevalence within suspicious labels. Coherent `Csf1r`/`Adgre1`/`Cd68`/`Mertk`/`Aif1` support inside a liver-background-high cluster is stronger rescue evidence than isolated low-level signal in hepatocytes/stroma.
5. Separate causes:
   - true low abundance;
   - denominator omission (e.g. monocyte-like cells excluded from macrophage bars);
   - cluster-level leakage caused by tumour/liver background;
   - permissive marker-gate false positives from ambient/mixed-cell signal.

## Conservative rescue rules

Do not automatically relabel every ≥2-marker candidate. Prefer:

- ≥3 pan-macrophage genes;
- coherent support from `Csf1r`, `Adgre1`, `Cd68`, `Mertk`, `Aif1`;
- macrophage score exceeding competing HCC/hepatocyte programs;
- cDC1 protection with `Xcr1`, `Clec9a`, `Flt3`, `Ciita`;
- monocyte/TAM/Kupffer refinement with `Ccr1/Ccr2`, `Gpnmb/Mmp12/Hmox1`, and `Cd5l/Cd163/Folr2/Siglec1` respectively;
- ambiguous status for weak hepatocyte/stromal candidates.

Normal-liver Kupffer cells may be spatially dispersed; diffuse localization is not by itself contamination. Spatial position is diagnostic context, not subtype evidence.

## M1/M2-like summaries

Treat M1/M2 as continuous programs, never discrete validated macrophage phenotypes.

- Intersect requested genes with the panel and report coverage.
- Standardize M1-like and M2-like scores over the macrophage-like analysis population.
- A useful descriptive index is `z(M1) - z(M2)` with predeclared thresholds (e.g. ≥0.5 M1-like, ≤−0.5 M2-like, otherwise mixed/intermediate).
- Plot tumour and normal compartments separately, label N above every bar, show absent compartments as NA, and flag low-N strata.
- Recalculate after any macrophage rescue and include ≥2/≥3-marker sensitivity results.

## Iterative cohort corrections

When the PI changes representative baseline samples:

1. Version the active cohort/contrast manifest and record excluded samples with reasons.
2. Recalculate the focused PCA/neighbors/UMAP from the active samples when explicitly requested; do not reuse a stale focused embedding.
3. Regenerate every dependent overview, spatial, composition, pathway, and effect output.
4. Delete superseded outputs only after explicit user direction; otherwise mark them superseded and retain provenance.
5. Reopen H5ADs and assert excluded samples are absent.

For this lab's Xenium spatial review figures, use native coordinates with equal aspect; invert y and hide x/y ticks when requested, and keep legends outside tissue panels.
