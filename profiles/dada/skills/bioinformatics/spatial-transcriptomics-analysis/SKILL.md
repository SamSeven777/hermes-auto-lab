---
name: spatial-transcriptomics-analysis
description: Reproducible, sample-aware Scanpy/Squidpy analysis of Xenium and related spatial transcriptomics, from panel validation through QC, annotation, spatial statistics, and replicate-aware inference.
version: 1.8.0
---

# Spatial transcriptomics analysis

## Trigger

Use for Xenium/AnnData/SpatialData analyses that require quality control, cell-type annotation, tumour-microenvironment mapping, spatial statistics, or treatment/genotype comparisons.

## Principles

1. Treat the **animal or patient** as the biological replicate. Cells, fields, cores, regions, and tumour/normal compartments are nested observations unless the design explicitly establishes otherwise.
2. Preserve raw inputs. Never overwrite `X`, native `obsm['spatial']`, or source AnnData. Store raw counts in `layers['counts']`; add transformed layers under explicit names.
3. Establish the measured gene universe before using markers, pathways, or DE. Intersect all gene sets with the validated panel and report coverage.
4. Separate technical QC, descriptive exploration, and confirmatory inference. Cell-level rank tests/embeddings support annotation, not animal-level treatment claims.
5. Build the manuscript claim/figure spine during analysis. Stop analyses that cannot change a scientific or manuscript decision.
6. Produce one authoritative endpoint table, one compact figure set and one report/manuscript source per decision candidate.
7. Use one semantic preflight and one final visual review with at most two corrections; internal render drafts stay transient.

## Required intake

Collect or build a versioned sample manifest containing:

- sample ID, animal/patient ID, batch/slide/region/core;
- genotype, treatment, time point, disease/tumour status, and any pairing;
- exact raw AnnData/SpatialData path and segmentation version;
- spatial coordinate system and units;
- cell QC fields: total counts, negative controls, unassigned codewords, cell/nucleus area, and exclusions;
- pathology/tumour-region labels if available.

Before merging samples, verify cell/gene identifiers, panel equality, count type, coordinate validity, and that no `join='inner'` operation will silently discard genes.

## Recommended workflow

### 1. Panel and raw-object validation

- Parse the vendor panel manifest; distinguish gene, negative-control, genomic-control, and deprecated targets.
- Check all sample objects against the panel: feature count, overlap, missing genes, unexpected targets, sparse/nonnegative/integer-like raw counts, unique IDs, and finite spatial coordinates.
- Produce an input-manifest table and a machine-readable provenance JSON.

### 2. Pre-filter QC and visual checkpoint

Per sample, plot and tabulate raw total counts, genes detected, unassigned/control fractions, cell area, and nucleus area. Use sample-aware distributions; do not choose thresholds from pooled cells alone.

- Inspect plot legibility and annotate what reference lines mean.
- Record technical tails separately from whole-sample exclusion decisions.
- Request stakeholder feedback when visual review is required.

### 2a. Segmentation-version evaluation (original versus resegmented inputs)

When evaluating a resegmentation (e.g. Mesmer/Cellpose/Baysor followed by Xenium Ranger import), treat it as a **paired technical comparison by specimen/core**, not as a new biological cohort.

1. Verify every original/resegmented pair opens; check sparse/non-negative/integer-like counts, unique identifiers, native coordinate shape/units, metadata mapping, source checksum/manifest, and sample-cell conservation after any spatial split.
2. Harmonize the feature universe before comparing count or detection metrics. A reimport may retain all Xenium feature types while the original H5AD contains gene-expression targets only; calculate shared-gene counts and detected genes on the same gene set. For control/unassigned fractions, use common per-cell QC `obs` fields when feature-type retention differs—never interpret absent feature rows as zero controls.
3. Apply the same predeclared QC rule to each segmentation, including area/nucleus thresholds only when their fields and units are demonstrably comparable. Report both per-core and pooled retention, while keeping specimen/core as the unit for uncertainty.
4. Report paired core-level effect sizes (resegmented/original ratios or differences) with median, IQR/range, and a paired bootstrap CI. Do not attach treatment/genotype p-values to this technical decision.
5. Diagnose suitability using the joint pattern, not cell count alone. A higher cell count accompanied by reduced cell/nucleus area, shorter nearest-neighbour distances, lower total assigned molecules, lower counts/detected genes per cell, and lower matched-QC retention is a red flag for fragmentation/over-segmentation. Describe this as a technical interpretation, not as proof without boundary ground truth.
6. Separate **technical file integrity** from **analytical suitability**. Passing H5AD/schema/checksum validation does not establish that the segmentation should replace the vendor/default segmentation.
7. Export matched-core tables and PNG+PDF figures. Open representative PNGs after export; place legends outside data-bearing regions and verify axes, units, sample labels, and pairwise alignment.
8. If results are adverse or ambiguous, preserve the resegmented data as a sensitivity dataset, keep the established input as primary, and require representative DAPI–boundary overlays plus a blinded/manual boundary benchmark and molecule-assignment audit before reconsidering replacement.

### 3. Conservative initial filtering

- Predeclare thresholds after raw QC review; avoid upper count/area filters unless technically justified, because tumour and tissue compartments can have real size/transcript differences.
- Save per-sample filtered checkpoints, raw counts, native coordinates, pass/fail flags, per-criterion failure counts, retention tables, and PNG/PDF impact plots.
- Reopen every checkpoint and validate required layers/coordinates/flags before downstream use.

### 4. Clustering and annotation

- Use normalized/log-transformed values only for exploratory embeddings and markers.
- Compare unintegrated and batch-corrected embeddings. Integration (e.g. Harmony) is visualization/annotation support and may remove true condition biology.
- For a common verified panel, jointly concatenate QC-passed samples to establish a global label vocabulary, but reserve treatment/TME inference for coherent, matched treatment-relevant subsets. Do not pool unmatched healthy, timepoint, genotype, or no-tumour samples into a treatment comparison.
- Before annotation, test a prespecified resolution/stability/size grid. If no resolution passes, report `no stable cluster solution`; any fallback is diagnostic only and may support partition-associated RNA-state descriptions, not promoted biological cluster identities.
- Start with broad lineages using panel-supported **discriminative multi-gene** evidence and marker tables. Generic detection common across the cohort is not identity evidence; evaluate competing rules/counterevidence and label ties unresolved. Treat cluster-by-sample enrichment as descriptive only and never reuse hard-coded cluster-ID labels across reruns.
- When immune subtype localization is not informative, do not use spatial position as a subtype-defining criterion. Gate immune candidates by coherent multi-gene immune evidence rather than a single marker (e.g. `Ptprc`), quantify parenchymal/tumour-background programs without blindly subtracting raw counts, then perform immune-only re-clustering with parenchymal/tumour background genes excluded from the *feature space*. Use unresolved labels instead of over-calling sparse subclusters.
- If current immune labels undercount macrophages/DCs or merge APC subtypes, rebuild the immune annotation hierarchically rather than patching one cluster. A two-marker rule is a **candidate-rescue gate only**: require a lineage anchor plus competing immune-versus-parenchymal evidence, retain rescue provenance, recalculate immune Leiden, and inspect cluster DE/negative markers before assigning identity. Rescued cells forming a coherent immune manifold supports inclusion, not their proposed subtype.
- Recluster DC/APC and T/NK compartments separately. For cDC1, require concordant `Xcr1`/`Clec9a` plus DC-backbone evidence and negative evidence against macrophage, monocyte, B-cell, endothelial, and parenchymal programs. Use `cDC2_or_moDC_like` when `Cd209a`/`Clec10a` evidence remains mixed with `Itgam`/`Ccr2`; use `Activated_DC_APC` for `Cd83`/`Relb`/`Tap1`/`Cxcl9` states. Reject pDC calls when subtype-defining genes such as `Siglech`, `Tcf4`, and `Bst2` are absent.
- For T-cell studies, separate T/NK lineage identity from state. Assign lineage from coherent CD3/T versus NK markers, then retain naïve/memory, activation, cytotoxicity, exhaustion, Treg, and cycling as nonexclusive continuous programs. Do not force every T cell into a mutually exclusive state.
- If a strict CD3 gate leaves only tens of cells per sample/compartment or a T-cell Leiden solution collapses to one cluster, do not manufacture state clusters. Use constituent-gene UMAPs and continuous state scores, report the exact N for every mouse×compartment, and run minimum-cell sensitivity analyses. Cluster-wise z-scoring is undefined/uninformative with a single cluster; show absolute means instead.
- Never accept the highest z-scored module as a final cluster label without checking constituent genes and DE markers. Weak modules can produce false winners: B-cell, endothelial, tumour-background, and liver-background clusters may be mislabeled as DC/pDC/macrophage when all competing evidence is low.
- If explicit TAM/Kupffer counts look implausibly low, audit raw multi-gene macrophage evidence across **all** current labels before accepting abundance or polarity results. Cross-tab ≥2/≥3-marker candidates by sample, compartment, label, and cluster; inspect constituent-gene prevalence and UMAP/spatial overlays. A liver-background-high cluster with coherent `Csf1r`/`Adgre1`/`Cd68`/`Mertk`/`Aif1` support may contain missed Kupffer cells, while permissive gates can falsely capture hepatocyte/HCC/stromal cells. Rescue conservatively with competing lineage scores; do not relabel every candidate.
- Treat M1/M2 as descriptive continuous programs, not discrete macrophage phenotypes. Report panel coverage, define the polarity index and thresholds in advance, show tumour and normal separately with N above each bar, mark absent compartments NA, and flag low-N strata. Recompute polarity after any annotation rescue.
- Build a versioned panel gene-module registry before downstream scoring. Permit multi-membership: a panel gene may belong to more than one cell-type marker or signaling module. Record per-module panel coverage and missing requested genes.
- Export UMAP, marker, and per-sample spatial maps for review before final annotation and tumour/normal calls.

### 4a. Large joint AnnData implementation safeguards

- AnnData concatenation supports `join='inner'` or `join='outer'`, not `join='exact'`. If feature identity and order were explicitly verified first, an `inner` join is lossless; assert the expected feature count after merging.
- Before `write_h5ad`, clear a conflicting `obs.index.name` when the same name occurs as a non-identical `obs` column; otherwise AnnData serialization fails after lengthy computation.
- Benchmark representative cells on a compute node before full PCA/neighbors. For tall-and-skinny matrices, test Scanpy `covariance_eigh` PCA. Explicitly set BLAS, NumExpr, Numba, and `sc.settings.n_jobs`; requested Slurm CPUs do not guarantee effective parallelism in every Scanpy/Leiden backend.
- Emit step-level progress to logs. Check `sstat`/`sacct` CPU accounting when a long graph-clustering step appears underutilized, and do not change biological filters merely to solve a compute-performance issue.

### 5. Treatment and spatial analyses

- Freeze and record the authoritative segmentation/input version before treatment analysis. A newer technically valid resegmentation must not silently replace the user-approved primary input when biological QC finds it unsuitable.
- When tumour/normal pathology masks are unavailable, a reviewed HCC-versus-hepatocyte anchor-neighborhood method in native microns can provide provisional compartments. Predeclare anchor count, tumour/normal cutoffs, maximum distance, and boundary/unassigned policy; visually approve per-sample maps before effect calculations. Compartment localization must not be repurposed as immune subtype evidence.
- For composition, calculate sample/animal-level proportions and model the factorial design where replication permits.
- For DE/program activity, aggregate raw counts to animal-level pseudobulk within pre-specified cell types and use an appropriate negative-binomial/factorial model. Report effect sizes, CIs, p-values, and FDR.
- For spatial statistics, construct graphs in documented physical units and compare per-animal summaries. Within-sample permutations test spatial structure; they do not create biological replication.
- After cell identity is stable, prioritize Xenium-native spatial mechanism analyses over more cell-level DE: cDC1–T proximity at multiple radii, T-state near/far cDC1, high-suppressive-TAM neighborhoods, focused label-permutation enrichment, HCC responses near immune co-neighborhoods, and panel-supported ligand–receptor contact evidence. Run all graphs and distances within mouse and compartment, report radius sensitivity and group N, and keep local p-values separate from biological treatment inference.
- When pathology polygons are unavailable, tumour depth may be approximated by distance from reviewed tumour-region cells to the nearest normal-region cell, with predeclared bands and all-cell denominators. Label this explicitly approximate. Do not call any density cells/mm² without validated tissue/compartment geometry. If the PI explicitly requests an area-normalized fallback, report only **sampled occupied-grid density**: derive occupied grid squares from native microns within each sample-compartment, label the chosen grid side, retain 25/50/100 µm sensitivity, and state that it is not pathology-defined tissue density. See `references/cohort-ratio-and-occupied-area-density.md`.
- For a cDC1 “migration into tumour” question, explicitly reframe the estimand as cross-sectional **localization/representation**, not observed migration. Report cDC1/all-cell and cDC1/non-ambiguous-immune percentages separately in tumour and normal, absolute numerator/denominator counts, tumour cDC1/(tumour+normal cDC1), boundary/unassigned counts, and tumour/normal coverage. Add coverage-adjusted enrichment: `[tumour cDC1 fraction]/[tumour all-cell fraction]` (plus an immune-coverage sensitivity). A rising raw tumour share with falling regional cDC1 percentages in a tumour-dominant core is not evidence of migration. See `references/cdc1-localization-and-xcr-tcell-function.md`.
- When linking cDC1-intrinsic STING to T-cell failure, analyze physical presence and functional licensing separately. Pair cDC1 identity/STING/IFN/antigen-presentation programs with strict T-cell localization, costimulation/activation, cytotoxicity, checkpoint/dysfunction, naïve-memory, and cycling. T cells can remain or proliferate without coordinated tumour killing; require concordant `Prf1`/`Gzmb`/`Fasl`/`Ifng` plus activation evidence rather than one granzyme or a weak module. Lower checkpoint expression can reflect less antigen engagement, not restored function.
- If a condition has one animal, label comparisons descriptive/exploratory and do not infer a confirmatory genotype-by-treatment interaction.
- Before interpreting cell-state effects, tabulate target-cell counts per mouse×compartment and repeat summaries with predeclared minimum-cell thresholds (e.g. 50/100). If directions change after excluding a low-cell mouse, mark the result unstable.
- Gene-level pseudobulk log-fold changes from one-mouse contrasts can be extreme when one side is sparse/zero. Keep full tables, but prioritize predeclared multi-gene module concordance and expression/prevalence review over ranking raw extreme logFCs as mechanisms.
- For a focused-cohort starting overview, preserve the reviewed global embedding and native sample coordinates by default; show cell type, sample, and one-sample-at-a-time highlight UMAPs rather than **silently** recomputing an embedding that answers a different question. If the user explicitly requests a focused-only UMAP, recompute an unintegrated embedding on exactly the approved cohort, store it under a new explicit key (for example `X_umap_focused_v2`), label figures as focused/recalculated, and retain the global embedding separately.
- Biological representativeness overrides nominal sample count. A technically valid core can still be an invalid baseline because of model time, disease severity, or extreme tumour/normal coverage; do not average it into a representative baseline merely to increase `n`.
- If a user removes a nonrepresentative sample or changes the baseline, treat this as a cohort-version correction: create a new manifest/output version, assert that the excluded sample has zero cells in every active H5AD, and recalculate every dependent embedding, composition, spatial, program, pseudobulk, and effect output. Mark prior directories/reports **SUPERSEDED** by default. Delete old focused outputs only after explicit stakeholder direction, limit deletion to the named derived outputs, and retain the active design manifest/project-state audit.
- If the PI later requests a previously excluded sample only for a **separate descriptive display cohort**, do not silently reactivate it in the primary cohort or overwrite prior focused results. Create an additive work package with an explicit cohort manifest and report why it is distinct. For requested lineage-normalized plots, define a conservative numerator from raw-count marker evidence, use a lineage-matched denominator within the relevant compartment (for example, strict CD8 T-like per 1,000 hepatocyte-like cells in normal region and per 1,000 HCC-like cells in tumour region), print numerator/denominator on every bar, and show absent tumour denominators as **not estimable**, never zero. Verify both ratio arithmetic and NE handling with a focused temporary script before delivery.
- Composition overviews require two explicit denominators plus counts: cell-type fraction within sample and sample contribution within cell type. Both are descriptive and confounded by core size and sampled tissue coverage.

- Pair absolute sample×cell-type module heatmaps with within-cell-type z-score heatmaps. The latter ranks samples within a row and must not be read as absolute activity across cell types. Mark absent combinations as NA, not zero, and display contributing cell counts.
- Use consistent cell-type colors across UMAP, spatial, and stacked-bar figures. Sample-highlight panels need a pale-gray common reference and high-contrast highlights. Spatial montages must preserve equal aspect, keep legends outside all axes, and fall back to individual per-sample maps when long legends crowd the montage. For this user's Xenium spatial figures, invert the y axis and hide x/y ticks by default; verify orientation from code/state because a tick-free raster alone cannot prove inversion.
- A request for cell-identity gene/module UMAPs applies to **all reviewed cell types** unless the user explicitly narrows it. Use the same approved focused embedding for every panel; organize constituent genes into epithelial/tumour, stromal/vascular, and immune grids, add one multi-gene identity-module grid spanning the full annotation vocabulary, and honor requested display conventions such as a shared `Reds` colormap. Keep ambiguous/background-high modules visibly named rather than presenting them as clean identities.
- For targeted-panel GSEA, rank genes from one pseudobulk profile per mouse × compartment × cell type; never rank from cell-level tests as if cells were replicates. Intersect every gene set with the verified panel, predeclare a minimum measured set size and minimum target-cell count, and exclude unsupported pathways rather than padding them. Gene-set permutation q-values describe ranking structure and do not create biological replication.
- For sparse cDC1 or strict-T populations, treat preranked GSEA as sensitivity analysis. If q-values are high, a pathway is driven by one leading-edge gene, or GSEA conflicts with a predeclared direct module, keep direct multi-gene modules and constituent-gene review primary.
- At project completion, create a curated results index with numbered copies of key PNG/PDF figures, source-to-curated manifest plus checksums, active H5AD/table/report links, and one synthesis that separates observation, descriptive effect, mechanism hypothesis, and required validation. Preserve versioned provenance folders rather than moving or deleting them.
- When revising an already-frozen analysis for publication, declare whether the task is replot-only, preserve all biological/statistical inputs, and use an iterative **render → contact-sheet audit → individual flagged-figure inspection → patch → rerender** loop. Code-level legend placement is not proof of a clean export: long legends should use a dedicated non-data panel and the exported PNG must be visually verified. Distinguish NA from zero and use luminance-aware heatmap annotation text. See `references/publication-report-and-figure-revision.md`.

## BioHPC execution pattern

- Run heavy AnnData work on compute nodes, not through a network mount.
- Validate environment imports and CLI on the target runtime, then run a bounded representative dry run before scale-up.
- Ensure Slurm stdout/stderr parent directories exist **before** submission.
- Use staging plus atomic promotion for analysis and figure outputs.
- Verify completion with `sacct`, logs, success markers, table consistency, checkpoint reopening, and figure rendering. A scheduler `FAILED` state always wins over generic marker checks; if markers appear despite failure, inspect for stale outputs or non-job-specific paths before reporting success.
- For remote Slurm monitors, put `set -euo pipefail` **inside** the quoted remote shell; a local `set -e` does not propagate through `ssh`. Require `sacct` state `COMPLETED` and `ExitCode=0:0` before artifact tests, and only print `VERIFIED` after those checks. Otherwise failed `test` commands can be followed by a misleading successful `echo VERIFIED`.

## Publication-figure revision and visual QA

When revising a completed Xenium report or preparing figures for publication, use a **freeze → audit → replot → visually verify** workflow rather than editing plots manually.

1. **Freeze scientific results before styling.** Read the active H5AD and existing result tables; do not silently change the cohort, exclusions, annotations, scores, tests, effect estimates, or spatial parameters. State explicitly whether the task is a replot or a reanalysis.
2. **Audit the complete figure set first.** Build a numbered contact sheet and inspect typography, point visibility, palette consistency, title/subtitle collisions, legend placement, axis labels, whitespace, clipping, missing-value ambiguity, annotation contrast, and final-size readability. Map every problem to its source plotting code or table.
3. **Use the Python scientific plotting stack.** Prefer Matplotlib for deterministic publication rendering, Scanpy/AnnData for H5AD coordinates/expression, Pandas/NumPy for result matrices, SciPy sparse operations for marker extraction, and Pillow for contact-sheet QA. Do not use generative image tools or manual Illustrator edits to alter data-bearing marks.
4. **Apply a project-wide style registry.** Fix sample, compartment, and cell-type colors across UMAP, spatial, bar, line, and heatmap figures. Use color-vision-aware contrasts; render ambiguous/background classes in subdued greys and focal populations distinctly. For dense annotation vocabularies, use a dedicated non-data legend panel rather than overlaying the embedding.
5. **Use publication-scale geometry.** Default to a 9–13 pt text hierarchy, larger but rasterized UMAP/spatial points, concise left-aligned titles, a separate methodological subtitle line, equal-aspect spatial axes, inverted spatial y-axis, and hidden spatial x/y ticks. Keep legends outside data-bearing regions.
6. **Make missingness and direction explicit.** Signed effects use a symmetric diverging scale centered at zero. Nonnegative quantities use a perceptually uniform sequential scale. Missing/not-estimable cells use a distinct light grey plus `NA`; never let white ambiguously mean both zero and missingness.
7. **Guarantee annotation contrast.** Choose black or white heatmap text from the rendered cell luminance. Label colorbars with short metric names and put formulas/interpretation in the subtitle or caption. Show contributing cell counts where sparse-target interpretation depends on N.
8. **Export and verify both formats.** Save 400-dpi PNG plus vector PDF with embedded TrueType text (`pdf.fonttype=42`). Reopen every PNG, require every PDF to be non-empty, generate SHA-256 manifests, and validate all report-relative links.
9. **Perform iterative visual acceptance.** Inspect representative and high-risk panels individually after the contact-sheet review. Treat clipped labels, legend overlap, title collisions, unreadable annotations, or ambiguous NA encoding as release blockers; revise and rerun until visual QA passes.
10. **Preserve statistical boundaries in the figure itself.** When each condition contains one mouse, state that contrasts are descriptive and animal-level CI/p-values are not estimable. Within-sample permutation statistics must be labeled as spatial-structure evidence, not biological replication.

A reproducible publication renderer should read frozen inputs, write into a new versioned figure directory, emit a style-audit table plus provenance JSON and checksummed manifest, and run through Slurm or the documented production environment with verified `COMPLETED`/`ExitCode=0:0` status.

## Deliverables

Every stage should provide question, input manifest/version, methods, QC, biological replicate definition, results/effect sizes where applicable, figure/table paths, limitations, and reproducibility command. Export figures as both PNG and PDF.

## References

- `references/xenium-qc-checkpoint.md` — reusable pattern for panel validation, raw QC, conservative filtering, BioHPC verification, and visual-review gates.
- `references/immune-subtyping-and-large-anndata.md` — immune annotation under parenchymal background, joint-atlas design, and large AnnData implementation safeguards.
- `references/treatment-cohort-compartment-and-effect-design.md` — atlas-versus-cohort separation, anchor-based tumour/normal compartment review, early-PD/endpoint design, and one-mouse statistical boundaries.
- `references/focused-cohort-overview-and-program-scoring.md` — focused AnnData checkpoints, UMAP/spatial/composition review, and separation of direct STING expression from downstream IFN-response scoring.
- `references/focused-cohort-revision-and-supersession.md` — representative-baseline corrections, complete focused-output regeneration, explicit deletion boundaries, and Xenium spatial-rendering conventions.
- `references/cell-identity-umaps-and-macrophage-polarity.md` — separates all-cell identity UMAPs from macrophage-only M1/M2-like program summaries, with scoring, display, and verification guidance.
- `references/macrophage-polarity-and-annotation-rescue.md` — audits implausibly low TAM/Kupffer counts under liver/tumour background, distinguishes true scarcity from annotation leakage, and defines conservative rescue before recomputing polarity.
- `references/immune-rescue-dc-tcell-hierarchical-annotation.md` — hierarchical two-/three-marker rescue, immune Leiden review, cDC1/cDC2-moDC/activated-APC boundaries, pDC panel limitations, and separation of T/NK identity from nonexclusive T-cell states.
- `references/hierarchical-immune-reannotation-and-focused-reruns.md` — end-to-end rescue/reclustering decision rules, constituent-marker overrides, conservative macrophage/DC/T/NK annotation, rerun dependencies, and plotting/heatmap pitfalls.
- `references/cdc1-localization-and-xcr-tcell-function.md` — multi-denominator and coverage-adjusted cDC1 tumour-localization analysis, migration-inference boundaries, and joint cDC1-STING/T-cell functional interpretation.
- `references/spatial-mechanism-and-panel-gsea.md` — feasibility triage and reproducible patterns for cDC1–T/TAM proximity, within-mouse neighborhood permutations, approximate tumour depth, local HCC response, targeted contact-supported ligand–receptor evidence, sparse-target GSEA, and curated final-results organization.
- `references/publication-stacked-annotation-signaling.md` — frozen-table, publication-style pairing of major-cell-type grid context over aligned signaling maps, spatial-interpretation boundaries, dedicated legend/footer layout, and visual acceptance checks.
- `references/publication-report-and-figure-revision.md` — replot-only scope control, publication typography/color/legend defaults, iterative visual QA, checksum/link verification, and final provenance updates.
- `references/additive-cohort-lineage-ratios.md` — additive presentation cohorts, conservative CD8/cDC1 numerator rules, compartment-matched hepatocyte/HCC denominators, NE handling, and ratio-plot verification.
- `references/cohort-ratio-and-occupied-area-density.md` — formalizes numerator revisions (all reviewed T versus strict CD8), multi-cohort additive displays, lineage denominators, sampled occupied-grid area density, 25/50/100 µm sensitivity, and figure/NE QA.
