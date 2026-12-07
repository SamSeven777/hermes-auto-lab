# Mesmer tiled TMA-core execution

## Trigger
Use this pattern when a validated Mesmer crop must scale to one or more approved Xenium TMA cores.

## Non-negotiable sequence
1. Treat approved core rectangles as immutable inputs. Combine manifests and fail unless exactly the expected unique approved cores are present.
2. Generate and archive a half-open tile manifest before GPU submission. Record tile size, overlap, core bounds, tile bounds, and non-overlapping ownership/core windows. A large core set can contain thousands of tiles; report the actual count before scheduling.
3. Do **not** submit independent tile inference as a production segmentation. Cells crossing tile boundaries must be reconciled.
4. Run one complete core pilot first:
   - compute-node OME extraction and separately normalized YXC tile preparation;
   - persistent Mesmer model inference across every tile of the core (avoid model construction per tile);
   - overlap-aware stitching with globally unique labels;
   - output/integrity checks; only then scale the remaining cores.
5. Submit stitching with `afterok` dependency on the corresponding tile-inference job. Never allow a stitch job to run after failed or incomplete inference.
6. Stage each core and atomically promote only after its tile count, required outputs, `_SUCCESS`, label shape/dtype, and nonzero label count agree.

## Runtime split
When a legacy DeepCell container cannot reliably read Xenium OME pyramids, separate concerns:
- use a maintained Xenium analysis environment for OME/Zarr extraction and image normalization;
- serialize prepared `float32` YXC inputs with coordinate metadata;
- bind those files into the pinned Mesmer container solely for inference.

Validate the packaged model by constructing Mesmer and running a real crop inference. Import success alone is insufficient. Capture GPU, runtime/model versions, image hash, and source/config checksums at job start.

## Technical caveats
- If a TensorFlow image is older than the allocated GPU architecture, initial PTX/JIT compilation can be much slower than ordinary inference. Confirm GPU initialization and continued application progress before calling the job stuck.
- Per-tile normalization can introduce visible seams and inconsistent boundaries. Use deterministic core- or region-level sampled robust ranges and record them in metadata.
- A centroid-based comparison to native Xenium cells is a technical count check only; it is not a one-to-one mask comparison or biological validation.
