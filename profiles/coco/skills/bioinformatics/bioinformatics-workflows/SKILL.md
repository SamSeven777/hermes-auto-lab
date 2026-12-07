---
name: bioinformatics-workflows
category: bioinformatics
description: Umbrella skill for building, evaluating, and maintaining reproducible bioinformatics data workflows across HPC and cloud, with emphasis on modular pipeline design, containerization, logging, and error handling.
version: 0.1
authors:
  - Coco
---

# Bioinformatics Workflows (Umbrella)

This class-level skill codifies best practices for designing, implementing, testing, and maintaining bioinformatics data workflows. It covers modular design, reproducibility, data provenance, logging, error handling, and interactions with HPC environments (e.g., SLURM), containers, and data formats common in Xenium-type analyses.

## Objectives
- Provide a reusable pattern for composing pipelines from discrete steps (ingest, preprocess, QC, analysis, visualization, archiving).
- Promote reproducibility with versioned configs, containerized steps, and environment capture.
- Ensure robust I/O handling, validation, and clear error reporting.
- Guide when to use containers, HPC resources, and local compute.

## Core Principles
- Modularity and composability
- Idempotence and traceability
- Clear interfaces and contracts between steps
- Ground truth logging and metadata capture
- Minimal hard-coded paths; parameterize base directories

## Pattern of Use (high-level workflow)
- Define a pipeline skeleton with explicit steps and data contracts
- Implement each step as a small, testable unit
- Create a minimal orchestrator that wires steps, passes parameters, and logs provenance
- Validate at every stage; fail fast with actionable errors
- Package reproducible environments (conda/containers) and capture environment + data versions

## Pitfalls and Hardening
- Overly brittle path handling; always validate inputs and outputs
- Silent failures in logging; ensure structured logs and checkpoints
- Not pinning software versions; prefer explicit versions in configs
- Assuming absolute paths; parameterize base directories
- Relying on ephemeral HPC scratch spaces without archiving results
- For long-running HPC workflow steps, do not mark the step complete until `sacct`/`squeue`, final `_SUCCESS`/summary files, and application logs agree. If the user will notify when mail arrives, stop active waiting but leave an explicit verification checklist for the return turn.
- Report suspicious-but-nonfatal observations directly (e.g. repeated empty-tile messages) and then validate whether downstream progress/output resolves the concern; do not hide or overstate them.

## Signals for updates
- Framing, verbosity, or tone preferences from users
- Corrections to workflow patterns, steps, or tooling
- Emergence of new best practices (containers, Snakemake/Nextflow integration, etc.)

## Extension Mechanisms
- Add new sub-skills or umbrella branches under this umbrella
- Link to session-specific references and templates via references/, templates/, scripts/

## References
- References: references/session-notes.md

## Evidence and References
- See references/session-notes.md for session-specific guidance and decisions from prior runs.

---

This umbrella is designed to be extended; each extension should add a short note in this file and a corresponding references file as needed.
