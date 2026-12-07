# 10x Multiome intake and Cell Ranger ARC preflight

Use this pattern before full 10x Chromium Next GEM Multiome ATAC + Gene Expression execution.

## Input contract

1. Freeze the sequencing-center sample sheet/QC summary and an exact FASTQ allowlist.
2. Map each biological sample to its GEX and ATAC library prefixes. Keep the full FASTQ stem for file allowlisting, but use the sequencing-center sample prefix before `_S#_L###` in Cell Ranger ARC `libraries.csv`.
3. Require the complete modality-specific read structure. For Multiome ATAC, R1/R2 alone are insufficient: Cell Ranger ARC needs the I2 read containing the 16-base ATAC cell barcode, unless that barcode is authoritatively present in the expected header representation.
4. Do not confuse an 8-base ATAC sample index in the sequencing-center summary or FASTQ header with the 16-base cell barcode. Never synthesize I2 from the sample index.
5. Validate vendor checksums, gzip integrity, exact prefix pairing, and headers before production.

## Libraries CSV

For one biological sample, use one Gene Expression row and one row per delivered ATAC prefix:

```csv
fastqs,sample,library_type
/path/to/fastqs,L9005-0001-0001,Gene Expression
/path/to/fastqs,L9005-0001-0005,Chromatin Accessibility
```

The `sample` value matches the filename prefix before `_S<number>_L<number>`.

## Gated execution

1. Validate the exact `cellranger-arc` CLI and reference on a compute node.
2. Check byte capacity, filesystem-native quota, and small-file creation on the exact runtime filesystem.
3. Run `cellranger-arc count --dry` for every sample, but do not treat MRO generation as input-read validation.
4. Run a bounded real pilot using deterministic prefixes from one GEX and all matched ATAC libraries. The pilot must reach read parsing/sharding before full submission.
5. If the pilot reports no I2 FASTQ or no 16-base barcode in the header, classify the delivery as incomplete, stop full production, and request corrected/redemultiplexed I2 FASTQs from the sequencing center. GEX-only processing is a separate scope decision, not an automatic fallback.
6. Preserve failed-run provenance and do not promote partial pipestances.

## GPFS/Martian inode false positives

Only disable Martian's disk-space check after proving the apparent inode limit is not real with all of:

- ample byte capacity on the exact filesystem;
- filesystem-native quota showing no enforced user/fileset limit (or sufficient explicit quota);
- a bounded small-file create/delete probe;
- a bounded Cell Ranger pilot that isolates the failure to Martian's inode reporting.

Record `MRO_DISK_SPACE_CHECK=disable` and the evidence in every affected run. Never bypass a real inode/quota limit.

## Technical validation

After all samples complete, require non-empty web summaries, metrics, raw/filtered feature matrices, ATAC fragments plus index, and peaks; validate sparse integer/nonnegative matrices, exact sample membership, gzip integrity, barcode relationships, reference/tool hashes, and a checksum freeze before promotion.
