from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from library_batch import build, storage_migration


def pdf_bytes(body: bytes = b"test") -> bytes:
    return b"%PDF-1.4\n" + body + b"\n%%EOF\n"


class StorageMigrationTests(unittest.TestCase):
    def test_stage_pdf_replaces_symlink_with_verified_regular_file_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "source.pdf"
            source.write_bytes(pdf_bytes())
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            destination = storage_migration.object_path(root / "library", digest)
            destination.parent.mkdir(parents=True)
            destination.symlink_to(source)

            first = storage_migration.stage_pdf(source, destination, digest, source.stat().st_size)
            self.assertTrue(destination.is_file())
            self.assertFalse(destination.is_symlink())
            self.assertEqual(destination.read_bytes(), source.read_bytes())
            self.assertEqual(first["action"], "replaced-symlink")

            second = storage_migration.stage_pdf(source, destination, digest, source.stat().st_size)
            self.assertEqual(second["action"], "verified-existing-regular-file")

    def test_stage_pdf_rejects_existing_regular_collision(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "source.pdf"
            source.write_bytes(pdf_bytes(b"expected"))
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            destination = storage_migration.object_path(root / "library", digest)
            destination.parent.mkdir(parents=True)
            destination.write_bytes(pdf_bytes(b"different"))
            with self.assertRaisesRegex(RuntimeError, "collision|mismatch"):
                storage_migration.stage_pdf(source, destination, digest, source.stat().st_size)

    def test_validate_objects_accepts_registered_additional_file_object(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'library'
            source_a = Path(td) / 'a.pdf'
            source_b = Path(td) / 'b.pdf'
            source_a.write_bytes(pdf_bytes(b'a'))
            source_b.write_bytes(pdf_bytes(b'b'))
            digest_a = hashlib.sha256(source_a.read_bytes()).hexdigest()
            digest_b = hashlib.sha256(source_b.read_bytes()).hexdigest()
            storage_migration.stage_pdf(source_a, storage_migration.object_path(root, digest_a), digest_a, source_a.stat().st_size)
            storage_migration.stage_pdf(source_b, storage_migration.object_path(root, digest_b), digest_b, source_b.stat().st_size)
            rows = [{'actual_pdf_exists': True, 'actual_pdf_sha256': digest_a, 'actual_pdf_bytes': source_a.stat().st_size}]
            additional = [{'sha256': digest_b, 'bytes': source_b.stat().st_size}]
            result = storage_migration.validate_objects(rows, root, additional_records=additional)
            self.assertTrue(result['exact_object_set'])
            self.assertEqual(result['regular_object_count'], 2)
            self.assertEqual(result['total_bytes'], source_a.stat().st_size + source_b.stat().st_size)

    def test_migration_writes_manifest_and_v2_inventory_without_deleting_source(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            library = root / "library"
            source = root / "003.pdf"
            source.write_bytes(pdf_bytes(b"inventory"))
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            inventory_v1 = root / "inventory_v1.jsonl"
            row = {
                "legacy_index": 3,
                "actual_pdf_path": str(source),
                "actual_pdf_exists": True,
                "actual_pdf_sha256": digest,
                "actual_pdf_bytes": source.stat().st_size,
                "pdf_magic_ok": True,
                "pdf_eof_ok": True,
            }
            inventory_v1.write_text(json.dumps(row) + "\n", encoding="utf-8")
            inventory_v2 = root / "inventory_v2.jsonl"
            provenance_v2 = root / "provenance_v2.json"

            result = storage_migration.migrate_inventory(
                inventory_v1, library, inventory_v2, provenance_v2, expected_count=1,
                expected_total_bytes=source.stat().st_size,
            )

            self.assertTrue(source.is_file())
            v2 = json.loads(inventory_v2.read_text())
            self.assertEqual(v2["historical_archive_path"], str(source))
            self.assertEqual(v2["storage_state"], "canonical-regular-file-in-srv")
            self.assertTrue(Path(v2["canonical_pdf_path"]).is_file())
            manifest = json.loads((library / "manifests/pdf_storage_migration_v1.json").read_text())
            self.assertEqual(manifest["records"][0]["source_removal_status"], "pending-parent-deletion")
            self.assertTrue(result["all_objects_valid"])

    def test_reset_derived_paths_preserves_objects_readme_cache_and_storage_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            protected = [
                root / "objects/sha256/aa/object.pdf",
                root / "README.md",
                root / "manifests/pdf_storage_migration_v1.json",
                root / "manifests/additional_file_objects_v1.json",
                root / "manifests/gao_lab_legacy_publications_snapshot_v1.json",
                root / "manifests/crossref_metadata_batch_001.json",
            ]
            for path in protected:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("keep", encoding="utf-8")
            for relative in ("catalog/old.db", "search/old.db", "collections/gao_lab/batch_001/old", "reports/old.json", "manifests/gao_lab_batch_001.jsonl"):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("remove", encoding="utf-8")

            build.reset_derived_paths(root)

            self.assertTrue(all(path.exists() for path in protected))
            self.assertFalse((root / "catalog/old.db").exists())
            self.assertFalse((root / "search/old.db").exists())
            self.assertFalse((root / "collections/gao_lab/batch_001/old").exists())
            self.assertFalse((root / "reports/old.json").exists())
            self.assertFalse((root / "manifests/gao_lab_batch_001.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
