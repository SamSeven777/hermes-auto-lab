# Deep-sequencing FASTQ intake on BioHPC

Use this pattern when a large sequencing delivery has finished copying to BioHPC but sample/library identity is not yet authoritative.

## Validation sequence

1. Keep the delivery in an additive staging root; never overwrite an accepted shallow or predecessor input.
2. Freeze the expected filename/size inventory from the immutable source or vendor manifest.
3. Confirm that no transfer worker remains active and that the destination has the exact expected allowlist, complete R1/R2 pairs, positive sizes, and expected total bytes.
4. Run full-byte validation on a BioHPC compute node, not through the workstation CIFS mount. For a large delivery, use one exclusive CPU node and derive parallelism from `SLURM_CPUS_ON_NODE`.
5. Validate independently:
   - vendor MD5 for every destination FASTQ;
   - `gzip -t` for every FASTQ;
   - bounded FASTQ record structure, sequence/quality equality, R1/R2 identifier parity, and observed read lengths for every pair;
   - SHA-256 freeze for every destination FASTQ.
6. Record scheduler identity/resources/exit state, exact workflow hashes, logs, validation JSON, and a run-bundle checksum manifest. Verify the run bundle both on BioHPC and after synchronization to the project record.
7. Register the byte set only as a candidate until its authoritative sample/library/modality mapping is accepted.

MD5 and gzip checks should stream all compressed bytes. FASTQ semantic structure may be sampled when full gzip integrity and full cryptographic digests already cover every byte; state the sample size and limitation explicitly.

## Fail-closed analysis preparation

Create a mapping contract keyed by delivery FASTQ prefix. Require canonical sample ID, biological sample ID, library ID, modality, genotype/source, chemistry, processor route, reference, source document, lifecycle state, and approver. The analysis preflight must return `BLOCKED` while any required field is absent or unaccepted.

Do not infer GEX versus ATAC, biological pairing, top-up relationships, chemistry, or sample identity from filenames, lane/sample numbers, read length, or directory names. Select and validate the processor only after the mapping is accepted:

- GEX-only Multiome reads may use a validated Cell Ranger GEX route appropriate to the chemistry.
- Joint RNA+ATAC requires matched accepted modality rows, Cell Ranger ARC, and an ARC reference.
- If the mapping changes the modality scope, register the amendment before processing.

Before a production Cell Ranger or ARC run, recheck byte capacity, inode capacity, and filesystem-native user quota on the exact runtime filesystem; generic free-space output is insufficient.

## Promotion boundary

A successful byte check does not authorize Cell Ranger or scientific analysis. Promote only after the mapping, route, reference, bounded dry run, output contracts, and recipient acceptance gates pass. Preserve the prior accepted analysis input unchanged and publish the deeper result as an additive successor.
