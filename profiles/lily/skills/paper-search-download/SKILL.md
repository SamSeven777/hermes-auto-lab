---
name: paper-search-download
category: research-tools
description: "Search for papers by DOI / title using Crossref, PubMed, arXiv; download the PDF; verify integrity; and update literature registry."
version: 0.2.0
author: Lily
license: MIT
---

# Paper Search & Download Skill

This skill provides a compact workflow to locate a paper by DOI or URL, download the original PDF, verify its integrity against a known SHA-256 hash, and register the paper in the literature registry.

## Capabilities
- Resolve DOI/PMID/title/URL using PubMed, Crossref, repositories, and publisher records.
- Use the Hermes host's UTSW campus IP for legitimate publisher institutional access.
- Handle publisher anti-bot pages with a real Chromium session rather than saving a 403 HTML page as a PDF.
- Download the version of record when the publisher grants access; otherwise try legal OA locations and report the limitation.
- Verify PDF magic, EOF marker, size, title/DOI match, and SHA-256.
- Record source URL, access method, verification date, provenance report, and artifact path.

## Prerequisites
- Internet access from the Hermes host; verify its public IP/PTR when institutional access matters.
- DOI, PMID, title, or publisher URL.
- Active project's literature path and registry. Resolve project lifecycle dynamically from `/srv/shared/project_registry.yaml` and project rules before every write; do not rely on a prior session's status.
- Preserve existing `/srv/literature/` artifacts. Never overwrite, delete, or relocate a suspect legacy file; create a verified replacement with a distinct filename and record both.

## Retrieval ladder
1. Verify metadata against PubMed/Crossref and the publisher landing page.
2. Try the publisher's original full-text/PDF link from the campus-network host.
3. If plain `curl`/`urllib` receives Cloudflare or other bot HTML, use `/srv/literature/tools/utsw_fetch/fetch.mjs`. It launches Chromium with stealth compatibility, opens the landing page from the UTSW IP, discovers PDF links, and fetches the PDF inside the same browser session so clearance cookies and institutional recognition persist.
4. Example:
   ```bash
   cd /srv/literature/tools/utsw_fetch
   node fetch.mjs --url 'https://doi.org/DOI' --out '/target/paper.pdf' --html '/target/source.html' --report '/target/provenance.json'
   ```
5. If publisher access is unavailable, try PMC/Europe PMC, Unpaywall, Crossref resource links, arXiv/bioRxiv/medRxiv, and author/institutional repositories. Label manuscript version.
6. Never bypass a paywall or handle passwords/SSO/2FA. If interactive login is required, the user authenticates; continue only with the resulting authorized session.

## Mandatory artifact validation
- HTTP success and final URL are recorded.
- File begins with `%PDF-`; reject HTML/XML regardless of filename or `Content-Type`.
- File has a plausible size and ends with `%%EOF` when applicable.
- First-page title and DOI/PMID are checked against authoritative metadata when text extraction is available.
- Compute SHA-256 and record byte size, source URL, method, and verification timestamp.
- Registry deduplication uses normalized DOI/PMID. Do not register an unvalidated file as a PDF.

## Current storage example

For DOI `10.1126/sciimmunol.adj3945`, authoritative metadata and publisher-byte provenance are retained in the central catalog. The canonical PDF is a content-addressed regular object under `/srv/literature/library/objects/sha256/`; project views reference its `paper_id`/file observation and do not copy it into `/srv/literature/pdfs/` or a project directory. Historical flat paths, including any HTML masquerading as PDF, remain provenance only and must not be used as current storage routes.

## Deliverables
- Validated central-library file observation/content-addressed object, or an explicitly labeled metadata-only record when no valid full text is acquired.
- Saved publisher landing-page HTML only when useful for access provenance.
- Machine-readable provenance with URLs, status, access signals, hash, byte size, timestamps and canonical `paper_id` route.
- Project membership/reference without duplicating the canonical PDF, plus the claim-focused summary requested by the active decision.

## Safety & Compliance
- If the paper is behind a paywall or embargo, the skill will log the access limitation and skip the download, returning a notification to the user.
- All operations should be logged with timestamps to enable traceability.
