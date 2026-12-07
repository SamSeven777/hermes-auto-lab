---
name: single-cell-cluster-first-analysis
description: Cluster and annotate single-cell data for publication.
version: 0.1.0
author: Runyu, Dada (Hermes Agent)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [single-cell, clustering, annotation, publication]
    related_skills: [spatial-transcriptomics-analysis]
---

# Single-Cell Cluster-First Analysis

Produce defensible cluster-level single-cell results and compact manuscript assets. This skill prevents embeddings, module winners, diagnostic partitions and nested cells from being promoted beyond the design.

## When to Use

- sc/snRNA-seq GEX clustering, annotation or genotype comparison.
- Flow/sort-enriched progenitor populations.
- Pooled libraries, technical resampling or cluster-stability questions.
- A UMAP/annotation is intended for a paper.

## Scientific Contract

1. State the paper-level question, biological unit, N, pooling, batch, cohort, denominator and maximal claim before computation.
2. Preserve raw counts and exact sample mapping. Treat the experimental sort/gate/tissue as the annotation universe.
3. Genotype and library are inseparable when each genotype has one pooled library. Cells and random partitions are nested technical observations, not replicates.
4. Captured-cell fractions are not source frequency, absolute abundance, output or flux.

## Cluster-First Procedure

1. **QC without identity leakage.** Audit counts, detected genes, mitochondrial burden, doublet evidence and filter sensitivity. QC metrics are limitations/sensitivities unless an exclusion is prospectively justified.
2. **Separate biological universes.** Cluster tissues or distinct sorted populations separately unless a registered design supports joint structure.
3. **Build the graph.** Use versioned normalization/HVG/PCA/neighbors/UMAP parameters and fixed seeds. Keep an unintegrated view when condition and library are confounded.
4. **Test a prespecified resolution grid.** Record cluster number, minimum size, seed stability and adjacent-resolution concordance.
5. **Apply the primary rule.** A resolution is eligible only when every prespecified size/stability condition passes. Do not choose by appearance.
6. **Permit the valid null result.** If none passes, report `no stable cluster solution`. A fallback partition may be retained only as a diagnostic indexing device and must carry `partition_status=diagnostic_fallback`.
7. **Derive ranked markers.** Report detection prevalence, cluster/sample pseudobulk or means, enrichment/rank and counterevidence.
8. **Require discriminative evidence.** Generic expression or detection of a lineage gene is not identity evidence when it is common across the enriched universe. Identity evidence must distinguish the candidate from competing states.
9. **Evaluate all competing rules.** If a partition passes multiple branch rules, label the branch unresolved; never let rule order or first-match priority decide biology.
10. **Use unresolved labels.** Preserve mixed, fragile, QC-associated, doublet-like and continuous states rather than forcing a complete vocabulary.

## Diagnostic Fallback Wording

Allowed:

- `diagnostic C# partition associated with a pre-cDC-like RNA program`;
- `MDP/CDP-associated RNA state within the sorted progenitor capture`;
- `continuous/unresolved DC-progenitor/precursor structure`.

Prohibited without a primary eligible solution and discriminative evidence:

- stable biological cluster;
- validated pre-cDC1/pre-cDC2/MDP/CDP identity;
- lineage commitment, differentiation, fate, expansion or depletion.

Every dependent table/figure/report must inherit `parent_resolution_eligible` and `partition_status`.

## Pooled-Library and Resampling Rules

- Cell bootstrap, split-half, random partitions and deterministic seeds measure captured-cell/algorithm sensitivity only.
- Do not report their confidence intervals or p/q-values as biological uncertainty or genotype significance.
- Pseudo-replicate DEG is not differential-expression inference. If a ranking is useful, show whole-library CPM/log2FC with no p/q, volcano or significance wording.
- Independent animals/libraries are required for population inference.

## Publication Bundle

Produce one authoritative bundle:

- clustering-resolution/stability table;
- cluster/partition annotation map with evidence, counterevidence and claim ceiling;
- cluster×sample captured counts/fractions;
- one marker evidence plot;
- UMAP by cluster/annotation/sample only when scientifically useful;
- one concise scientific report and reproducibility command.

Use one semantic preflight and one final visual review. Permit at most two render corrections; do not register internal drafts.

## Stop Rules

Stop subclustering or figure expansion when no stable solution exists, branch evidence remains non-discriminatory, biological N cannot support the target claim, or additional plots cannot change the manuscript decision.

## Verification

Before candidate delivery, assert:

- primary eligibility was computed exactly from the prespecified rule;
- diagnostic fallbacks cannot carry unqualified biological identities;
- all final labels map one-to-one to partitions and include competing-rule review;
- captured denominators and biological N appear beside every composition claim;
- no technical resampling is described as replication/significance;
- source tables reproduce every displayed value and label;
- the report states the strongest supported conclusion and the decisive missing evidence.
