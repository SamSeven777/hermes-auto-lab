# Metadata-only registration when full-text PDF retrieval is blocked

Use this path when bibliographic identity is verified but a PDF cannot be legally and technically validated.

1. Resolve DOI and canonical metadata with Crossref, then cross-check the publisher landing page and a repository record (for example PubMed Central/Europe PMC).
2. Try legal OA full text. If the publisher returns bot/challenge HTML or a repository PDF endpoint returns HTML/404, do not register it as a PDF. Inspect the first bytes (`%PDF-`) and EOF before accepting any file.
3. If a trustworthy XML/full-text endpoint succeeds, preserve it as retrieval evidence, but keep the catalog source observation `metadata-only`; XML is not a PDF object and must not satisfy PDF validation.
4. Build a one-row `libraryctl` JSONL manifest with `pdf`/`pdf_sha256`/`pdf_bytes`/`pdf_magic_ok` omitted, `state: metadata-only`, an explicit `reason`, and an `issues` field that records the blocked or unresolved PDF route. Include repository accession and XML path in provenance/raw manifest fields when supported.
5. Run `validate-manifest`, then ingest into the canonical catalog. Enrich author and accession tables only from the verified metadata source; do not create project membership unless explicitly requested.
6. Reopen the paper record and run the catalog audit. A future verified PDF is a successor version observation, not an overwrite of the metadata-only observation.

This preserves bibliographic completeness and traceability without converting an HTML challenge page or unverified repository response into a fake PDF. Example session evidence: DOI `10.1021/acscentsci.3c01122`, PMCID `PMC10755847`, Europe PMC XML, and manifest state `metadata-only`.
