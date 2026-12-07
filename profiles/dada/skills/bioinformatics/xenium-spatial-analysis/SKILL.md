---
name: xenium-spatial-analysis
description: "Legacy Xenium guidance; prefer spatial transcriptomics."
version: 1.3.0
author: Dada
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [xenium, spatial-transcriptomics, scanpy, squidpy, anndata, qc, pseudobulk]
    category: bioinformatics
---

# Xenium Spatial Analysis

**Compatibility status:** retained temporarily for older task prompts. New Xenium work should load `spatial-transcriptomics-analysis`; unique intake/presentation rules will be merged there, after which this duplicate skill can be retired. Do not add new procedures to this file.

## When to use

Use for Xenium datasets requiring raw AnnData/Xenium-export intake, technical QC, clustering/annotation, spatial TME analysis, or treatment/genotype comparisons. This is an analysis workflow, not a segmentation-repair workflow.

## Core principles

1. Treat each independently sampled animal/specimen as the biological replicate. Cells, TMA cores, FOVs, and regions are nested observations unless the metadata explicitly establishes otherwise.
2. Preserve source AnnData objects and raw counts. Put nonnegative integer raw counts in `layers['counts']`; maintain normalized/log-transformed values separately.
3. Establish the exact Xenium gene panel before choosing markers, pathway scores, variable genes, or differential-expression universes. Intersect every gene set with measured `gene` targets and report coverage.
4. Keep native spatial coordinates immutable. If recentering is needed for a display, write a separate `obsm['spatial_local']`; never overwrite the original coordinate system.
5. Separate exploratory single-cell statistics from confirmatory inference. Cell-level marker tests and embeddings may support annotation; treatment conclusions require sample/animal-level models (pseudobulk or sample-level spatial summaries).

## Intake procedure

1. Inventory all source AnnData files and a metadata manifest. Validate one-to-one mapping, sample IDs, animal IDs, genotype, disease/tumour status, treatment, time point, batch/slide, and region/core relationship.
2. Treat unresolved sample-label meanings as a blocker for cohort selection. Ask the user rather than infer time points, dose/regimen, knockout identity, or the primary contrast from filenames.
3. Read and checksum all raw-region `gene_panel.json` files. Confirm they are identical before making a canonical panel manifest.
4. Write a canonical panel TSV with one nonduplicated row per target and fields for target class, gene symbol, stable identifier, and codeword coverage. Report gene, negative-control, genomic-control, and deprecated-codeword counts.
5. Validate every raw AnnData before merging: count layer/integer status, dimensions, gene identifiers, cell IDs, QC fields, spatial array shape/units, and panel concordance. Do not use `join='inner'` until retained/dropped genes are explicitly documented.

## QC and review gate

1. Generate **pre-filter QC** by sample before choosing thresholds: total counts/transcripts, genes detected, negative-control and unassigned/codeword fractions, cell/nucleus area, and relevant segmentation flags.
2. Use per-sample distributions and data-aware thresholds; do not apply copied global cutoffs without displaying their filter impact. Keep a table of cells retained/excluded and reason by sample.
3. Export plots in an organized review directory with descriptive filenames plus a QC index/table. Export both PNG and PDF for final review figures.
4. If visual validation is needed (QC thresholds, spatial pattern, clusters, annotations, tumour regions, or treatment effect plots), pause after organizing the review set and obtain user feedback before irreversible filtering, final annotation, or biological claims.
5. Save a QC checkpoint after accepted criteria, including input checksums, parameters, exclusions, and environment versions.

## Clustering and annotation

1. Use Scanpy for normalization/log transformation, PCA/neighbours/UMAP, and Leiden clustering. Use unintegrated representations as the primary biological view; batch-corrected embeddings are exploratory sensitivity visualizations.
2. Do not hard-code cluster IDs as cell types: cluster identifiers change with input, random seed, resolution, and subset. Annotate from panel-confirmed multi-marker evidence, differential markers, and spatial coherence; retain confidence/evidence fields.
3. Recluster broad compartments only after broad annotation. Show marker UMAPs and per-sample spatial maps for review.
4. Use `sc.tl.rank_genes_groups` only for exploratory markers; label cell-level p-values as nonconfirmatory.

## Spatial and treatment analysis

1. Use Squidpy spatial graphs only after documenting coordinate units and graph parameters (radius and/or Delaunay, seed, and sample handling). Calculate per-specimen rather than pooled-cell summaries for neighbourhood enrichment, co-occurrence, distances, and autocorrelation.
2. Define tumour regions using independent pathology labels where available. A heuristic spatial classifier requires predefinition, visual review, and parameter-sensitivity analysis; do not treat it as ground truth.
3. For pre-specified cell types, aggregate raw counts to animal-level pseudobulk and fit treatment/genotype/batch models appropriate to available replication. Report effect size, CI, p value, and FDR.
4. In factorial designs, predefine the genotype×treatment interaction as the test of genotype-dependent treatment response. A WT-only comparison is descriptive unless supported by the interaction.

## BioHPC execution

- Create environments and run heavy I/O/computation on BioHPC compute nodes, not through a mounted filesystem.
- Use the gate: schema/panel validation → package/CLI smoke test → representative compute-node dry run → reopen checkpoint and verify figures/tables → scale.
- For large Xenium data, use sparse matrices and streamed construction rather than dense TSV/pandas loading. Monitor RSS on a representative job before a production submission.
- Before `sbatch`, create and verify the parent directories named in `#SBATCH --output` and `#SBATCH --error`; Slurm opens those paths before the job shell runs, so creating them inside the script is too late. Keep logs outside atomic output staging, then verify scheduler state, application logs, required success markers, and reopened artifacts after completion.
- Record resolved interpreter/package versions, script/input checksums, Slurm job ID, random seed, and output validation. Verify completed jobs with scheduler state, application logs, required success markers, and reopened artifacts.

## Scientific presentation and manuscript synthesis

1. Build presentations from the released report, frozen tables, active figure manifest, and approved cohort manifest. Declare whether the deck is render-only or recomputes values.
2. Use conclusion-led slides with a visible replication/inference boundary. When each condition has one specimen, do not add cell-level tests merely to make the story look more complete; preserve descriptive language.
3. Maintain a slide-to-source mapping for every figure and quantitative statement.
4. Treat slide legibility as a separate acceptance gate from publication-figure legibility: render the deck, inspect every slide at presentation size, and split, simplify, enlarge, or remove dense figures rather than shrinking them.
5. Build the evidence chain before the mechanistic story. Unless the user asks otherwise, include the focused annotation UMAP, representative native-coordinate spatial maps, target-cell count/adequacy context, and relevant compartment summaries (for example M1-like/M2-like macrophage programs) before functional and spatial-mechanism slides.
6. Pair each reported value change with descriptive language in the same bullet: state the direction and magnitude, what biological pattern it represents, and the interpretation boundary. Avoid slides that present only lists of numerical deltas.
8. For Runyu’s working-progress scientific decks, use a plain document-like layout: white background, black sans-serif text, mostly left-aligned titles/bullets, and directly inserted figures without decorative styling.
9. Do not add proposed manuscript-figure panel layouts or figure-suggestion slides unless the user explicitly requests them; end with the evidence-supported working model and limitations instead.
11. If a figure is biologically interesting but does not support the main claim, move it to backup with its correct interpretation or remove it. Do not rescue a contradictory figure with selective bullets, and revise the integrated model if it depended on that figure.
12. Keep three estimands separate: **T-cell presence/abundance in tumour**, **proximity to cDC1 conditional on already-detected tumour T cells**, and **T-cell functional state**. A lower cDC1-proximity fraction is not evidence that T cells failed to enter tumour. Counts establish detection in the sampled tissue, not equivalent infiltration rates.
13. For cell-intrinsic signaling stories, compare cDC1 and T-cell programs across every relevant individual sample on the same slide. Annotate absolute module means and contributing cell N; if colour is row-standardized, label it explicitly and prohibit comparisons of colour magnitude across rows.
14. When tumour T cells remain readily detected and continue cycling but cDC1 programs and T-cell activation decline without coordinated cytolytic-gene induction, frame the dominant pattern as **impaired functional licensing rather than complete T-cell loss**. With one mouse per condition, use “consistent with” or “data favor,” not causal language such as “does not cause depletion.”
15. Verify the final deck by package validation, office reopen/PDF render, page/slide count, naming assertions, visible limitations, checksums, and a temporary focused verification script after generator edits.

## Deliverables

Every analysis report must state the question, input manifest/version, panel coverage, sample/replicate unit, QC/exclusions, normalization and batch handling, model/test, effect size/CI/p/FDR, figure/table paths, limitations, and reproducibility command. Separate data-supported conclusions from hypotheses.

