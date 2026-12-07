# 10x Multiome FASTQ contracts on BioHPC

Use this note when receiving demultiplexed 10x Chromium Next GEM Multiome ATAC + Gene Expression reads, validating Cell Ranger ARC inputs, or falling back to an explicitly authorized GEX-only path.

## Terminology: physical indexes versus FASTQ read names

- `P5` and `P7` are flow-cell adapter ends, not FASTQ read types.
- The Illumina `i7` index is normally **Index Read 1**, written as `I1` in FASTQ filenames.
- The Illumina `i5` index is normally **Index Read 2**, written as `I2` in FASTQ filenames.
- In Cell Ranger ARC 2.0.2 ATAC setup, the sample index is `I1`/i7 and the cell barcode is `I2`/i5 (`si_read, bc_read = ("I1", "I2")`). Say **“i5/Index Read 2 (I2)”** on first use; saying only “I2” can confuse users who think in P5/P7/i5/i7 terminology.
- An 8-bp sample index in a sequencing-center QC sheet or FASTQ header is not the 16-bp 10x ATAC cell barcode and must never be expanded, inferred, or synthesized.

## Intake contract

1. Freeze the sequencing-center sample/QC summary and an explicit prefix-to-biological-sample/modality map.
2. Inventory all FASTQ read types, not only R1/R2. For each ATAC sample-index prefix, verify the expected i5/Index Read 2 cell-barcode delivery or a documented equivalent that embeds the full 16-bp barcode in the header.
3. Verify vendor checksums, gzip integrity, exact sample membership, R1/R2 pairing, read lengths, and header structure.
4. Generate Cell Ranger libraries CSV `sample` values from the sequencing-center sample prefix before `_S#_L###`; retain the full FASTQ stem separately for exact file allowlisting.
5. Run `cellranger-arc count --dry` for every sample, then a real bounded one-sample pilot. A dry MRO proves argument parsing, not barcode-read usability.
6. If the real ARC pilot reports that no I2 FASTQ exists and no 16-base barcode is present in the header, block ATAC production and request corrected/redemultiplexed i5/I2 reads. Preserve the failure and exact header/file inventory.

## Explicit GEX-only successor

If the PI explicitly authorizes GEX-first processing while ATAC is blocked:

- Use Cell Ranger `count --chemistry=ARC-v1` for the GEX portion of Multiome data; enable intronic counting for nuclei when the registered design requires it.
- Keep ATAC blocked and visible. Do not imply that GEX-only processing completed the Multiome analysis.
- Process deep-delivery GEX independently unless the PI/Ram explicitly approves a shallow+deep merge. Before any merge, verify exact reference/feature identity and barcode compatibility.
- Compare deep and shallow feature IDs exactly and report filtered-barcode overlap descriptively; barcode overlap is compatibility evidence, not biological inference.
- Freeze filtered/raw matrices, metrics, web summaries, run provenance, and checksums; use atomic promotion only after sparse/integer/reopen checks pass.

## BioHPC tool and filesystem preflight

- Initialize the site profile/module environment and run targeted `module avail` first. If Cell Ranger is not exposed as a module, inspect approved BioHPC application roots (including site naming/case variants such as `cellrangerARC`) before concluding it is absent; validate the exact executable with `--version` and `count --help` on a compute node.
- On GPFS, generic inode reports can be nonsensical while Martian reports only a few free inodes. Disable `MRO_DISK_SPACE_CHECK` only after recording all of: byte capacity, GPFS-native quota state, a bounded many-file create/delete probe, and a real bounded pipeline failure isolated to the false inode report. Record the override rationale in every affected run.
- Keep all failed prep/pilot lineages immutable and issue additive workflow successors for wrapper or contract corrections.
