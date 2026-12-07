# cDC1 localization and T-cell function under cDC1-STING perturbation

Use this pattern when cross-sectional Xenium data are asked to answer whether treatment increased cDC1 “migration” into tumour and why tumour T cells may persist without effective killing.

## 1. Never equate observed tumour fraction with migration

Cross-sectional spatial data cannot observe trajectories. Prefer **tumour localization**, **representation**, **recruitment**, or **enrichment**. Migration remains a hypothesis requiring time-resolved/lineage-tracing/adoptive-transfer evidence.

For every mouse, report all of the following:

1. `cDC1 / all reviewed cells` separately in tumour and normal compartments.
2. `cDC1 / non-ambiguous immune cells` separately in tumour and normal compartments.
3. `tumour cDC1 / (tumour cDC1 + normal cDC1)`.
4. Absolute cDC1 counts and every denominator count.
5. Boundary/mixed and unassigned cDC1 counts separately; never silently place them in tumour or normal.
6. Tumour/normal tissue coverage.

A useful coverage diagnostic is:

```text
cDC1 tumour enrichment vs all-cell coverage
  = [tumour cDC1 / (tumour cDC1 + normal cDC1)]
    / [tumour all cells / (tumour all cells + normal all cells)]
```

Interpretation:

- `>1`: cDC1 are represented in tumour more than expected from all-cell coverage.
- `≈1`: cDC1 distribution is proportional to sampled tumour coverage.
- `<1`: relative tumour underrepresentation.



## 2. Treatment comparison checklist


- absolute and fold change in tumour cDC1/all-cell percentage;
- absolute and fold change in tumour cDC1/immune percentage;
- change in within-cDC1 tumour fraction;
- change in coverage-adjusted enrichment;
- total tumour+normal cDC1 count;
- number of mice and target-cell N per compartment.

Agreement across the first four metrics supports treatment-associated tumour localization. It still cannot distinguish migration from recruitment, retention, survival, local proliferation, tumour shrinkage, or sampled-area changes.

## 3. cDC1 identity/function and T-cell state are separate axes

When cDC1-intrinsic STING is perturbed, analyze cDC1 and T cells jointly but separately:

### cDC1

- identity: `Xcr1`, `Clec9a`, `Irf8`, `Flt3`, with panel-supported additions such as `Id2`/`Tlr3`;
- downstream type-I IFN response;
- antigen presentation/cross-presentation;
- NF-κB/inflammatory programs.

### T cells

Use a strict marker-supported T-cell population. Report:

- tumour and normal counts;
- T/all-cell and T/immune percentages;
- within-T tumour fraction;
- tumour enrichment relative to tissue coverage;
- activation/costimulation;
- cytotoxicity;
- checkpoint/dysfunction;
- naïve/memory;
- cycling.

T cells can remain physically present but lose cDC1-dependent priming/reactivation. Presence or cycling alone does not establish tumour killing.

## 4. Require coherent cytolytic machinery

Do not infer productive killing from one granzyme or a weak cytotoxic module. Review constituent genes using normalized mean, percent detected, and pseudobulk CPM/log2FC.

A convincing terminal cytolytic interpretation should show coordinated evidence across genes such as:

- `Prf1`;
- `Gzmb` and/or other appropriate granzymes;
- `Fasl`;
- `Ifng`;
- activation/costimulation markers such as `Icos`, `Il2ra`, and `Tnfrsf9` where measured.

A GZMA-skewed increase with unchanged `Prf1`, reduced pseudobulk `Gzmb`, reduced `Fasl`, and loss of ICOS/IL2RA/4-1BB is not a coherent tumour-killing program.

Lower checkpoint genes are also ambiguous: they can mean less dysfunction, but they can also reflect reduced productive antigen engagement or reduced activation. Interpret them jointly with activation, costimulation, cytotoxicity, and cDC1 cross-presentation/IFN programs.

## 5. Mechanistic wording

Separate:

### Observed

- cDC1 abundance/localization;
- cDC1 STING/IFN/AP scores;
- T-cell abundance/localization;
- T-cell activation/cytotoxic/checkpoint/cycling genes.

### Hypothesis

Loss of cDC1 STING may reduce cDC1 maturation, type-I IFN, cross-presentation, and costimulation, leaving tumour-localized T cells poorly primed, insufficiently reactivated, or not tumour-antigen-specific.

### Not demonstrated by Xenium

- physical migration trajectories;
- draining-node priming;
- antigen specificity/TCR clonality;
- direct cytolysis;
- causal treatment/genotype effects without replicated mice.

Recommend replicated flow/IHC for XCR1/CD11c/MHC-II/CD80/CD86 and CD8/ICOS/4-1BB/GZMB/PRF1, tumour-reactive restimulation or killing assays, TCR clonality, and draining-node analysis.

## 6. Figure/table pitfalls

- Put exact percentages and N on or beside plots.
- Use `NA` for absent compartments.
- Export PNG and PDF and visually reopen both key plots.
- A gene can belong to several biological modules, but de-duplicate the **plot row order** before indexing a gene-effect table; otherwise duplicated genes can create malformed labels or overprinted program text.
- State whether heatmap columns are raw effects or column-scaled directions.