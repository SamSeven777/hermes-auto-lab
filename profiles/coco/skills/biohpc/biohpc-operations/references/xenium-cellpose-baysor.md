# Xenium Cellpose → Baysor: reusable execution notes

## Data contract

1. Cellpose boundary input must contain ordered vertices per object in morphology image pixels, e.g. `object_id`, `region`, `vertex_index`, `x_px`, `y_px`.
2. Read `pixel_size` from `experiment.xenium`; Xenium transcripts and native boundary Parquet use microns.
3. Convert the Cellpose vertices to a Parquet boundary prior:

```text
cell_id:string, vertex_x:float32, vertex_y:float32, label_id:int64
```

4. Validate prior row/object counts and compare converted coordinate bounds with the native Xenium `cell_boundaries.parquet` bounds. This catches pixel-vs-micron errors before Baysor.

## Official C++ Baysor path

- Source: `kharchenkolab/Baysor`, C++ branch.
- Verify the CLI on a compute node: `baysor --help` and `baysor run --help`.
- Use `experiment.xenium` as the main input and a boundary Parquet as the optional prior.
- The supplied `configs/xenium.toml` maps `x_location`, `y_location`, `z_location`, `feature_name`, and `qv`.
- For a 2D Cellpose prior with 3D transcript coordinates, use `--force-2d`.
- For large 5K-style Xenium datasets, the official C++ documentation recommends `--cluster-method louvain --n-clusters 10` as a starting point.

## Safe execution order

1. Validate the official binary/branch and inspect current upstream issues/releases before considering any local source change.
2. Convert one complete-region Cellpose prior and validate coordinate/schema contracts.
3. Run Baysor on a bounded spatial crop using that exact binary and prior; confirm all expected legacy outputs are non-empty. Treat this only as interface validation, not proof that full-scale memory use is safe.
4. Inventory natural disconnected units (FOVs, TMA cores, ROIs) and transcript counts. If a Region contains separate TMA cores, prefer one task per core over one task per Region or arbitrary grid tiles.
5. Validate the core/FOV workflow against a successfully completed full Region when available, including transcript coverage, cell/polygon counts, distributions, and edge behavior.
6. Submit a restartable array with explicit per-unit priors, globally prefixed cell IDs, staging, and atomic promotion. Use overlapping Sopa patches plus conflict resolution only when natural units are unavailable.
7. Promote only after `segmentation.csv`, `segmentation_cell_stats.csv`, `segmentation_polygons_2d.json`, the count matrix, params, and log are non-empty and internally consistent. Compare assignment rows to the configuration-retained input count, not blindly to raw Parquet rows.

## Large-data failure interpretation

- `vector::_M_default_append` is not by itself proof of physical-memory exhaustion. Confirm OOM only with scheduler/cgroup/kernel evidence.
- Flags that skip NCV/local-color output do not fix an earlier confidence/noise-estimation failure.
- A source patch that passes a small crop but fails the full dataset is not validated and should not be retained as a solution.
- See `references/baysor-large-xenium.md` for upstream issue guidance, Sopa, and TMA-core merge checks.

## Resource pattern

For a full CPU node, use `--exclusive --mem=0`, set `--cpus-per-task` to the node CPU count, and export `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, and `MKL_NUM_THREADS` from `SLURM_CPUS_ON_NODE`. Run heavy environment creation, compilation, conversion, and analysis on BioHPC nodes rather than through a workstation CIFS mount.
