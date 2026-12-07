from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from semantic_search.full_corpus import build_page_chunk_artifact, validate_chunk_route


class FullCorpusChunkTests(unittest.TestCase):
    def test_page_chunker_groups_adjacent_blocks_and_preserves_exact_spans(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_page = root / "page-0003.json"
            source_page.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "paper_id": "paper:alpha",
                        "version_id": "version:alpha",
                        "file_sha256": "a" * 64,
                        "pdf_page": 3,
                        "blocks": [
                            {"block_id": "block:h", "char_start": 0, "char_end": 7, "text": "RESULTS"},
                            {"block_id": "block:a", "char_start": 9, "char_end": 40, "text": "alpha beta gamma delta epsilon"},
                            {"block_id": "block:b", "char_start": 42, "char_end": 72, "text": "zeta eta theta iota kappa"},
                        ],
                    }
                ),
                encoding="utf-8",
            )

            artifact = build_page_chunk_artifact(
                source_page,
                title="Mechanistic paper",
                source_pdf_path=str(root / "alpha.pdf"),
                min_words=4,
                max_words=8,
            )

            self.assertEqual(artifact["pdf_page"], 3)
            self.assertEqual(artifact["source_page_artifact_path"], str(source_page))
            self.assertEqual(len(artifact["blocks"]), 2)
            first = artifact["blocks"][0]
            second = artifact["blocks"][1]
            self.assertEqual(first["chunk_type"], "heading+main_text")
            self.assertEqual(first["text"], "RESULTS\n\nalpha beta gamma delta epsilon")
            self.assertEqual([span["block_id"] for span in first["source_spans"]], ["block:h", "block:a"])
            self.assertEqual(second["text"], "zeta eta theta iota kappa")
            self.assertTrue(first["block_id"].startswith("chunk:"))
            self.assertNotEqual(first["block_id"], second["block_id"])

    def test_chunk_route_reopens_chunk_and_every_original_source_span(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = root / "alpha.pdf"
            pdf.write_bytes(b"%PDF-test\n%%EOF")
            source_page = root / "page-0001.json"
            source_page.write_text(
                json.dumps(
                    {
                        "paper_id": "paper:alpha",
                        "version_id": "version:alpha",
                        "file_sha256": __import__("hashlib").sha256(pdf.read_bytes()).hexdigest(),
                        "pdf_page": 1,
                        "blocks": [
                            {"block_id": "block:a", "char_start": 0, "char_end": 10, "text": "alpha beta"},
                            {"block_id": "block:b", "char_start": 12, "char_end": 23, "text": "gamma delta"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            artifact = build_page_chunk_artifact(
                source_page,
                title="Alpha",
                source_pdf_path=str(pdf),
                min_words=2,
                max_words=10,
            )
            chunk_path = root / "chunks-0001.json"
            chunk_path.write_text(json.dumps(artifact), encoding="utf-8")
            chunk = artifact["blocks"][0]

            result = validate_chunk_route(
                {
                    "file_sha256": artifact["file_sha256"],
                    "source_pdf_path": str(pdf),
                    "pdf_page": 1,
                    "page_artifact_path": str(chunk_path),
                    "block_id": chunk["block_id"],
                    "char_start": chunk["char_start"],
                    "char_end": chunk["char_end"],
                    "quote": chunk["text"],
                }
            )

            self.assertEqual(result, {"valid": True, "reason": "reopened-chunk-and-source-spans"})

    def test_reference_mode_labels_chunks_for_exclusion_from_default_semantic_lane(self):
        with tempfile.TemporaryDirectory() as tmp:
            source_page = Path(tmp) / "page-0010.json"
            source_page.write_text(
                json.dumps(
                    {
                        "paper_id": "paper:alpha",
                        "version_id": "version:alpha",
                        "file_sha256": "a" * 64,
                        "pdf_page": 10,
                        "blocks": [
                            {"block_id": "block:r", "char_start": 0, "char_end": 25, "text": "1. Prior paper. 2020."}
                        ],
                    }
                ),
                encoding="utf-8",
            )

            artifact = build_page_chunk_artifact(
                source_page,
                title="Alpha",
                source_pdf_path=str(Path(tmp) / "alpha.pdf"),
                min_words=1,
                max_words=50,
                default_chunk_type="reference",
            )

            self.assertEqual(artifact["blocks"][0]["chunk_type"], "reference")


if __name__ == "__main__":
    unittest.main()
