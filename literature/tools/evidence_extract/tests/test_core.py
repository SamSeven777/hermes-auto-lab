import hashlib
import csv
import json
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

import fitz

from evidence_extract.core import extract_native_pdf, run_extraction

CATALOG = Path("/srv/literature/pilots/pilot_v1/library_pilot.db")
MANIFEST = Path("/srv/literature/pilots/pilot_v1/verified_manifest.jsonl")


class ExtractionTests(unittest.TestCase):
    def test_cli_help_exposes_required_public_commands(self):
        result = subprocess.run(
            [str(Path(__file__).resolve().parents[1] / "evidence-extract"), "--help"],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in ("validate", "run", "show", "audit"):
            self.assertIn(command, result.stdout)

    def test_native_extraction_is_one_based_page_aware_and_stable(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = Path(td) / "fixture.pdf"
            doc = fitz.open()
            page1 = doc.new_page(width=300, height=400)
            page1.insert_text((40, 60), "First paragraph on page one.")
            page2 = doc.new_page(width=300, height=400)
            page2.insert_text((40, 60), "Second paragraph on page two.")
            doc.save(pdf)
            doc.close()
            sha = hashlib.sha256(pdf.read_bytes()).hexdigest()

            first = extract_native_pdf(pdf, sha)
            second = extract_native_pdf(pdf, sha)

            self.assertEqual([p["pdf_page"] for p in first["pages"]], [1, 2])
            self.assertEqual(first["pages"][0]["page_width"], 300.0)
            self.assertEqual(first["pages"][0]["offset_convention"], "page-local Unicode code points")
            self.assertIn("First paragraph", first["pages"][0]["text"])
            self.assertEqual(first["content_sha256"], second["content_sha256"])
            self.assertEqual(
                [b["block_id"] for b in first["blocks"]],
                [b["block_id"] for b in second["blocks"]],
            )
            self.assertTrue(all(b["pdf_page"] >= 1 for b in first["blocks"]))
            self.assertTrue(all(b["char_end"] > b["char_start"] for b in first["blocks"]))
            self.assertTrue(all(len(b["bbox"]) == 4 for b in first["blocks"]))

    def test_empty_native_extraction_is_not_success(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = Path(td) / "empty.pdf"
            doc = fitz.open()
            doc.new_page()
            doc.save(pdf)
            doc.close()
            sha = hashlib.sha256(pdf.read_bytes()).hexdigest()

            with self.assertRaisesRegex(Exception, "no usable native text"):
                extract_native_pdf(pdf, sha)

    def test_run_preserves_file_identities_and_truthful_non_native_states(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            db = root / "candidate.db"
            manifest = root / "subset.jsonl"
            out = root / "out"
            shutil.copy2(CATALOG, db)
            wanted = {"P01", "P02", "P05", "P15", "P17", "P19", "P20"}
            records = [
                json.loads(line) for line in MANIFEST.read_text(encoding="utf-8").splitlines()
                if json.loads(line)["pilot_id"] in wanted
            ]
            manifest.write_text(
                "".join(json.dumps(record, sort_keys=True) + "\n" for record in records),
                encoding="utf-8",
            )

            first = run_extraction(db, manifest, out, "test-pilot")
            second = run_extraction(db, manifest, out, "test-pilot")

            self.assertEqual(first["content_sha256"], second["content_sha256"])
            self.assertEqual(first["counts"]["success"], 3)
            self.assertEqual(first["counts"]["ocr_blocked"], 1)
            self.assertEqual(first["counts"]["needs_manual_review"], 1)
            self.assertEqual(first["counts"]["no_local_file"], 2)
            by_id = {item["pilot_id"]: item for item in first["documents"]}
            self.assertEqual(by_id["P15"]["status"], "ocr-blocked")
            self.assertIn("OCR backend unavailable", by_id["P15"]["warnings"])
            self.assertEqual(by_id["P17"]["status"], "needs-manual-review")
            self.assertEqual(by_id["P19"]["status"], "no-local-file")
            self.assertEqual(by_id["P20"]["status"], "no-local-file")
            self.assertNotEqual(by_id["P01"]["file_sha256"], by_id["P02"]["file_sha256"])
            self.assertEqual(by_id["P01"]["paper_id"], by_id["P02"]["paper_id"])
            self.assertFalse((out / "test-pilot" / "P19" / "pages").exists())
            with (out / "evidence_location_review.csv").open(encoding="utf-8", newline="") as handle:
                review = list(csv.DictReader(handle))
            self.assertTrue(any(row["query_id"] == "Q039" and row["pilot_id"] == "P01" for row in review))
            self.assertTrue(any(row["query_id"] == "Q040" and row["pilot_id"] == "P05" for row in review))
            self.assertTrue(any(row["query_id"] == "Q040" and row["pdf_page"] == "15" and "adata" in row["quote"].lower() for row in review))
            self.assertTrue(all(row["section_path"] for row in review))
            self.assertTrue(all(row["verification_status"] == "machine-extracted" for row in review))
            self.assertTrue(all(int(row["pdf_page"]) >= 1 and row["block_id"] for row in review))
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(conn.execute("SELECT count(*) FROM extraction_documents").fetchone()[0], 7)
                self.assertEqual(conn.execute("SELECT count(*) FROM extraction_documents WHERE status='success'").fetchone()[0], 3)
                self.assertEqual(conn.execute("SELECT count(*) FROM fulltext_pages").fetchone()[0], first["counts"]["pages"])


if __name__ == "__main__":
    unittest.main()
