from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from library_batch import build


class GaoBatchTests(unittest.TestCase):
    def test_source_rows_apply_required_doi_corrections(self):
        rows = build.load_source_rows()
        self.assertEqual([r["legacy_index"] for r in rows], list(range(129, 154)))
        by_index = {r["legacy_index"]: r for r in rows}
        self.assertEqual(by_index[151]["doi"], "10.1016/j.xpro.2025.104107")
        self.assertEqual(by_index[150]["doi"], "10.1038/s44319-025-00631-1")
        self.assertEqual(by_index[150]["relations"][0]["identifier"], "10.1101/2025.04.01.646727")

    def test_content_addressed_path_is_sha_partitioned(self):
        value = build.object_path(Path("/tmp/library"), "a" * 64)
        self.assertEqual(value, Path("/tmp/library/objects/sha256/aa/" + "a" * 64 + ".pdf"))

    def test_manifest_has_exactly_25_unique_source_and_version_ids(self):
        records = build.prepare_manifest_records(build.load_source_rows(), metadata={})
        self.assertEqual(len(records), 25)
        self.assertEqual({r["source_id"] for r in records}, {f"G{i}" for i in range(129,154)})
        self.assertEqual(len({r["version_id"] for r in records}), 25)

        records = build.prepare_manifest_records(build.load_source_rows(), metadata={})
        by_index = {r['legacy_index']: r for r in records}
        self.assertEqual(by_index[131]['publication_type_candidate'], 'review')
        self.assertEqual(by_index[135]['publication_type_candidate'], 'review')

    def test_insert_canonical_paper_matches_core_schema(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "x.db"
            build.ensure_schema(db)
            with sqlite3.connect(db) as conn:
                build.insert_canonical_paper(conn, "paper:doi:10.1/x", "Title", "Journal", 2025, "primary-research", "now")
                self.assertEqual(conn.execute("select count(*) from papers").fetchone()[0], 1)

    def test_legacy_archive_path_resolution_removes_only_erroneous_home_segment(self):
        stale = Path('/archive/home.old/home/s441857/project/rag_corpus/full_text/010.pdf')
        self.assertEqual(
            build.resolve_legacy_archive_path(stale),
            Path('/archive/home.old/s441857/project/rag_corpus/full_text/010.pdf'),
        )
        current = Path('/archive/home.old/s441857/project/rag_corpus/full_text/010.pdf')
        self.assertEqual(build.resolve_legacy_archive_path(current), current)

    def test_schema_extension_supports_file_observations_and_author_provenance(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "x.db"
            sqlite3.connect(db).close()
            build.ensure_schema(db)
            with sqlite3.connect(db) as conn:
                tables = {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}
                self.assertIn("file_observations", tables)
                self.assertIn("metadata_verifications", tables)
                columns = {r[1] for r in conn.execute("pragma table_info(paper_authors)")}
                self.assertTrue({"provenance", "source_url", "verified_at", "verification_status"} <= columns)


if __name__ == "__main__":
    unittest.main()
