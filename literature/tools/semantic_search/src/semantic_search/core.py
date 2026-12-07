from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class SemanticRecord:
    semantic_id: str
    record_type: str
    paper_id: str
    text: str
    title: str | None = None
    doi: str | None = None
    pmid: str | None = None
    source_pilot_ids: tuple[str, ...] = ()
    version_ids: tuple[str, ...] = ()
    pilot_id: str | None = None
    version_id: str | None = None
    file_sha256: str | None = None
    pdf_page: int | None = None
    printed_page_label: str | None = None
    section_path: str | None = None
    evidence_verification_status: str | None = None
    block_id: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    page_artifact_path: str | None = None
    source_pdf_path: str | None = None
    quote: str | None = None


def load_semantic_records(db_path: str | Path) -> list[SemanticRecord]:
    """Project canonical paper metadata and exact extraction blocks into semantic records."""
    conn = sqlite3.connect(f"file:{Path(db_path).resolve()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        records: list[SemanticRecord] = []
        paper_context: dict[str, dict] = {}
        for paper in conn.execute(
            "SELECT paper_id,title,journal,year,publication_type,status FROM papers ORDER BY paper_id"
        ):
            source_pilot_ids = tuple(
                row[0]
                for row in conn.execute(
                    "SELECT DISTINCT source_pilot_id FROM paper_versions WHERE paper_id=? ORDER BY source_pilot_id",
                    (paper["paper_id"],),
                )
            )
            version_ids = tuple(
                row[0]
                for row in conn.execute(
                    "SELECT version_id FROM paper_versions WHERE paper_id=? ORDER BY version_id",
                    (paper["paper_id"],),
                )
            )
            identifier_map: dict[str, str] = {}
            for identifier in conn.execute(
                "SELECT identifier_type,normalized_value FROM identifiers WHERE paper_id=? "
                "ORDER BY is_canonical DESC,identifier_type,normalized_value",
                (paper["paper_id"],),
            ):
                identifier_map.setdefault(identifier["identifier_type"], identifier["normalized_value"])
            paper_context[paper["paper_id"]] = {
                "title": paper["title"],
                "doi": identifier_map.get("doi"),
                "pmid": identifier_map.get("pmid"),
                "source_pilot_ids": source_pilot_ids,
                "version_ids": version_ids,
            }
            metadata = " | ".join(
                str(value)
                for value in (
                    paper["title"], paper["journal"], paper["year"],
                    paper["publication_type"], paper["status"],
                )
                if value not in (None, "")
            )
            stable = hashlib.sha256(paper["paper_id"].encode()).hexdigest()[:24]
            records.append(
                SemanticRecord(
                    semantic_id=f"semantic:paper:{stable}",
                    record_type="paper",
                    paper_id=paper["paper_id"],
                    text=metadata,
                    **paper_context[paper["paper_id"]],
                )
            )
        rows = conn.execute(
            "SELECT b.paper_id,p.title,b.pilot_id,b.version_id,b.file_sha256,b.pdf_page,e.section_path,"
            "e.verification_status,b.block_id,b.char_start,b.char_end,b.text,g.page_artifact_path,"
            "g.printed_page_label,d.source_path "
            "FROM extraction_blocks b "
            "JOIN papers p ON p.paper_id=b.paper_id "
            "JOIN fulltext_pages g ON g.run_id=b.run_id AND g.pilot_id=b.pilot_id AND g.pdf_page=b.pdf_page "
            "JOIN extraction_documents d ON d.run_id=b.run_id AND d.pilot_id=b.pilot_id "
            "LEFT JOIN search_evidence_fts e ON e.pilot_id=b.pilot_id AND e.block_id=b.block_id "
            "ORDER BY b.paper_id,b.version_id,b.pdf_page,b.char_start,b.block_id"
        )
        for row in rows:
            seed = f"{row['paper_id']}:{row['version_id']}:{row['block_id']}"
            stable = hashlib.sha256(seed.encode()).hexdigest()[:24]
            records.append(
                SemanticRecord(
                    semantic_id=f"semantic:block:{stable}",
                    record_type="passage",
                    paper_id=row["paper_id"],
                    text=f"Title: {row['title']}\nPassage: {row['text']}",
                    **paper_context[row["paper_id"]],
                    pilot_id=row["pilot_id"],
                    version_id=row["version_id"],
                    file_sha256=row["file_sha256"],
                    pdf_page=int(row["pdf_page"]),
                    printed_page_label=row["printed_page_label"],
                    section_path=row["section_path"],
                    evidence_verification_status=row["verification_status"],
                    block_id=row["block_id"],
                    char_start=int(row["char_start"]),
                    char_end=int(row["char_end"]),
                    page_artifact_path=row["page_artifact_path"],
                    source_pdf_path=row["source_path"],
                    quote=row["text"],
                )
            )
        return records
    finally:
        conn.close()


def validate_result_route(result: dict) -> dict:
    required = ("pdf_page", "block_id", "char_start", "char_end", "page_artifact_path", "quote")
    if any(result.get(field) is None for field in required):
        return {"valid": False, "reason": "incomplete-route"}
    artifact_path = Path(result["page_artifact_path"])
    if not artifact_path.is_file():
        return {"valid": False, "reason": "missing-page-artifact"}
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    if int(artifact.get("pdf_page", -1)) != int(result["pdf_page"]):
        return {"valid": False, "reason": "page-mismatch"}
    for block in artifact.get("blocks", []):
        if block.get("block_id") != result["block_id"]:
            continue
        if (
            block.get("text") == result["quote"]
            and int(block.get("char_start", -1)) == int(result["char_start"])
            and int(block.get("char_end", -1)) == int(result["char_end"])
        ):
            return {"valid": True, "reason": "reopened-exact-route"}
        return {"valid": False, "reason": "block-content-mismatch"}
    return {"valid": False, "reason": "block-not-found"}


def collapse_semantic_results(results: list[dict], *, limit: int = 5) -> list[dict]:
    """Collapse record-level dense hits to papers while retaining a reopenable route."""
    if limit < 1:
        raise ValueError("limit must be positive")
    grouped: dict[str, dict] = {}
    route_fields = (
        "pilot_id",
        "version_id",
        "file_sha256",
        "pdf_page",
        "printed_page_label",
        "section_path",
        "evidence_verification_status",
        "block_id",
        "char_start",
        "char_end",
        "page_artifact_path",
        "source_pdf_path",
        "quote",
    )
    for result in results:
        paper_id = result["paper_id"]
        if paper_id not in grouped:
            grouped[paper_id] = dict(result)
            grouped[paper_id]["record_candidate_count"] = 0
        state = grouped[paper_id]
        state["record_candidate_count"] += 1
        if result.get("record_type") == "passage" and result.get("block_id") and not state.get("block_id"):
            for field in route_fields:
                state[field] = result.get(field)
            state["route_record_rank"] = result.get("rank")
    collapsed = []
    for rank, state in enumerate(list(grouped.values())[:limit], 1):
        item = dict(state)
        item["rank"] = rank
        collapsed.append(item)
    return collapsed


def reciprocal_rank_fuse(
    lanes: dict[str, list[dict]], *, limit: int = 5, rrf_k: int = 60
) -> list[dict]:
    """Fuse heterogeneous retrievers without comparing incompatible raw scores."""
    if limit < 1 or rrf_k < 1:
        raise ValueError("limit and rrf_k must be positive")
    combined: dict[str, dict] = {}
    for lane_name, items in lanes.items():
        seen: set[str] = set()
        for fallback_rank, item in enumerate(items, 1):
            paper_id = item["paper_id"]
            if paper_id in seen:
                continue
            seen.add(paper_id)
            rank = int(item.get("rank", fallback_rank))
            state = combined.setdefault(
                paper_id,
                {"score": 0.0, "component_ranks": {}, "payload": dict(item)},
            )
            state["score"] += 1.0 / (rrf_k + rank)
            state["component_ranks"][lane_name] = rank
            payload = state["payload"]
            if item.get("block_id") and item.get("quote") and not payload.get("block_id"):
                payload = dict(item)
                state["payload"] = payload
            for key, value in item.items():
                if key not in payload or payload[key] is None:
                    payload[key] = value
    ordered = sorted(
        combined.items(),
        key=lambda pair: (
            -pair[1]["score"],
            min(pair[1]["component_ranks"].values()),
            pair[0],
        ),
    )
    results = []
    for rank, (paper_id, state) in enumerate(ordered[:limit], 1):
        result = dict(state["payload"])
        result.update(
            {
                "paper_id": paper_id,
                "rank": rank,
                "hybrid_score": state["score"],
                "component_ranks": dict(sorted(state["component_ranks"].items())),
            }
        )
        results.append(result)
    return results


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def save_exact_index(
    root: str | Path, *, index: "ExactVectorIndex", metadata: dict
) -> dict:
    destination = Path(root)
    destination.mkdir(parents=True, exist_ok=True)
    vectors_path = destination / "vectors.npy"
    records_path = destination / "records.jsonl"
    manifest_path = destination / "index_manifest.json"
    np.save(vectors_path, index.vectors, allow_pickle=False)
    records_path.write_text(
        "".join(
            json.dumps(asdict(record), ensure_ascii=False, sort_keys=True) + "\n"
            for record in index.records
        ),
        encoding="utf-8",
    )
    manifest = {
        "schema_version": 1,
        "vector_count": len(index.records),
        "dimensions": int(index.vectors.shape[1]),
        "vectors_path": vectors_path.name,
        "vectors_sha256": _sha256_file(vectors_path),
        "records_path": records_path.name,
        "records_sha256": _sha256_file(records_path),
        **metadata,
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def load_exact_index(root: str | Path) -> tuple["ExactVectorIndex", dict]:
    source = Path(root)
    manifest = json.loads((source / "index_manifest.json").read_text(encoding="utf-8"))
    vectors_path = source / manifest["vectors_path"]
    records_path = source / manifest["records_path"]
    if _sha256_file(vectors_path) != manifest["vectors_sha256"]:
        raise ValueError("vector file hash mismatch")
    if _sha256_file(records_path) != manifest["records_sha256"]:
        raise ValueError("record file hash mismatch")
    vectors = np.load(vectors_path, allow_pickle=False)
    records = []
    for line in records_path.read_text(encoding="utf-8").split("\n"):
        if not line.strip():
            continue
        item = json.loads(line)
        item["source_pilot_ids"] = tuple(item.get("source_pilot_ids", ()))
        item["version_ids"] = tuple(item.get("version_ids", ()))
        records.append(SemanticRecord(**item))
    if len(records) != int(manifest["vector_count"]):
        raise ValueError("record count does not match manifest")
    if vectors.shape != (int(manifest["vector_count"]), int(manifest["dimensions"])):
        raise ValueError("vector shape does not match manifest")
    return ExactVectorIndex(records=records, vectors=vectors), manifest


class SentenceTransformerEncoder:
    """Pinned embedding-only backend; scientific reading remains agentic."""

    def __init__(
        self,
        *,
        model_id: str,
        revision: str,
        device: str = "cpu",
        max_seq_length: int = 1024,
        query_prompt_name: str | None = "query",
    ):
        from sentence_transformers import SentenceTransformer

        self.model_id = model_id
        self.revision = revision
        self.query_prompt_name = query_prompt_name
        self.model = SentenceTransformer(model_id, revision=revision, device=device)
        self.model.max_seq_length = max_seq_length

    def encode_documents(self, texts: list[str], *, batch_size: int = 8) -> np.ndarray:
        return np.asarray(
            self.model.encode(
                texts,
                batch_size=batch_size,
                normalize_embeddings=True,
                show_progress_bar=False,
            ),
            dtype=np.float32,
        )

    def encode_queries(self, texts: list[str], *, batch_size: int = 8) -> np.ndarray:
        prompt_kwargs = {"prompt_name": self.query_prompt_name} if self.query_prompt_name else {}
        return np.asarray(
            self.model.encode(
                texts,
                batch_size=batch_size,
                normalize_embeddings=True,
                show_progress_bar=False,
                **prompt_kwargs,
            ),
            dtype=np.float32,
        )


class ExactVectorIndex:
    """Small exact cosine index used to evaluate retrieval without ANN confounding."""

    def __init__(self, *, records: list[SemanticRecord], vectors: np.ndarray):
        matrix = np.asarray(vectors, dtype=np.float32)
        if matrix.ndim != 2 or matrix.shape[0] != len(records):
            raise ValueError("vectors must be a 2D matrix with one row per record")
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        if np.any(norms == 0):
            raise ValueError("record vectors must be non-zero")
        self.records = tuple(records)
        self.vectors = matrix / norms

    def query(self, query_vector: np.ndarray, *, limit: int = 5) -> list[dict]:
        if limit < 1:
            raise ValueError("limit must be positive")
        vector = np.asarray(query_vector, dtype=np.float32)
        if vector.ndim != 1 or vector.shape[0] != self.vectors.shape[1]:
            raise ValueError("query vector dimension does not match the index")
        norm = float(np.linalg.norm(vector))
        if norm == 0:
            raise ValueError("query vector must be non-zero")
        scores = self.vectors @ (vector / norm)
        order = sorted(range(len(self.records)), key=lambda i: (-float(scores[i]), self.records[i].semantic_id))
        results = []
        for rank, index in enumerate(order[:limit], 1):
            result = asdict(self.records[index])
            result.update({"rank": rank, "semantic_score": float(scores[index])})
            results.append(result)
        return results
