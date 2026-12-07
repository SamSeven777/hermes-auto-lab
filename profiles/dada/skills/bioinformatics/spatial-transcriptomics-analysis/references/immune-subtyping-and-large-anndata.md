# Immune subtyping and large joint AnnData: reusable notes

## Immune subtype workflow under parenchymal/tumour transcript background

1. Establish broad tumour/parenchymal/stromal/immune compartments first using multi-gene panels.
2. Define immune candidates from coherent lineage evidence; do not gate on a single CD45/PTPRC-like gene.
3. Preserve raw counts. Quantify liver/tumour program scores per immune candidate; background signal can arise from segmentation, boundary assignment, or ambient transcripts and should not be blindly subtracted.
4. For immune-only PCA/HVG/neighbors, exclude high-abundance parenchymal/tumour markers from the *feature set*, not from stored raw counts.
5. Name fine subtypes only when panel-supported marker evidence and a compatible reference agree. If evidence is weak, use `*_unresolved` / `Immune_ambiguous`.
6. Do not use spatial localization to assign immune subtypes when the tissue context cannot distinguish them. Spatial context can still be reported later as descriptive validation.

## Joint atlas versus therapy cohort

- A global joint atlas supports a shared broad-label vocabulary across all samples with the same measured panel.
- Sample/cluster enrichment is descriptive. It is not proof of sampling bias, artifact, or biological enrichment without independent replication and supporting evidence.

## Large AnnData pitfalls and fixes

| Problem | Durable fix |
|---|---|
| Need lossless merge after validated matching genes | Verify feature identity/order first, then use AnnData `join='inner'`; assert expected `n_vars` after concatenation. |
| `write_h5ad` fails because `obs` index name conflicts with an `obs` column | Set `adata.obs.index.name = None` (or a distinct safe value) before writing; run a small write/reopen smoke test first. |
| Whole-node job uses few CPUs | Set BLAS/NumExpr/Numba thread variables plus `numba.set_num_threads()` and `sc.settings.n_jobs`; use `sstat` to check actual CPU use. |
| Sparse randomized PCA is slow on very tall matrices | Benchmark Scanpy `covariance_eigh` PCA on a representative compute-node subset. |
| Long job fails near final output write | Save/reopen checkpoints after major stages where feasible; make step-progress logging explicit. |

## Plot-review rule

Every annotation/gating plot must be visually checked before downstream biological interpretation. Correct legend overlap, ambiguous panel labels, or missing annotations before presenting a figure as a review or final artifact.
