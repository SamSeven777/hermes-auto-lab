# Immune rescue and hierarchical cDC/T-cell annotation in targeted Xenium panels

## When this reference applies

Use when an all-cell or first-pass immune atlas has merged macrophages, monocytes, conventional DC subtypes, lymphocytes, and parenchymal-background-contaminated cells, and the biological study depends specifically on cDC1 function and T-cell state.

## Core lesson

Do not patch one suspicious cluster in isolation. Rebuild the immune candidate pool, recalculate immune neighborhoods, then use a hierarchy:

1. broad immune candidacy;
2. immune-only Leiden structure;
3. lineage-focused subatlases (DC/APC and T/NK);
4. conservative identity labels;
5. nonexclusive state scores.

A two-marker rule is useful for **candidate rescue**, not final identity. In liver/tumour Xenium data, permissive rules also rescue hepatocyte, HCC, endothelial, and stromal cells carrying ambient/adjacent-cell transcripts.

## Candidate rescue pattern

Start with current immune labels, then add cells meeting either:

- at least two lineage markers, at least one lineage anchor, and immune-module evidence at least as strong as competing parenchymal modules; or
- at least three lineage markers plus an anchor, even if liver/tumour background is strong.

Keep candidate provenance (`current_label`, `two_marker_competing`, `three_marker_strong`) in `obs`. Quantify rescued cells by sample and previous label. Do not overwrite active annotations at this stage.

Competing modules should include at least HCC/tumour, hepatocyte/liver, endothelial, and stromal programs. Exclude those background genes from the immune PCA/HVG feature space, but preserve them in raw counts and normalized expression for contamination audits.

## Macrophage/Kupffer rescue

Low explicit TAM/Kupffer counts can reflect restrictive cluster labels rather than true scarcity. Audit raw multi-gene evidence across **all** current labels.

Useful macrophage anchors include `Csf1r`, `Adgre1`, `Cd68`, `Mertk`, `Aif1`, `Fcgr1`, `Ptprc`, and `Ms4a7` when measured. In normal liver, a `liver_background_high_ambiguous` population with coherent `Csf1r`/`Adgre1`/`Cd68`/`Mertk`/`Aif1` evidence may be Kupffer-like cells contaminated by parenchymal transcripts. Conversely, weak two-marker signal scattered through hepatocytes/HCC/stroma is not sufficient for rescue.

For M1/M2-like summaries, count only reviewed macrophage-like cells and state the denominator. Use continuous M1-like and M2-like modules, then optionally classify by a predeclared standardized polarity index. Always retain a mixed/intermediate category and show N. M1/M2 is an oversimplified program continuum, not a discrete phenotype model.

## DC/APC hierarchy

Recluster DC/APC candidates separately. Final cDC1 identity should require concordant evidence such as:

- positive: `Xcr1`, `Clec9a`, `Irf8`, `Flt3`, preferably `Id2`, `Tlr3`, `Cd24a`, or `Jaml`;
- negative/competing: macrophage (`Csf1r`, `Adgre1`, `Cd68`, `Mertk`), monocyte (`Ccr1`, `Ccr2`, `Fcgr1`), B-cell, endothelial, and tumour/liver programs.

For cDC2, `Cd209a`/`Clec10a`/`Irf4`/`Flt3` evidence can be confounded by `Itgam`/`Ccr2` monocyte-derived APC programs. Prefer `cDC2_or_moDC_like` when constituent genes do not cleanly resolve canonical cDC2.

Use `Activated_DC_APC` for states with `Cd83`, `Relb`, `Tap1`, `Cxcl9`, `Isg15`, or `Icam1` rather than forcing a lineage subtype.

Reject pDC annotation when subtype-defining genes are absent. A module containing only shared genes such as `Gzmb` and `Irf7` is insufficient if `Siglech`, `Tcf4`, and `Bst2` are not measured.

Never accept a highest module score blindly. Inspect cluster DE genes: B-cell, endothelial, tumour-background, and liver-background clusters can win DC modules after z-scoring if all evidence is weak.

## T/NK and T-cell state hierarchy

Separate lineage identity from state.

Lineage:

- T: coherent `Cd3d`, `Cd3e`, `Cd3g`, `Lck`, `Lat`;
- NK: `Ncr1`, `Klrd1`, `Klrk1`, with cytotoxic genes as support but not sole identity.

Only assign CD4-like, CD8-like, or Treg-like labels when panel-supported identity markers are concordant. Otherwise retain `T_cell_unresolved` or `T_NK_unresolved`.

Score states as nonexclusive continuous programs:

- naïve/memory: `Tcf7`, `Lef1`, `Ccr7`, `Il7r`, `Sell`;
- activation: `Cd69`, `Icos`, `Il2ra`, `Tnfrsf9`, `Ifng`;
- cytotoxicity: `Prf1`, `Gzma`, `Gzmb`, `Ifng`, `Fasl`;
- exhaustion/dysfunction: `Pdcd1`, `Lag3`, `Tigit`, `Havcr2`, `Tox`, `Ctla4`, `Entpd1`;
- Treg: `Foxp3`, `Il2ra`, `Ctla4`, `Icos`, `Tnfrsf18`;
- cycling: `Mki67`, `Top2a`, `Ccnb1`, `Cdk1`, `Birc5`, `Ube2c`.

A T cell may be simultaneously cytotoxic and exhaustion-high; do not force mutually exclusive state labels.

## Review and promotion gates

Before replacing active labels, export and inspect:

- candidate-source and previous-label tables;
- immune Leiden at multiple resolutions;
- cluster-level module heatmaps;
- constituent-gene UMAPs/dotplots;
- DE marker tables with positive and negative evidence;
- DC/APC and T/NK subatlas H5ADs;
- target-cell counts by mouse and compartment.

Only then apply a conservative mapping, retain unresolved/background categories, create a new versioned analysis folder, and regenerate every downstream composition, spatial, pathway, polarity, cDC1-function, and T-state result. If the PI changes representative baselines or excludes a core, rebuild focused objects and plots rather than partially patching effect tables.
