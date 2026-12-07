from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

import numpy as np

from semantic_search.core import (
    ExactVectorIndex,
    SemanticRecord,
    SentenceTransformerEncoder,
    collapse_semantic_results,
    load_exact_index,
    load_semantic_records,
    reciprocal_rank_fuse,
    save_exact_index,
    validate_result_route,
)


class ExactVectorIndexTests(unittest.TestCase):
    def test_query_returns_ranked_record_with_immutable_evidence_route(self):
        records = [
            SemanticRecord(
                semantic_id="semantic:block:alpha",
                record_type="passage",
                paper_id="paper:alpha",
                text="cDC1 intrinsic STING signaling is required for antitumor immunity",
                version_id="version:alpha",
                file_sha256="a" * 64,
                pdf_page=3,
                block_id="block:alpha",
                char_start=10,
                char_end=78,
                page_artifact_path="/tmp/page-0003.json",
                source_pdf_path="/tmp/alpha.pdf",
            ),
            SemanticRecord(
                semantic_id="semantic:paper:beta",
                record_type="paper",
                paper_id="paper:beta",
                text="unrelated polymer chemistry",
            ),
        ]
        vectors = np.asarray([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
        index = ExactVectorIndex(records=records, vectors=vectors)

        results = index.query(np.asarray([0.9, 0.1], dtype=np.float32), limit=1)

        self.assertEqual(results[0]["semantic_id"], "semantic:block:alpha")
        self.assertEqual(results[0]["paper_id"], "paper:alpha")
        self.assertEqual(results[0]["pdf_page"], 3)
        self.assertEqual(results[0]["block_id"], "block:alpha")
        self.assertEqual(results[0]["file_sha256"], "a" * 64)
        self.assertGreater(results[0]["semantic_score"], 0.99)

    def test_rrf_fuses_dense_and_lexical_ranks_by_paper_and_preserves_best_route(self):
        semantic = [
            {"paper_id": "paper:a", "rank": 1, "block_id": "block:a", "quote": "route a"},
            {"paper_id": "paper:b", "rank": 2},
        ]
        lexical = [
            {"paper_id": "paper:b", "rank": 1, "title": "paper b"},
            {"paper_id": "paper:c", "rank": 2, "title": "paper c"},
            {"paper_id": "paper:a", "rank": 3, "title": "paper a"},
        ]

        fused = reciprocal_rank_fuse(
            {"semantic": semantic, "lexical": lexical},
            limit=3,
            rrf_k=60,
        )

        self.assertEqual([item["paper_id"] for item in fused], ["paper:b", "paper:a", "paper:c"])
        self.assertEqual(fused[0]["component_ranks"], {"lexical": 1, "semantic": 2})
        self.assertEqual(fused[1]["block_id"], "block:a")
        self.assertEqual(fused[1]["quote"], "route a")

    def test_saved_index_reopens_with_pinned_model_and_source_provenance(self):
        records = [
            SemanticRecord("semantic:paper:a", "paper", "paper:a", "alpha"),
            SemanticRecord("semantic:paper:b", "paper", "paper:b", "beta"),
        ]
        vectors = np.asarray([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
        index = ExactVectorIndex(records=records, vectors=vectors)
        metadata = {
            "model_id": "Qwen/Qwen3-Embedding-0.6B",
            "model_revision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
            "source_db_sha256": "b" * 64,
        }

        with tempfile.TemporaryDirectory() as tmp:
            manifest = save_exact_index(tmp, index=index, metadata=metadata)
            reopened, reopened_manifest = load_exact_index(tmp)

            self.assertEqual(manifest["vector_count"], 2)
            self.assertEqual(manifest["dimensions"], 2)
            self.assertEqual(reopened_manifest["model_revision"], metadata["model_revision"])
            self.assertEqual(reopened_manifest["source_db_sha256"], "b" * 64)
            self.assertEqual(reopened.records, tuple(records))
            np.testing.assert_allclose(reopened.vectors, index.vectors)

    def test_saved_index_reopens_record_containing_unicode_line_separator(self):
        record = SemanticRecord(
            "semantic:paper:unicode",
            "paper",
            "paper:unicode",
            "first segment\u2028second segment",
        )
        index = ExactVectorIndex(
            records=[record],
            vectors=np.asarray([[1.0, 0.0]], dtype=np.float32),
        )

        with tempfile.TemporaryDirectory() as tmp:
            save_exact_index(tmp, index=index, metadata={"model_id": "fixture"})
            reopened, _ = load_exact_index(tmp)

            self.assertEqual(reopened.records, (record,))

    def test_paper_collapse_uses_best_score_but_attaches_best_passage_route(self):
        raw = [
            {"paper_id": "paper:a", "rank": 1, "record_type": "paper", "semantic_score": 0.95},
            {
                "paper_id": "paper:a",
                "rank": 2,
                "record_type": "passage",
                "semantic_score": 0.90,
                "block_id": "block:a",
                "quote": "exact route a",
                "pdf_page": 3,
            },
            {
                "paper_id": "paper:b",
                "rank": 3,
                "record_type": "passage",
                "semantic_score": 0.89,
                "block_id": "block:b",
                "quote": "exact route b",
                "pdf_page": 4,
            },
        ]

        collapsed = collapse_semantic_results(raw, limit=2)

        self.assertEqual([item["paper_id"] for item in collapsed], ["paper:a", "paper:b"])
        self.assertEqual(collapsed[0]["semantic_score"], 0.95)
        self.assertEqual(collapsed[0]["block_id"], "block:a")
        self.assertEqual(collapsed[0]["route_record_rank"], 2)


class CorpusRecordTests(unittest.TestCase):
    def test_load_records_contextualizes_passage_without_changing_exact_quote_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "page-0003.json"
            quote = "cDC1 intrinsic STING signaling is required for antitumor immunity"
            artifact.write_text(
                json.dumps({"pdf_page": 3, "blocks": [{"block_id": "block:alpha", "text": quote}]}),
                encoding="utf-8",
            )
            db = root / "source.db"
            with sqlite3.connect(db) as conn:
                conn.executescript(
                    """
                    CREATE TABLE papers(paper_id TEXT PRIMARY KEY,title TEXT NOT NULL,journal TEXT,year INTEGER,publication_type TEXT,status TEXT);
                    CREATE TABLE paper_versions(version_id TEXT PRIMARY KEY,paper_id TEXT,source_pilot_id TEXT);
                    CREATE TABLE identifiers(identifier_type TEXT,normalized_value TEXT,paper_id TEXT,is_canonical INTEGER);
                    CREATE TABLE extraction_documents(run_id TEXT,pilot_id TEXT,paper_id TEXT,version_id TEXT,file_sha256 TEXT,source_path TEXT,status TEXT,page_count INTEGER);
                    CREATE TABLE fulltext_pages(run_id TEXT,pilot_id TEXT,pdf_page INTEGER,page_artifact_path TEXT,printed_page_label TEXT);
                    CREATE TABLE extraction_blocks(run_id TEXT,pilot_id TEXT,block_id TEXT,paper_id TEXT,version_id TEXT,file_sha256 TEXT,pdf_page INTEGER,text TEXT,char_start INTEGER,char_end INTEGER);
                    CREATE TABLE search_evidence_fts(pilot_id TEXT,block_id TEXT,section_path TEXT,verification_status TEXT);
                    """
                )
                conn.execute(
                    "INSERT INTO papers VALUES(?,?,?,?,?,?)",
                    ("paper:alpha", "STING licensing of dendritic cells", "Science Immunology", 2024, "primary-research", "file-verified"),
                )
                conn.execute(
                    "INSERT INTO paper_versions VALUES(?,?,?)",
                    ("version:alpha", "paper:alpha", "P01"),
                )
                conn.execute(
                    "INSERT INTO identifiers VALUES(?,?,?,?)",
                    ("doi", "10.0000/alpha", "paper:alpha", 1),
                )
                conn.execute(
                    "INSERT INTO extraction_documents VALUES(?,?,?,?,?,?,?,?)",
                    ("run:1", "P01", "paper:alpha", "version:alpha", "a" * 64, str(root / "alpha.pdf"), "success", 14),
                )
                conn.execute(
                    "INSERT INTO fulltext_pages VALUES(?,?,?,?,?)",
                    ("run:1", "P01", 3, str(artifact), "3"),
                )
                conn.execute(
                    "INSERT INTO extraction_blocks VALUES(?,?,?,?,?,?,?,?,?,?)",
                    ("run:1", "P01", "block:alpha", "paper:alpha", "version:alpha", "a" * 64, 3, quote, 10, 75),
                )
                conn.execute(
                    "INSERT INTO search_evidence_fts VALUES(?,?,?,?)",
                    ("P01", "block:alpha", "Results > Host STING", "curator-reviewed"),
                )

            records = load_semantic_records(db)

            self.assertEqual([record.record_type for record in records], ["paper", "passage"])
            self.assertEqual(records[0].source_pilot_ids, ("P01",))
            self.assertEqual(records[0].version_ids, ("version:alpha",))
            self.assertEqual(records[0].doi, "10.0000/alpha")
            passage = records[1]
            self.assertEqual(passage.source_pilot_ids, ("P01",))
            self.assertIn("STING licensing of dendritic cells", passage.text)
            self.assertIn(quote, passage.text)
            self.assertEqual(passage.quote, quote)
            self.assertEqual(passage.pdf_page, 3)
            self.assertEqual(passage.section_path, "Results > Host STING")
            self.assertEqual(passage.evidence_verification_status, "curator-reviewed")
            self.assertEqual(passage.page_artifact_path, str(artifact))

    def test_route_validator_reopens_exact_page_block_quote_and_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "page-0003.json"
            artifact.write_text(
                json.dumps(
                    {
                        "pdf_page": 3,
                        "blocks": [
                            {
                                "block_id": "block:alpha",
                                "text": "exact evidence",
                                "char_start": 10,
                                "char_end": 24,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = asdict(
                SemanticRecord(
                    semantic_id="semantic:block:alpha",
                    record_type="passage",
                    paper_id="paper:alpha",
                    text="Title: alpha\nPassage: exact evidence",
                    pdf_page=3,
                    section_path="Results > Host STING",
                    block_id="block:alpha",
                    char_start=10,
                    char_end=24,
                    page_artifact_path=str(artifact),
                    quote="exact evidence",
                )
            )

            validation = validate_result_route(result)

            self.assertEqual(validation, {"valid": True, "reason": "reopened-exact-route"})

@unittest.skipUnless(os.environ.get("RUN_MODEL_INTEGRATION") == "1", "model integration disabled")
class EmbeddingIntegrationTests(unittest.TestCase):
    def test_chinese_question_ranks_cognate_english_biomedical_passage_first(self):
        encoder = SentenceTransformerEncoder(
            model_id="Qwen/Qwen3-Embedding-0.6B",
            revision="97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
            device="cpu",
            max_seq_length=512,
        )
        documents = [
            "STING signaling in conventional type 1 dendritic cells potentiates antitumor immunity.",
            "Polymer crystallization determines the tensile strength of packaging films.",
        ]
        index = ExactVectorIndex(
            records=[
                SemanticRecord("semantic:a", "passage", "paper:a", documents[0]),
                SemanticRecord("semantic:b", "passage", "paper:b", documents[1]),
            ],
            vectors=encoder.encode_documents(documents),
        )

        results = index.query(
            encoder.encode_queries(["哪项研究证明cDC1中的STING信号增强抗肿瘤免疫？"])[0],
            limit=2,
        )

        self.assertEqual(results[0]["paper_id"], "paper:a")

    def test_encoder_without_named_query_prompt_supports_small_english_model(self):
        encoder = SentenceTransformerEncoder(
            model_id="sentence-transformers/all-MiniLM-L6-v2",
            revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
            device="cpu",
            max_seq_length=256,
            query_prompt_name=None,
        )
        documents = [
            "cDC1 intrinsic STING signaling controls antitumor immunity",
            "polyethylene crystallization changes packaging-film stiffness",
        ]
        index = ExactVectorIndex(
            records=[
                SemanticRecord("semantic:a", "passage", "paper:a", documents[0]),
                SemanticRecord("semantic:b", "passage", "paper:b", documents[1]),
            ],
            vectors=encoder.encode_documents(documents),
        )

        results = index.query(
            encoder.encode_queries(["dendritic-cell STING antitumor response"])[0],
            limit=2,
        )

        self.assertEqual(results[0]["paper_id"], "paper:a")


if __name__ == "__main__":
    unittest.main()
