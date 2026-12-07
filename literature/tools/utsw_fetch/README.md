# UTSW campus-IP publisher fetcher

This tool opens a DOI or publisher URL in a real Chromium session originating from the Hermes host. It is designed for publishers that recognize the UTSW campus IP but reject plain `curl`/`urllib` traffic.

## Why it exists

- The host public IP resolves under `swmed.org` and publishers may grant institutional access by IP.
- Some publishers (for example Science) place Cloudflare checks in front of article/PDF URLs.
- Chromium plus the stealth compatibility plugin can complete the ordinary browser check.
- The PDF is then fetched **inside the same page session**, preserving browser TLS behavior, Cloudflare cookies, publisher cookies, referrer, and campus-IP recognition.

This tool does not bypass a paywall or enter credentials. If the publisher does not grant access, it reports that no automatic full-text access was found.

## Install

```bash
cd /srv/literature/tools/utsw_fetch
npm install --no-audit --no-fund
```

## Use

```bash
node fetch.mjs \
  --url 'https://doi.org/10.1126/sciimmunol.adj3945' \
  --out '/srv/literature/pdfs/10.1126_sciimmunol.adj3945_publisher.pdf' \
  --html '/srv/literature/source_pages/10.1126_sciimmunol.adj3945.html' \
  --report '/srv/literature/provenance/10.1126_sciimmunol.adj3945.json'
```

Exit code is 0 only when a file beginning with `%PDF-` was saved. The JSON report records final URL, HTTP status, institutional-access signals, PDF candidates, SHA-256, timestamps, and errors.

## Verification

At minimum verify:

```bash
python3 -c "from pathlib import Path; p=Path('paper.pdf'); b=p.read_bytes(); print(len(b), b[:8], b.rstrip().endswith(b'%%EOF'))"
sha256sum paper.pdf
```

Also inspect the title/DOI on the first page when PDF text tooling is available.

## Limitations

- Publisher layouts and anti-bot systems change.
- SSO/2FA and password prompts require the user; this tool must not handle credentials.
- A visible/local desktop browser may be required for challenges that headless Chromium cannot satisfy.
- Institutional access must be verified per article; being on campus does not guarantee every subscription.
