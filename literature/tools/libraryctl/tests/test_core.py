import csv
import json
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from libraryctl.core import (
    CatalogError,
    ManifestValidationError,
    add_project_paper,
    audit_catalog,
    export_project,
    ingest_manifest,
    init_db,
    show_paper,
    validate_manifest,
)

MANIFEST = Path("/srv/literature/pilots/pilot_v1/verified_manifest.jsonl")


class CatalogTests(unittest.TestCase):
    def test_init_creates_required_schema(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "catalog.db"
            init_db(db)
            with sqlite3.connect(db) as conn:
                tables = {row[0] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )}
            required = {
                "papers", "identifiers", "paper_versions", "files",
                "authors", "paper_authors", "tags", "paper_tags",
                "projects", "paper_projects", "accessions",
                "ingestion_runs", "validation_issues", "source_records",
            }
            self.assertTrue(required <= tables, required - tables)

    def test_validate_real_manifest_and_reject_invalid_record(self):
        result = validate_manifest(MANIFEST, verify_files=True)
        self.assertEqual(result["source_rows"], 20)
        self.assertEqual(result["pdf_observations"], 18)
        self.assertEqual(result["metadata_only_rows"], 2)

        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.jsonl"
            bad.write_text('{"pilot_id":"BAD"}\n', encoding="utf-8")
            with self.assertRaises(ManifestValidationError):
                validate_manifest(bad, verify_files=False)

    def test_ingest_identity_issues_and_idempotency(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "catalog.db"
            init_db(db)
            first = ingest_manifest(db, MANIFEST)
            second = ingest_manifest(db, MANIFEST)
            self.assertEqual(first["papers"], 19)
            self.assertEqual(second["papers"], 19)
            with sqlite3.connect(db) as conn:
                counts = {
                    table: conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                    for table in ("papers", "paper_versions", "files", "source_records")
                }
                same_work = conn.execute(
                    "SELECT count(*) FROM paper_versions WHERE paper_id=?",
                    ("paper:doi:10.1126/sciimmunol.adj3945",),
                ).fetchone()[0]
                p06 = conn.execute(
                    "SELECT is_canonical, relation FROM identifiers "
                    "WHERE normalized_value=?",
                    ("10.1101/2025.04.01.646727",),
                ).fetchone()
                issue_count = conn.execute(
                    "SELECT count(*) FROM validation_issues WHERE message <> ''"
                ).fetchone()[0]
            self.assertEqual(counts, {
                "papers": 19, "paper_versions": 20,
                "files": 18, "source_records": 20,
            })
            self.assertEqual(same_work, 2)
            self.assertEqual(p06, (0, "legacy-preprint-conflict"))
            self.assertEqual(issue_count, 15)

    def test_same_doi_resolves_identity_even_if_candidate_ids_differ(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "catalog.db"
            changed = Path(td) / "changed.jsonl"
            records = [json.loads(line) for line in MANIFEST.read_text(encoding="utf-8").splitlines()]
            records[1]["paper_id_candidate"] = "paper:legacy-test:p02"
            changed.write_text(
                "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
                encoding="utf-8",
            )
            init_db(db)
            ingest_manifest(db, changed)
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM papers").fetchone()[0], 19)
                identities = conn.execute(
                    "SELECT count(DISTINCT paper_id) FROM source_records WHERE pilot_id IN ('P01','P02')"
                ).fetchone()[0]
            self.assertEqual(identities, 1)

    def test_invalid_ingest_rolls_back_and_dry_run_does_not_write(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "catalog.db"
            init_db(db)
            dry = ingest_manifest(db, MANIFEST, dry_run=True)
            self.assertEqual(dry["source_rows"], 20)
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM papers").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT count(*) FROM ingestion_runs").fetchone()[0], 0)
            bad = Path(td) / "bad.jsonl"
            bad.write_text('{"pilot_id":"BAD"}\n', encoding="utf-8")
            with self.assertRaises(ManifestValidationError):
                ingest_manifest(db, bad)
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM papers").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT count(*) FROM ingestion_runs").fetchone()[0], 0)

    def test_show_project_exports_and_audit(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "catalog.db"
            init_db(db)
            ingest_manifest(db, MANIFEST)
            paper_id = "paper:doi:10.1126/sciimmunol.adj3945"
            shown = show_paper(db, paper_id)
            self.assertEqual(len(shown["versions"]), 2)
            self.assertEqual(len(shown["files"]), 2)
            self.assertEqual({v["source_pilot_id"] for v in shown["versions"]}, {"P01", "P02"})

            membership = add_project_paper(db, "pilot_project", paper_id, "mechanistic")
            self.assertEqual(membership["role"], "mechanistic")
            add_project_paper(db, "pilot_project", "paper:doi:10.1038/s44319-025-00631-1", "contradictory")
            with self.assertRaises(CatalogError):
                add_project_paper(db, "pilot_project", paper_id, "invented-role")

            for export_format, suffix in (("csv", ".csv"), ("bibtex", ".bib"), ("jsonl", ".jsonl")):
                out = Path(td) / f"export{suffix}"
                result = export_project(db, "pilot_project", export_format, out)
                self.assertEqual(result["records"], 2)
                text = out.read_text(encoding="utf-8")
                self.assertIn(paper_id, text)
                self.assertIn("5b7dc1e3a32f638d41e58db671df1ae76d23450476806d248be6382000b19cb1", text)

            audit = audit_catalog(db)
            self.assertTrue(audit["ok"], audit)
            self.assertEqual(audit["counts"]["source_rows"], 20)
            self.assertEqual(audit["counts"]["papers"], 19)
            self.assertEqual(audit["counts"]["files"], 18)
            self.assertEqual(audit["counts"]["metadata_only_source_rows"], 2)

    def test_multi_role_project_exports_one_record_with_all_roles(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "catalog.db"
            init_db(db)
            ingest_manifest(db, MANIFEST)
            paper_id = "paper:doi:10.1126/sciimmunol.adj3945"
            add_project_paper(db, "multi_role_project", paper_id, "mechanistic")
            add_project_paper(db, "multi_role_project", paper_id, "background")

            jsonl_out = Path(td) / "export.jsonl"
            jsonl_result = export_project(db, "multi_role_project", "jsonl", jsonl_out)
            jsonl_records = [json.loads(line) for line in jsonl_out.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(jsonl_result["records"], 1)
            self.assertEqual(len(jsonl_records), 1)
            self.assertEqual(jsonl_records[0]["project"]["roles"], ["background", "mechanistic"])
            self.assertEqual(
                [membership["role"] for membership in jsonl_records[0]["project"]["memberships"]],
                ["background", "mechanistic"],
            )

            csv_out = Path(td) / "export.csv"
            csv_result = export_project(db, "multi_role_project", "csv", csv_out)
            with csv_out.open(encoding="utf-8", newline="") as handle:
                csv_records = list(csv.DictReader(handle))
            self.assertEqual(csv_result["records"], 1)
            self.assertEqual(len(csv_records), 1)
            self.assertEqual(
                json.loads(csv_records[0]["roles_json"]), ["background", "mechanistic"]
            )
            self.assertEqual(
                [membership["role"] for membership in json.loads(csv_records[0]["memberships_json"])],
                ["background", "mechanistic"],
            )

            bibtex_out = Path(td) / "export.bib"
            bibtex_result = export_project(db, "multi_role_project", "bibtex", bibtex_out)
            bibtex = bibtex_out.read_text(encoding="utf-8")
            self.assertEqual(bibtex_result["records"], 1)
            self.assertEqual(bibtex.count("@article{"), 1)
            self.assertIn("project_roles = {background;mechanistic}", bibtex)

    def test_cli_help_lists_required_commands(self):
        result = subprocess.run(
            ["python3", "-m", "libraryctl", "--help"],
            cwd=Path(__file__).resolve().parents[1],
            env={"PYTHONPATH": "src"},
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in ("init", "validate-manifest", "ingest", "paper", "project", "audit"):
            self.assertIn(command, result.stdout)


if __name__ == "__main__":
    unittest.main()
