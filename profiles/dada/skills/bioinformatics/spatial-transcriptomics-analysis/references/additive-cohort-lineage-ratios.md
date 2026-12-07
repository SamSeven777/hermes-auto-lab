# Additive alternative cohorts and lineage-normalized immune ratios

## When to use

Use when the PI requests a presentation/trajectory cohort that differs from the locked focused-inference cohort—for example, reintroducing a previously excluded sample only to show a time-course or asking for immune-cell abundance relative to hepatocytes/HCC cells.

## Cohort discipline

1. Keep the historical focused cohort immutable.
2. Create a new versioned work package with an explicit cohort manifest and sample order.
3. State that the new display is descriptive and does not revise historical baseline/exclusion decisions.
4. Require every bar/table to retain the mouse/sample ID and numerator/denominator N.

## Ratio definition

Use a compartment- and lineage-matched denominator:

- normal: target immune cells / hepatocyte-like cells × 1,000;
- tumour: target immune cells / HCC-tumour-like cells × 1,000.


## Conservative numerator examples

### Strict CD8 T-like

- reviewed T-cell label;
- at least two of `Cd3d`, `Cd3e`, `Cd3g` detected in raw counts;
- `Cd8a` or `Cd8b1` detected.

### Conservative cDC1-like

When no cohort-specific DC subatlas exists for every requested sample:

- reviewed `cDC1_like` label;
- `Xcr1+` and `Clec9a+`;
- `Irf8+` or `Flt3+`;
- fewer than two detected macrophage-confounder genes from `Csf1r`, `Adgre1`, `Cd68`, `Mertk`.

Call this a marker-supported operational label; do not claim it replaces a more rigorous cohort-specific DC subatlas.

## Validation checklist

- Check every row is in the requested cohort and sample order.
- Recalculate every displayed value as `1,000 × numerator / denominator`.
- Assert `NE` whenever denominator = 0.
- Visual QA: labels identify both population and denominator, numerator/denominator is printed, NE is visibly distinct from zero, and labels are not clipped.
- For final delivery, use a temporary verification script that checks cohort membership, selected exact counts, arithmetic, NE handling, and PNG decoding/signature.

## Interpretation

Ratios are descriptive. They can change through immune-cell abundance, parenchymal denominator coverage, tumour burden, segmentation, or sampling. They do not demonstrate recruitment, migration, killing, or treatment/genotype effects with one mouse per condition.
