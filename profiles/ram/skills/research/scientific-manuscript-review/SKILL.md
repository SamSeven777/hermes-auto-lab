---
name: scientific-manuscript-review
description: "Use when auditing scientific manuscripts for evidence."
version: 1.4.1
metadata:
  hermes:
    category: research
    tags: [manuscript-review, evidence-boundaries, novelty, citations, journal-positioning, reproducibility]
---

# Scientific Manuscript Review

## Purpose

Produce a traceable, reviewer-style audit of a scientific manuscript's novelty, evidence boundaries, citations, reproducibility, and journal positioning. The review must distinguish what the data directly establish from what is inferred, merely consistent with, or still unmeasured.

Use this skill for biomedical, life-science, translational, and general scientific manuscripts. For drafting an ML paper from scratch, use the dedicated research-paper-writing skill instead.

## Core principles

1. **Claim strength cannot exceed design strength.** Population shifts, correlations, inferred trajectories, and pharmacologic sensitivity do not by themselves prove lineage, mechanism, necessity, sufficiency, conservation, or clinical translatability.
2. **Novelty is claim-level, not topic-level.** Compare each claimed contribution with the closest prior work, especially same-team, same-platform, preprint, conference, or companion studies.
3. **Identity requires orthogonal evidence.** A cell type, mechanism, or material identity should not rest on a single marker, assay, or computational annotation.
4. **Separate observation from interpretation.** Preserve useful data even when the headline interpretation must be narrowed.
5. **Unverified facts stay explicitly unverified.** Never turn a plausible clinical, regulatory, product-identity, or priority claim into fact without a retrievable source.
6. **Traceability is part of correctness.** Every major criticism should map to an exact quote or locator, figure/table, evidence artifact, and proposed repair.

## Workflow

### 1. Establish scope and governance

- Identify the canonical manuscript, supplement, cover letter, response letter, decision/reviewer materials, source tables, and data/code statements.
- When intake arrives as a mixed shared folder, inspect size first and separate manuscript documents from large raw sequencing/imaging data; copy only the PI-approved document scope, preserve excluded data as immutable pointers, and freeze selection exclusions plus checksum parity.
- Read project controls before analysis when working in a governed workspace.
- Treat submitted inputs as immutable. Write only additive, versioned reports unless the user explicitly asks for manuscript edits.
- Record durable source paths and SHA-256 hashes when available. Do not cite temporary extraction files in the final report.
- Do not infer canonical identity from `final`, folder numbering, or modification time alone. Reconcile hashes, cover-letter journal/date/title, combined-versus-text-only versions, and the PI's stated history.
- State which materials were absent; absence is not evidence that no decision or reviewer material exists.

### 2. Extract manuscript structure

Capture:

- title, abstract, final paragraph of introduction;
- each Results heading and its central claim;
- Discussion summary and limitations;
- figure and supplementary figure legends;
- methods affecting biological units, controls, timing, and statistics;
- data/code availability and competing interests;
- cover-letter novelty and translational statements;
- full reference list.

Use stable line, paragraph, page, section, figure, or table locators. Explain the locator convention in the report.

### 3. Build the claim-evidence map

For each core claim, record:

| Field | Meaning |
|---|---|
| Exact claim | Verbatim or tightly quoted wording |
| Location | Section/line/figure/table |
| Evidence | Experiment, cohort, analysis, or citation |
| Design class | Observational, perturbational, genetic, pharmacologic, lineage, functional, translational |
| Directness | Direct / inferred / proxy / unmeasured |
| Alternatives | Survival, proliferation, selection, batch, carryover, confounding, annotation error, etc. |
| Verdict | Supported / partially supported / unsupported / unverifiable |
| Maximal safe wording | Strongest sentence the current evidence permits |
| Repair | Experiment, analysis, citation, or wording change |

Keep activation, identity, mechanism, fate, function, and translation as separate claims even if the manuscript bundles them.

### 4. Apply evidence-boundary tests

#### Causal language

- `causes`, `directs`, `drives`, `determines`, `programs`, `required`, `sufficient`, and `indispensable` require explicit perturbational support and viable alternative explanations to be excluded.
- A knockout can establish dependence under the tested conditions, but not necessarily pathway specificity or the precise downstream mechanism.
- A single inhibitor rarely justifies pathway-specific causality without target engagement, toxicity/viability controls, and a second orthogonal tool.

#### Fate and lineage

- Population abundance, pseudotime, RNA velocity, trajectory inference, and marker progression do not prove ancestor-descendant relationships or fate conversion.
- Distinguish selective survival, proliferation, recruitment, maturation, and expansion of pre-committed clones from acquisition of a new fate.
- Strong fate claims generally need purified starting populations, clonal barcoding, genetic lineage tracing, or equivalent direct ancestry evidence.

#### Fixed-depth single-cell sampling and abundance

- Never equate a cell-type percentage among sequenced/QC-retained cells with absolute biological abundance. Library loading targets, recovery caps, enrichment, viability, capture efficiency, and QC make recovered-cell composition conditional on the sampling process.
- Keep separate: (1) absolute cells per biological unit; (2) source-material frequency from matched flow/cytometry; and (3) recovered-library composition. A capped event target can coexist with a large increase in absolute cell number.
- Expansion/depletion claims require independent denominators such as counting beads, volumetric cytometry, or matched total-live-cell and flow-frequency data, with stable sample/time-point mapping and biological replicates.
- Recovered-library fractions may describe composition or state only with explicit sampling caveats; they cannot by themselves confirm or refute an independently measured absolute-number trend.
- If a review made this mistake, withdraw the conclusion, preserve and supersede the old artifact, request a versioned specialist correction, and repair downstream plans that inherited it.
- Detailed audit and correction procedure: `references/single-cell-composition-versus-absolute-abundance.md`.

#### Cell or state identity

Require a coherent combination of:

- canonical positive and negative markers;
- genetic/developmental dependency;
- reference-atlas or transcriptomic concordance;
- defining functional assay;
- exclusion of plausible hybrid, activated, stress, or contaminant states.

Inflammatory activation can alter markers; one or two markers should usually be described as `-like` until identity is closed.

#### Function

- Distinguish pathway engagement from functional output.
- Distinguish antigen-dependent priming from direct evidence of cross-presentation.
- Distinguish local tumor suppression from vaccine mechanism, systemic immunity, memory, or clinical efficacy.
- Check whether residual stimulus, secreted factors, culture duration, maturation state, or unequal comparators can explain performance.

#### Translation and conservation

- A few healthy-donor ex vivo cultures are preliminary feasibility, not a conserved mechanism or clinically translatable strategy.
- Require product identity, donor structure, disease relevance, paired analysis, manufacturing feasibility, function, safety, and public clinical evidence before strong translational language.

### 5. Audit novelty

Create a prior-work overlap matrix:

| Dimension | Closest prior work | Current manuscript | Truly new? | Boundary needed |
|---|---|---|---|---|
| platform/reagent |  |  |  |  |
| biological system |  |  |  |  |
| mechanism |  |  |  |  |
| phenotype/identity |  |  |  |  |
| function |  |  |  |  |
| in vivo efficacy |  |  |  |  |
| human evidence |  |  |  |  |

Prioritize same-team and same-platform publications. If prior work already established activation, function, and efficacy, the new paper cannot repackage those as broadly novel merely by adding a developmental or ex vivo setting. Require the introduction, abstract, discussion, and cover letter to state the old-versus-new distinction explicitly.

### 6. Audit citations

Classify citation findings as:

- **Missing nearest-neighbor work** — omission distorts novelty or field context.
- **Claim-source mismatch** — citation is related but does not establish the sentence.
- **Tool citation weakness** — an application paper is used instead of the primary mechanism/validation source.
- **Overgeneralization** — a result under one protocol is written as a general field fact.
- **Metadata/format defect** — missing DOI, article number, pages, chapter title, or inconsistent naming.

Do not perform a superficial citation-count check. The question is whether the cited source supports the exact clause attached to it.

### 7. Audit methods and reproducibility

Check:

- biological versus technical replicate definitions;
- pooling, randomization, blinding, exclusions, and independent experiment days;
- paired versus unpaired donor designs;
- multiple-comparison control;
- unit and concentration plausibility;
- consistency of collection times across Results, Methods, and legends;
- vehicle, empty carrier, free payload, viability, carryover, and matched-state controls;
- data accession availability rather than placeholders;
- analysis code/scripts even when no novel algorithm was created;
- internal consistency of titles, product names, cohorts, and trial claims;
- sample × annotation recounts from delivered source tables as recovered-library composition checks, together with cells/nuclei loaded, target recovery, actual recovery, post-QC retention, enrichment, viability, and capture batch;
- independent total-live-cell, counting-bead, volumetric, or matched flow denominators for any claimed longitudinal expansion/depletion or absolute abundance trend;
- defining-marker and alternative-state queries against the differential-expression source table, rather than selected feature plots alone.

If recovered-library composition differs from a manuscript's absolute-number claim, do not declare a directional contradiction until the sampling/capture design and independent denominators are reconciled. Freeze the discrepancy, classify whether each quantity is absolute abundance, source-material frequency, or captured-event composition, and return missing source/count metadata to the scientific owner. A fixed-depth library can show a lower percentage while the absolute population increases.

### 8. Grade findings

Use three levels:

- **Fatal:** breaks the central claim, novelty boundary, submission integrity, or reproducibility; manuscript should not proceed unchanged.
- **Major:** materially changes interpretation, mechanism, or journal tier; requires new evidence or systematic downscoping.
- **Minor:** terminology, metadata, formatting, or local consistency issue that does not independently overturn the main conclusion.

Each fatal or major item must contain:

1. exact claim and locator;
2. evidence currently offered;
3. why it is insufficient;
4. strongest defensible replacement wording;
5. decisive repair path.

### 9. Choose the resubmission investment level

When the PI prioritizes minimum time and cost, do not reflexively recommend a large omics package. First define whether the objective is a fast specialty-journal submission or a high-tier mechanistic rebuild.

For the fast route:

- complete zero/low-cost integrity, statistics, source-data, code, figure, and claim-boundary repairs first;
- prioritize compact experiments that close identity/formulation/viability, purified-progenitor output, and defining function/carryover gaps;
- remove fate, lineage, conservation, vaccine, or translation language that still exceeds the design;
- accept that a smaller experiment package usually lowers the journal tier.

Treat paired RNA+ATAC as an identity/regulatory-state assay, not a substitute for ancestry evidence. Existing GEX FASTQ cannot supply ATAC information. Multiome alone cannot prove ancestor–descendant relationships, clone-resolved fate, enhancer causality, or selective expansion versus new fate. If fate remains central, purified starting populations plus validated lineage/clonal evidence have higher evidentiary priority than descriptive multiome.

Detailed decision tree and compact experiment package: `references/minimum-cost-resubmission-and-multiome.md`. Multiome-specific evidence tiers and feasibility gates: `references/multiome-as-manuscript-rescue-experiment.md`.

### 10. Position the journal

Base positioning on the evidence-to-claim gap, conceptual advance, independence from prior work, breadth, and human/mechanistic closure—not prestige aspiration.

Provide conditional tiers:

- journal fit with current evidence;
- fit after textual downscoping only;
- fit after specified decisive experiments.

When asked for a current shortlist or submission ladder:

- rank 5–7 realistic journals by fit × acceptance realism × speed, not prestige alone;
- identify fastest credible, balanced, optional higher-risk, and fallback targets;
- give separate first-choice and backup sequences for materially different experiment packages;
- explicitly accept or reject every journal named by the PI without forcing all of them into the shortlist;
- separate official facts (scope, publishing model, APC, published timing) from manuscript-specific judgments (fit and editorial risk);
- quote exact APCs only from current official pages, preserving currency, tax, article-type, and mandatory-versus-optional OA distinctions;
- quote turnaround only in the publisher's own terms. A median `submission to first decision` includes rapid editorial decisions and is not peer-review, acceptance, or publication time;
- if an official page is blocked, cite it, mark the exact cost/turnaround `unknown`, and do not substitute memory, aggregators, or anecdotes;
- avoid invented acceptance rates; use explained qualitative editorial-risk levels instead.

Detailed checklist and pitfalls: `references/evidence-backed-journal-shortlists.md`.

### 11. Produce and verify the report

For a translation-only successor of a governed scientific report, keep the canonical source and active pointer immutable; preserve ordered title/heading/bullet/prose units, sentence counts, numeric-token and panel-ID multisets, support/NA classifications, limitations, and claim strength. Produce an English-only parity audit, deterministic machine validator, checksum freeze, and scientific-owner handoff. Follow `references/additive-english-scientific-report-successors.md`.

Use `templates/traceable-review-report.md` as a starter. Include:

- executive verdict;
- source manifest and locator convention;
- fatal, major, and minor findings;
- claim-evidence-boundary matrix;
- novelty overlap matrix;
- citation audit;
- title/abstract/discussion/cover-letter corrections;
- journal positioning;
- prioritized P0/P1/P2 actions;
- explicitly unverified items;
- report path, version, size, and checksum.

Verify the saved file, headings, durable references, and input checksums before reporting completion.

## Completion boundary

A review is complete only after the versioned report exists, specialist ownership is explicit, inputs and hashes are listed, fatal/major/minor findings map to exact locators, and the report checksum is verified. Update artifact registries or project controls only when the governing contract and user authorization permit it; a report-only task must not modify controls. Before asynchronous specialist dispatch, reserve a unique semantic version and output path for every worker; never assign a later detailed review to an earlier rapid-review path. Before writing a requested versioned path, inspect any existing file and preserve output lineage rather than silently overwriting it. If an asynchronous path collision occurs, preserve both byte streams under distinct versions, restore the registered predecessor, register the successor additively, and supersede dependent synthesis artifacts before continuing. A preliminary user summary must be labeled preliminary when a specialist review is still pending.

## Pitfalls

- Do not equate a trajectory plot with lineage tracing.
- Do not let a transcriptional cluster label silently become a definitive cell identity.
- Do not use `conserved`, `translatable`, or `clinically promising` for preliminary donor or mouse evidence.
- Do not ignore the cover letter; it often contains the strongest and least supported claims.
- Do not cite temporary `/tmp` extraction paths in durable reports.
- Do not assume a filename marked `final` or a numbered folder is canonical; record the assumption and request confirmation when necessary.
- Do not silently treat pooled animals or technical wells as independent biological replicates.
- Do not report a placeholder accession as deposited data.
- Do not conflate a specific formulation's effect with a whole signaling pathway unless formulation controls support that generalization.
- Do not make the report only critical: preserve the strongest defensible positive result and state it clearly.

## Supporting files

- `references/biomedical-evidence-boundaries.md` — condensed examples and decision rules for lineage, identity, mechanism, translation, and same-platform novelty overlap.
- `references/biorxiv-preprint-evidence-briefs.md` — freeze versioned bioRxiv sources despite dynamic PDF metadata, inventory image supplements, build claim-level hypothesis context, and deliver it without expected-result bias.
- `references/descriptive-scrna-reanalysis-package.md` — dependency-light 10x Matrix Market reanalysis, retention/composition tables, immutable run packaging, marker summaries, abundance boundaries, and focused validation gates.
- `references/manuscript-folder-intake-and-evidence-audit.md` — mixed-folder intake, document-only immutable snapshots, canonical-version resolution, DOCX figure fallback, XLSX replicate probes, and specialist synthesis gates.
- `references/multiome-as-manuscript-rescue-experiment.md` — evaluate when joint RNA/ATAC strengthens identity or mechanism, when it still cannot prove fate, and how to design a replicate-aware rescue experiment.
- `references/minimum-cost-resubmission-and-multiome.md` — fast/low-cost rescue decision tree, compact identity/progenitor/function experiments, and the journal-tier tradeoff when multiome is omitted.
- `references/cost-constrained-resubmission-and-multiome-triage.md` — condensed route selection, Multiome evidence tiers, safe submission-to-closure lifecycle, and asynchronous specialist artifact-collision recovery.
- `references/evidence-backed-journal-shortlists.md` — live official-source verification, APC/turnaround caveats, ranked shortlists, and route-specific submission ladders.
- `references/additive-english-scientific-report-successors.md` — immutable-source English translation successors, structural/numeric/panel/classification parity, deterministic validators, checksum freeze, and scientific-owner handoff.
- `references/journal-ready-evidence-rewrite.md` — convert an audit into journal-facing title/abstract/introduction/discussion/cover letter with experiment placeholders, explicit prior-work boundaries, verified citations, policy checks, and promotion gates.
- `templates/traceable-review-report.md` — reusable report skeleton with claim and novelty matrices.
