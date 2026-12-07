# Hierarchical immune reannotation and focused reruns

Use this pattern when broad Xenium clustering merges immune subtypes or liver/tumour background suppresses expected macrophage/DC abundance.

## 1. Freeze the active cohort before rebuilding

- Record authoritative segmentation and exact included/excluded mice.
- When the PI changes representative baselines, remove the excluded mouse from focused H5ADs, embeddings, composition, scores, and contrasts—not merely from the final statistical table.
- Recalculate the focused unintegrated embedding only when explicitly requested; store it under a versioned key.
- If the PI explicitly requests deletion, remove superseded focused outputs/plots/reports but retain the decision and milestone in provenance/project state.
- Xenium review plots for this project use native coordinates, equal aspect, inverted y-axis, hidden x/y ticks, and legends outside data panels.

## 2. Rescue is candidate inclusion, not annotation

A two-marker rule is too permissive as a final label under liver/tumour contamination. Use it only to expand a candidate pool.

Recommended rescue hierarchy:

1. Keep current immune-labeled cells as candidates.
2. Rescue a nonimmune-labeled cell when it has at least two lineage markers, at least one lineage anchor, and immune score >= competing HCC/hepatocyte/stromal score.
3. Also admit strong cells with at least three lineage markers plus an anchor.
4. Preserve raw counts and contamination scores.
5. Exclude parenchymal/background genes from the immune PCA/HVG feature space, not from counts/X.

Always tabulate rescue source by sample and previous label. Candidate rescue will include false-positive HCC/hepatocyte/endothelial/stromal cells; identify and reject these at cluster review.

## 3. Recalculate immune Leiden and override module winners with constituent genes

- Run immune-only PCA/neighbors/UMAP and multiple Leiden resolutions.
- Export rank genes, cluster module means, and constituent-gene UMAPs.
- A highest module score is not a label when the score is weak or competing modules are high.
- Typical rejection patterns:
  - tumour markers dominating a nominal immune winner;
  - collagen/contractile markers dominating a nominal macrophage winner;
  - endothelial markers dominating a nominal DC winner;
  - B-cell genes dominating a nominal cDC2 winner;
  - acute-phase/liver genes dominating a nominal Kupffer winner.
- Retain `background_or_nonimmune_contaminant` and unresolved categories rather than forcing all rescued cells into immune lineages.

## 4. DC/APC hierarchy

Create a DC-focused subatlas from previous DC calls plus marker-rescued DC candidates. Annotate with positive and negative evidence:

- High-confidence cDC1 requires concordant `Xcr1`, `Clec9a`, `Irf8`, `Flt3` and preferably `Id2`, `Tlr3`, `Cd24a`, or `Jaml`, with low macrophage/monocyte evidence.
- Use `cDC2_or_moDC_like` when `Cd209a`/`Clec10a` coexist with `Itgam`, `Ccr2`, or other monocyte genes.
- Use `Activated_DC_APC` for `Cd83`, `Relb`, `Tap1`, `Cxcl9`, `Isg15`, `Icam1` states rather than forcing cDC1/cDC2 identity.
- Reject pDC annotation when the panel lacks specific anchors such as `Siglech`, `Tcf4`, and `Bst2`; shared `Gzmb`/`Irf7` alone is insufficient.
- Explicitly identify macrophage, monocyte, B-cell, endothelial, tumour-background, and liver-background contaminants.

## 5. T/NK hierarchy and state analysis

A broad T/NK gate can contain macrophage, stromal, and liver-background clusters. Recluster and inspect cluster rank genes before assigning lineage.

- NK requires `Ncr1`/KLR evidence plus cytotoxic genes and low CD3 program.
- Robust T cells should have coherent `Cd3d`, `Cd3e`, `Cd3g`, `Lck`, `Lat`; for a strict state-analysis set, require at least two CD3 genes detected.
- Label CD4/CD8/Treg identity conservatively from constituent genes; retain low-confidence and unresolved T categories.
- Treat naive/memory, activation, cytotoxicity, checkpoint/dysfunction, and cycling as continuous, nonexclusive state programs.
- Do not call exhaustion from one checkpoint gene; require coordinated `Pdcd1`, `Lag3`, `Tigit`, `Tox`, `Havcr2`, `Entpd1` evidence and distinguish activation/Treg overlap.
- If strict gating leaves too few cells or Leiden yields one cluster, do not force state clusters; summarize continuous scores by mouse and compartment.

## 6. Macrophage abundance and M1/M2 polarity

Before interpreting a low macrophage bar, audit raw multi-gene evidence across every current label. Missing macrophages often sit in monocyte/background-high, liver-background, or tumour-background categories.

- Strong liver-background cells with coherent `Csf1r`, `Adgre1`, `Cd68`, `Mertk`, `Aif1` evidence may be Kupffer-like despite parenchymal transcripts.
- Do not rescue all >=2-marker hepatocyte/HCC/stromal cells; diffuse low-level markers can be contamination.
- Rebuild macrophage labels first, then recompute polarity.
- Report M1-like/M2-like as continuous program polarity, not discrete immutable states.
- Show M1-like/mixed/M2-like fractions separately in tumour and normal regions, with absolute N above every bar and NA for absent compartments.

## 7. Downstream reruns and minimum-cell rules

After replacing immune labels, rerun all affected products in a new versioned folder:

- composition and sample contribution;
- revised UMAP/spatial maps;
- macrophage polarity;
- high-confidence cDC1 treatment summaries;
- strict T-cell state summaries;
- pseudobulk tables and descriptive contrasts.

Always export sample x compartment x target-cell counts. Repeat effects at predeclared minimum counts (e.g. 20/30/50 or 50/100). If a strict target group has only tens of cells, mark directions exploratory even when a score is calculable.

## 8. Plotting and implementation pitfalls

- Include compartment in heatmap row/column keys; omitting it creates duplicate pivot entries.
- Do not z-score cluster means across a single cluster: variance is zero and the heatmap is uninformative. Use absolute scores or cell-level gradients instead.
- Long spatial legends can distort subplot geometry; use fixed box aspect, an external legend, and individual per-sample exports.
- Use consistent colors, explicit denominator labels, and companion count tables.
