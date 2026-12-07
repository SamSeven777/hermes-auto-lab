---
name: chemical-biology-probe-contracts
description: "Use when defining chemical-biology probe contracts."
version: 1.1.0
author: Hermes Curator
metadata:
  hermes:
    category: lab
    tags: [chemical-biology, probe-contract, formulation, provenance, reproducibility, pk-pd]
---

# Chemical-Biology Probe Contracts

## Purpose

Create execution-neutral, machine-validatable contracts for chemical-biology probes before synthesis, purchasing, dosing, or biological execution. Separate literature-reported reference facts, current-batch measurements, planned fields, missing information, and authorization state. Make formulation identity, batch provenance, controls, exposure, distribution, pharmacodynamics, and safety interpretable without silently turning a planning artifact into an experimental protocol.

## Trigger

Use this skill when a project asks for exact probe/formulation identity, payload/carrier/linker metadata, stimulus-gated release, source and batch provenance, control inventories, PK, biodistribution, uptake, target engagement, cytokine/safety schemas, checksummed workflows, or reproducibility handoffs.

Do not use it to authorize synthesis, purchase, animal work, dosing, or release. Those require an independent approval artifact.

## Workflow

### 1. Read governance before science

Read the global project registry/state, project agent rules, root README, every control-plane artifact, input registry, relevant inbound handoff, and applicable workspace/handoff standards. Verify lifecycle, ownership, canonical root, active release, and authorization boundary before writing.

### 2. Resolve source identity without duplicating it

Register immutable source objects by canonical identifier, absolute object path, SHA-256, byte count, access mode, and evidence scope. Recompute the object hash. Reference central libraries instead of copying PDFs. Distinguish article, methods, supplement, patent, and lab records; do not assume a main article includes a separately published supplement.

### 3. Pass a value-and-question gate before designing chemistry

State the biological question that only the proposed probe can answer. Compare it against free payload, existing delivery systems, published pathway biology, and the project's own null/genetic observations. Do not rescue a literature-saturated or PI-rejected direction by renaming a mechanistic artifact, uptake pattern, or attractive circuit metaphor.

A viable probe must add a measurable interpretability capability—for example controlled native-messenger release, extracellular-versus-intracellular separation, degradation/transporter bypass, subcellular routing, pulse/recovery control, or an improved signal-to-toxicity window. Generic pathway activation, signaling markers, or efficacy alone are no-go for a chemical-biology novelty claim.

### 4. Use a provenance-bearing datum shape

Every material datum should carry `value`, `unit`, `status`, `source_ref`, `source_locator`, `method_ref`, and `reason_missing`. Allowed status should distinguish `reported`, `measured`, `planned`, `not_available`, and `not_applicable`. A null value requires a reason. A non-null reported/measured value requires a source. Literature values are reference evidence, never automatic current-batch specifications.

### 5. Define exact probe identity and formulation fields

Require:

- canonical name, aliases, construct class;
- carrier/polymer architecture, repeat units or molecular-weight distribution, pKa/transition behavior;
- linker full identity, bond class, attachment sites, and cleavage product;
- payload name, structure identifiers, theoretical/measured loading, assay, mass fraction, molar equivalent, residual free payload, and released-species identity;
- orthogonal identity/QC such as NMR, LC/UPLC-MS, UV/Vis, SEC/GPC, DLS/PDI/zeta, morphology, endotoxin/bioburden/osmolality when relevant;
- assembly solvent/buffer, concentrations, starting and endpoint pH, addition/mixing order/rates/times, temperature, purification, sterile processing, final vehicle/volume, storage/container/freeze-thaw history;
- release specification, deviations, and batch disposition.

Do not infer missing connectivity, attachment, purity, free payload, or release identity from shorthand construct names.

### 6. Encode stimulus gating as a truth table

For a two-input AND gate, require exactly four unique rows: OFF/OFF, OFF/ON, ON/OFF, ON/ON. Each row records exact input conditions, matrix, temperature, time, replicate unit and N, released fraction, released-species evidence, method, and source. Keep gate-state transition, linker cleavage, release quantity, exact species confirmation, mass balance, matrix stability, inhibitor controls, and predeclared leakage/ON-release/separation/precision criteria as separate fields. A chromatographic peak area alone does not prove native released payload identity.

### 7. Build controls as design records

At minimum include vehicle, active probe, free payload at explicitly matched molar equivalent, blank carrier, physical mixture or noncovalent-loading comparator, non-releasing/double-OFF construct, each single-gate construct, target/pathway loss-of-function, distal signaling control when mechanism requires it, and matched wild-type/littermate/vehicle/isotype controls.

For every control, record payload/carrier presence, gate state, route/vehicle matching, source/batch identity, blind label, equivalence basis, and deviations. Genetic/blockade controls additionally require species/background, allele or reagent, zygosity/clone, compartment, induction/dosing schedule, matched control, target-suppression verification, and source. A design field does not authorize acquisition or execution.

### 8. Separate exposure, distribution, uptake, PD, and safety

**Exposure/PK:** distinguish total payload, free/released payload, conjugated payload, and carrier/polymer or validated label. Record matrix, clock, standards, calibration, recovery, LLOQ/ULOQ, dilution, raw-file hash, and batch.

**Distribution:** predeclare required organs/compartments, collection time/site, perfusion, wet mass, input/recovery, processing/storage, and denominator. Preserve raw totals alongside normalized values.

**Sort-resolved uptake:** record panel, parent/live/singlet gates, marker definitions, compensation/unmixing, FMO controls, event count, purity, viability, extracellular quench/strip, autofluorescence, and both positive fraction and per-cell metric where valid.

**Target engagement:** keep phosphorylation/protein engagement, transcriptional response, and functional output as separate assay classes. Record epitope/site, clone/lot, fixation, total-protein normalization, positive control, stable gene IDs, panel chemistry, and denominator.

**Cytokines:** record exact analyte panel, matrix, processing clock, hemolysis, platform/lot, standards, LLOQ/ULOQ, and dilution.

**Minimal safety:** record clinical score, body weight, hematology, chemistry, and registered histology as interpretability gates, not proof of safety.

A label tracks only what its chemistry and stability validate. Carrier-label uptake is not intact conjugate, cytosolic release, or target engagement.

### 9. Deliver a reproducible package

Prefer a strict JSON Schema, valid planning template, machine-readable control inventory, source manifest, validator, tests, environment record, README, checksum manifest, report, and updated handoff. Keep raw data immutable and use stable design/run/subject/specimen/measurement/batch/control IDs.

Semantic validation should test the authorization fence, schema/instance validity, null-with-reason/source discipline, unique truth table, mandatory controls, tissues/compartments, assay classes, exposure molecular forms, cytokine/safety fields, specimen-reference integrity, source-object hash, checksum manifest, and registry shape.

### 10. Freeze in the right order

Finalize schema, template, controls, sources, validator/tests, README, and report; run tests; hash immutable payload files; write a non-self-referential checksum manifest; verify it; then update the recipient handoff and artifact registry. Report key artifact hashes plus the manifest path/hash. If handoff or registry changes after hashing, exclude them explicitly or regenerate dependent hashes.

When registering the package, re-read the complete artifact registry immediately before patching it: concurrent agents may have appended or changed rows since the last read. Treat line-number prefixes from paginated file readers as display metadata, not file content, and verify TSV column counts plus the new candidate rows after editing.

For a final focused check, create a temporary `/tmp/hermes-verify-*` script, compile changed Python files, load the schema/template, assert zero instance and semantic errors, assert the authorization fence and branch separation, run it, and remove it. Label this as ad-hoc verification; do not present it as canonical suite evidence.

## Interpretation boundary

Keep separate: formulation identity versus activity; carrier versus payload exposure; release versus target engagement; uptake versus cytosolic delivery; pathway engagement versus cell-intrinsic mechanism; biomarkers versus output/flux; output/flux versus lineage/fate; and minimal safety observations versus a safety claim. Route biological estimands/statistics/interpretation to the scientific owner and acceptance/release to project authority.



Treat antibody-conjugation chemistry as enabling precedent, not proof of polymer compatibility. Re-validate polymer handles, site selectivity, loading, residual free payload, assembly, cleavage, cytosolic access, exact released species and mass balance. A chemically stable conjugate may be biologically inactive; a stable attachment bond is not a release mechanism. Do not infer patent freedom-to-operate from using an endogenous messenger or changing the carrier.







### Anionic-methacrylate carrier boundary


### Salt-competitive formulation integrity and route boundary

For ionic, electrostatic, micellar, or otherwise noncovalent payload–polymer formulations, **water-phase assembly, nominal loading, particle size, or uptake does not establish physiological-medium integrity**. Before describing a formulation as co-delivery, systemic, IV-capable, circulating, or intact in vivo, resolve the payload molecular form in the actual salt/serum/plasma matrix and relevant observation window: polymer-bound/associated payload, free payload, competitively displaced payload, released payload, and degraded payload must be distinct fields.

Treat PI- or lab-reported material behavior as authoritative current-system evidence. If the formulation is salt-labile and payload is displaced, preserve the paper's wording (for example, loaded, encapsulated, associated, micellar) but prohibit upgrading it to covalent conjugation, physiological co-delivery, systemic stability, or IV feasibility. Intratumoral or local formulation behavior cannot be generalized to systemic delivery. Record the correction as a versioned decision/addendum rather than silently rewriting prior literature or contract artifacts.

A future covalent analogue is a **new material**, not a relabeling of the canonical noncovalent formulation. It must independently establish connectivity, residual free payload, competitive-displacement resistance, matrix integrity, and its own route-specific exposure before any systemic claim. For permanent-tether and cleavable-release branches, retain separate controls and species maps; neither can inherit salt-stability or delivery claims from the noncovalent parent formulation.

See `references/salt-competitive-formulation-integrity.md` for the evidence/claim-control pattern.

### Target-cell gate integrity and novelty closure

Before calling a stimulus-responsive probe an AND gate in a biological compartment, test whether the intervention itself changes one of the gate inputs. Polymer uptake by phagocytic myeloid/APC populations—including cDCs when they internalize the material—may induce stress/NRF2/NQO1 or alter pH/hypoxia. A cell-free or non-phagocyte truth table does not establish independent inputs in the target cell. Resolve the sequence uptake → trigger induction/activity → linker cleavage → exact released payload → proximal target engagement, with blank carrier, free payload, non-releasing controls and trigger inhibition/genetic perturbation where feasible. Classify the result as independent AND, sequential gate, self-activating/feed-forward system, or unresolved; do not retain AND-gated wording until the relevant cell-compartment test passes.

Before proposing a new biological endpoint, subtract exact published precedent and direct project constraints. If the literature already establishes the relevant antitumor cDC function and project data show unchanged cDC composition, close cDC abundance/ratio/lineage/antitumor expansion as novelty targets. Retain cDC only as background or control context unless a distinct, unmeasured chemical-biology question remains. See `references/nanoparticle-phagocyte-scope-reset.md` for the session-derived scope-reset pattern.

## Completion checklist

- Governance and authorization boundary recorded.
- Immutable source identity/hash verified.
- Exact schema and valid template exist.
- Controls are machine-readable and design-only.
- Exposure/distribution/uptake/PD/cytokine/safety are distinct.
- Schema and semantic tests pass.
- Absolute-path checksum manifest verifies.
- Report and handoff state limitations and next owner.
- Artifact registry is structurally valid and updated.
- No synthesis, purchase, dosing, animal execution, or release was implied.

## Pitfalls

- Filling unknown formulation values by analogy or construct-name expansion.
- Treating paper-reported values as current-batch release criteria.
- Omitting supplement identity while claiming exact synthesis or attachment.
- Comparing free payload across different routes without flagging route mismatch.
- Using label biodistribution as payload PK or release evidence.
- Treating uptake, pSTING, ISG, or cytokines as interchangeable endpoints.
- Calling a planning control inventory an approved experiment.
- Writing a checksum manifest that includes itself or hashing before final edits.
- Reporting only a directory hash when absolute file paths/hashes were requested.
- Updating a handoff without registering the artifact and validating registry shape.
- Treating a clever mechanism, circuit metaphor, or delivery artifact as a valuable project before subtracting published biology and asking what unique question the probe enables.
- Continuing to elaborate or rebrand a direction after the PI rejects its value; record the rejection, return the project to no-active-objective, and wait for a genuinely different question.
- Treating antibody-conjugation precedent, a different carrier, or an endogenous payload as automatic proof of polymer conjugation, novelty, or patent freedom-to-operate.

## Session-derived reference

For a worked AND-gated STING example, see `references/and-gated-sting-probe-contract.md`.
