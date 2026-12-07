---
name: scientific-evidence-synthesis
description: "Use for literature-grounded technical scientific answers."
version: 1.0.0
metadata:
  hermes:
    category: research
    tags: [evidence-synthesis, primary-literature, patents, chemistry, biomaterials]
---

# Scientific Evidence Synthesis

## Purpose

Produce concise, traceable answers to technical scientific questions by separating direct evidence from analogy, proposal, and uncertainty. Use for literature-grounded mechanism, chemistry, biomaterials, pharmacology, and translational questions that are not manuscript audits.

## Evidence hierarchy

Prefer, in order:

1. Primary papers with accessible methods or supporting information.
2. Primary structural, analytical, or mechanistic studies.
3. Patents with worked examples and characterized compounds.
4. Reviews as maps to primary sources, not as sole support for detailed chemistry.
5. Reasoned proposals, explicitly labeled as such.

A source about the same pathway is not necessarily evidence for the same payload, scaffold, attachment site, or material.

## Workflow

1. **Define the exact claim.** Record the named molecule, material, bond type, biological target, and requested outcome.
2. **Search broadly, verify narrowly.** Use reviews to identify candidate precedents, then inspect the primary article, methods, supplement, or patent examples.
3. **Resolve identity before citing.** Confirm whether the reported reagent is the exact molecule, a close analogue, a different agonist in the same pathway, or merely one item in a broad claim list.
4. **Classify each precedent:** direct worked example; close chemical analogue; platform/architecture precedent; noncovalent formulation precedent; patent proposal without an enabling example; or inference/untested design.
5. **Interrogate the bond.** Distinguish covalent bonds from coordination, adsorption, electrostatic complexation, encapsulation, blending, and supramolecular assembly.
6. **Extract operational detail.** Capture attachment site, polymer handle, linker, coupling reaction, purification, loading assay, release conditions, and biological controls.
7. **Check the supplement.** Main-text abstracts often collapse important distinctions. Supporting information may reveal that the payload differs from the headline shorthand or comparator.
8. **Build an evidence boundary.** State what is demonstrated, what is transferable by analogy, and what still requires experimental validation.
9. **Decompose biological inference levels.** Separate mature-cell state/function from absolute output/flux and from lineage/fate. Frequencies, marker shifts, pseudotime, velocity, knockout dependence, or mature-cell accumulation do not establish flux or ancestry.
10. **Subtract nearest neighbors from novelty.** Search the exact construct–endpoint intersection and each component separately (same payload, carrier, pathway, route, tissue, distal mediator, output axis, and safety context). State novelty as the smallest unresolved gap to test; do not convert an unmeasured intersection into a priority claim.
10a. **Close answered directions explicitly.** If primary literature already demonstrates the proposed functional endpoint (for example, STING-associated cDC1 antitumor activity) and direct project evidence shows no change in the proposed composition endpoint (for example, unchanged cDC1/cDC2 number or ratio in knockout versus WT), do not keep generating adjacent cDC endpoints as novelty. Mark the direction background/control-only and redirect to a genuinely unresolved mechanism.
10b. **Do not create false cell-class dichotomies.** cDCs are myeloid APCs with endocytic/phagocytic capacity; do not treat “cDC” and “phagocyte” as mutually exclusive. Compare named compartments directly (cDC1, cDC2, macrophage, monocyte, etc.) and distinguish uptake, release, target engagement and function.
11. **Record exact claim routes.** For major claims capture figure/panel, supplementary or extended-data route, methods section, DOI/PMID/PMCID, and governed local object/hash when applicable. A DOI identifies a source but may not be a sufficient claim route.
12. **Return the requested format.** For concise notes, lead with the bottom line, organize by design decision, attach DOI/source links inline, and flag uncertainty at sentence level. For project evidence maps, pair the narrative with a machine-readable claim table containing allowed wording, prohibited inference, contradiction/gap, and required resolution.

## Polymer–payload feasibility briefs

For questions asking whether a defined polymer conjugate can be made from a native multifunctional payload, split the material definition before assessing feasibility:

1. polymer formed in the presence of the payload (for example, anionic polymerization of MMA); and
2. preformed functional polymer or copolymer used for post-polymerization coupling.

Do not transfer evidence between these interpretations. Explicitly separate exact payload, positional attachment, carrier architecture, bond class, release trigger, and released-species identity. A selective small-molecule hydroxyl-functionalization precedent is direct only for that payload chemistry; antibody or other carrier conjugation is a platform/architecture proxy, not polymer proof. Polymer–agonist examples with a different agonist are direct for the polymer architecture but only proxy for payload compatibility.

For anionic polymerization compatibility, classify absent payload-in-polymerization data as unknown rather than safe/compatible. Record the exact initiator/counterion/solvent and whether the payload's phosphate, hydroxyl, salt, and coordinating groups were actually present. If the source only supports a preformed functional methacrylate route, label that plausible and do not infer a single regioisomer or product for an unprotected multifunctional payload.

When the user requests a planning-only brief, avoid execution, purchasing, synthesis, safety, or FTO language. Include an owner, limitations, next owner, exact DOI/URL routes, and a machine-readable claim table when the report has multiple evidence classes. Register additive, versioned artifacts and validate the table with a standards-compliant TSV/CSV parser, unique claim IDs, required route fields, and source-identity hash checks. If an SI URL is exact but retrieval fails, report URL identity as verified and SI bytes/hash as unresolved; do not silently treat the main article as full SI verification.

See `references/polymer-payload-feasibility-briefs.md` for the reusable claim schema and evidence-boundary checklist.

## Governed polymer-scaffold evidence addenda

For an additive evidence addendum on a named UPS/polymer system, resolve the carrier identity before discussing conjugation feasibility. Record the exact repeat-unit monomer, backbone-forming functionality, pendant functional group, block/comonomer architecture, end-group provenance, and what the source actually calls the material. Do not infer that an ionizable tertiary amine is an orthogonal post-polymerization payload handle. Distinguish micellar/ionic loading, encapsulation, adsorption, and pH-triggered dissociation from a covalent polymer–payload bond and from covalent linker cleavage.


For conceptual permanent-tether versus cleavable exact-native-release branches, keep the branches chemically distinct. A permanent tether can be a comparator but cannot support a free-native-payload release claim. Exact-native release requires the released molecule to retain native connectivity and no linker-derived atoms; pH-dependent nanoparticle dissociation is not proof of covalent cleavage. Include source-route identity limitations, owner/next-owner handoff, and an explicit no-execution fence in planning-only artifacts. In governed projects, register additive reports in the artifact TSV when project standards require, and validate UTF-8 readability, required sections, TSV column widths/unique IDs, control-character absence, path existence, and registry checksum parity after the final edit.

## Patent discipline

- A patent that lists a molecule among hundreds of payloads or a polymer among hundreds of carriers is not a worked example.
- Prefer patents containing synthetic examples, analytical characterization, loading/release data, or biological testing of the claimed combination.
- Identify the family publication and priority date when relevant.
- Describe unworked embodiments as `claimed`, `proposed`, or `enabling disclosure`, not `demonstrated`.

## Chemistry and biomaterials discipline

- Name the actual reactive functional groups on both partners.
- State whether coupling is expected to be site-selective; if not, recommend protected synthesis or analytical separation rather than implying a single product.
- For prodrugs, distinguish release of the native molecule from release of a linker-bearing remnant.
- For polymer conjugates, require evidence that free payload was removed and that association survives conditions that disrupt noncovalent binding.
- Separate chemical identity/loading assays from functional assays. Neither substitutes for the other.
- Treat a macromolecule-bound ligand as inactive until steric compatibility or release-mediated activity is demonstrated.

## Minimum validation framework

### Chemical

- Small-molecule intermediate: LC/UPLC, HRMS or MS/MS, and appropriate NMR; include heteronuclear NMR when the bond involves phosphorus or another diagnostic atom.
- Polymer conjugate: degree of substitution, residual free payload, SEC/GPC where meaningful, orthogonal spectroscopic evidence, and mass balance.
- Release: time course in relevant buffer/serum/enzyme/redox conditions with LC-MS confirmation of the exact released species.

### Biological

- Free payload at matched molar equivalents.
- Blank carrier.
- Physical mixture or encapsulated comparator.
- Cleavable versus noncleavable conjugate.
- Target-null, pathway-null, or orthogonal pharmacologic control.
- Viability and uptake/trafficking controls where delivery is central.
- Species or genotype coverage when receptor polymorphism matters.

## Output language

Use explicit labels:

- **Demonstrated/direct:** the exact construct, intervention, compartment, and endpoint were measured.
- **Supported by close analogue/proxy:** chemistry, architecture, pathway, or a neighboring compartment is informative, but the exact claim was not tested.
- **Plausible proposal:** chemically or biologically reasonable, not directly evidenced.
- **Unmeasured:** the qualifying endpoint was not found in the inspected routes; this is not proof that no report exists anywhere.
- **Unsupported:** the available readout cannot establish the proposed inference level.
- **Contradictory/context-limited:** credible evidence differs by route, dose, duration, genotype, compartment, formulation, or denominator.
- **Uncertain:** source identity, attachment site, product structure, or biological consequence could not be verified.

Avoid converting `conjugated` in a paper title into `covalently conjugated` without checking the methods.

## Reference notes

- `references/chemistry-biomaterials-conjugation-evidence.md` — payload identity checks, bond-class distinctions, supplements/patents, and validation lessons from cyclic-dinucleotide/polymer research.
- `references/probe-claim-novelty-gap-maps.md` — inference levels, nearest-neighbor subtraction, claim-table schema, contradiction audit, exact-route standards, and governed-project completion for mechanistic probe evidence maps.

## Completion boundary

The answer is complete when every major recommendation has an evidence class, exact claim routes support key claims, direct and noncovalent formulations are separated, uncertainties and contradictions are visible, biological state/output/fate levels are not conflated, novelty is reduced to the smallest unresolved intersection without priority overclaim, and the proposed validation can distinguish chemical success, exposure, target engagement, output/flux, and biological activity. In governed projects, the narrative/table artifacts must also be validated, hashed, registered, and handed off with limitations and next owner.

## Machine-readable artifact and post-edit validation

For governed evidence packages, generate CSV/TSV tables with a standards-compliant writer or explicit quoting—not hand-joined comma strings—because commas in route descriptions silently change column counts. Validate the exact header, row count, unique claim IDs, allowed evidence-class vocabulary, required route/source fields, and native-versus-analogue labels. Treat the validation JSON as a derived audit record: regenerate it after every report/table/handoff edit so recorded hashes match the final bytes. Run a final focused verifier after all edits that reopens the JSON, table, report, source identity/hash, and handoff acknowledgement; use a cleaned temporary verifier and label this ad-hoc unless a canonical suite exists. If an SI URL is exact but its local bytes are unavailable, record URL/PMCID identity as verified while explicitly leaving SI byte/hash verification unresolved.

## Completion boundary refinement

The final validation must run after the last artifact and handoff edit, not only before handoff updates. A package is not fully verified when its narrative/table checks pass but its handoff or recorded hashes are stale.

## PI-correction reconciliation addenda

When a PI supplies an authoritative current-system correction that conflicts with prior planning language or broad paper terminology, create an additive, versioned reconciliation artifact rather than silently editing earlier reports. Keep four evidence classes visibly separate: (1) PI-reported current-system fact; (2) paper-reported formulation terminology; (3) direct evidence for covalent versus noncovalent association; and (4) unresolved/unverified items. State the PI fact as governing project evidence without upgrading it into unmeasured chemistry or route evidence.

For carrier–payload formulations, explicitly preserve paper terms such as loaded, encapsulated, micellar, ionic, associated, dissociated, or released; do not translate them into covalent PDC, stable co-delivery, IV feasibility, systemic stability, or exact covalent cleavage without direct evidence. If components dissociate under the relevant matrix, prohibit co-delivery language. Do not extrapolate intratumoral or water-phase formulation behavior to an IV/systemic probe. Treat these as stop conditions, not optional caveats.

If the correction changes a two-branch covalent rationale, assess each branch separately: a permanent tether requires intact covalent identity and exclusion of free/displaced/noncovalent payload; an exact-native-release branch requires pre-release integrity, separation of pre-existing free payload, exact released-species identity, linker-remnant exclusion, and mass balance. Neither branch inherits evidence from a noncovalent formulation, and activity or total payload signal cannot substitute for species identity.

For governed projects, preserve prior artifact bytes, register only the new report in `00_project/ARTIFACTS.tsv` when required, compute the report hash after final edits, and validate UTF-8 readability, registry column count, unique artifact ID, path existence, registry hash parity, required wording controls, and no-execution language. See `references/pi-correction-reconciliation-addenda.md` for the reusable structure and validation checklist.

## Pitfalls

- Citing a pathway-related agonist as if it were the requested molecule.
- Treating coordination to a metal node as an organic covalent bond.
- Calling electrostatic loading or dialysis-resistant adsorption a conjugate without bond evidence.
- Relying on an abstract when the supplement identifies a different payload.
- Treating a patent's Markush list as experimental proof.
- Proposing random coupling to a multifunctional nucleotide without discussing regioisomers.
- Reporting loading by one indirect assay without measuring residual free payload.
- Assuming intracellular uptake proves cytosolic delivery or target engagement.
