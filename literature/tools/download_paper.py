#!/usr/bin/env python3
"""
Lightweight Unpaywall-based downloader for origin papers.
This script uses the Unpaywall OA locations API to fetch a PDF when an OA copy exists.
Note: Many paywalled papers will not have OA PDFs; in that case, this script will report failure.

Usage:
  python3 download_paper.py --doi <DOI> [--dest /path/to/pdf/dir] [--email you@example.com]

This script is designed to run in environments with only Python stdlib (no extra pip deps).
"""
import json
import os
import sys
from urllib.parse import quote
from urllib import request
import argparse

def download_paper(doi: str, dest_dir: str, email: str | None = None) -> bool:
    if not doi:
        print("[download_paper] Missing DOI", flush=True)
        return False
    os.makedirs(dest_dir, exist_ok=True)
    api_url = f"https://api.unpaywall.org/v2/{quote(doi)}"
    if email:
        api_url += f"?email={quote(email)}"
    try:
        with request.urlopen(api_url, timeout=30) as resp:
            data = json.loads(resp.read().decode())
    except Exception as e:
        print(f"[download_paper] Error querying Unpaywall: {e}", flush=True)
        return False
    best = data.get('best_oa_location') if isinstance(data, dict) else None
    pdf_url = None
    if isinstance(best, dict):
        pdf_url = best.get('url_for_pdf')
    if not pdf_url:
        print(f"[download_paper] No OA PDF location found for DOI {doi}", flush=True)
        return False
    # Create a filesystem-friendly name
    fname = f"{doi.replace('/', '_')}.pdf"
    dest_path = os.path.join(dest_dir, fname)
    try:
        with request.urlopen(pdf_url, timeout=60) as pdf_resp:
            with open(dest_path, 'wb') as f:
                f.write(pdf_resp.read())
        print(f"[download_paper] Downloaded PDF to {dest_path}")
        return True
    except Exception as e:
        print(f"[download_paper] Failed to download PDF: {e}", flush=True)
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--doi', required=True, help='DOI of the paper')
    parser.add_argument('--dest', default='/srv/literature/origin_papers/pdfs', help='Destination directory for PDFs')
    parser.add_argument('--email', default=None, help='Email for Unpaywall API (optional)')
    args = parser.parse_args()
    ok = download_paper(args.doi, args.dest, args.email)
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
