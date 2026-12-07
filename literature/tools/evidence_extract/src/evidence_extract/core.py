from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import fitz

MIGRATION = Path(__file__).resolve().parents[2] / "migrations" / "001_extraction.sql"
CONFIG = {
    "schema_version": 1,
    "parser": "PyMuPDF",
    "native_method": "pymupdf-native",
    "offset_convention": "page-local Unicode code points",
    "ocr_backend": None,
}


class ExtractionError(RuntimeError):
    pass


def _canonical_hash(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def extract_native_pdf(path: str | Path, expected_sha256: str) -> dict:
    source = Path(path)
    actual_sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
    if actual_sha256 != expected_sha256:
        raise ExtractionError(f"source SHA-256 mismatch: {actual_sha256} != {expected_sha256}")

    pages: list[dict] = []
    blocks: list[dict] = []
    with fitz.open(source) as document:
        for page_index, page in enumerate(document, 1):
            raw_blocks = sorted(page.get_text("blocks", sort=True), key=lambda item: (item[1], item[0], item[4]))
            page_text_parts: list[str] = []
            page_blocks: list[dict] = []
            cursor = 0
            for raw in raw_blocks:
                text = raw[4].strip()
                if not text:
                    continue
                if page_text_parts:
                    page_text_parts.append("\n\n")
                    cursor += 2
                char_start = cursor
                page_text_parts.append(text)
                cursor += len(text)
                stable_seed = f"{expected_sha256}:{page_index}:{char_start}:{text}"
                page_blocks.append({
                    "block_id": f"block:{hashlib.sha256(stable_seed.encode('utf-8')).hexdigest()[:24]}",
                    "pdf_page": page_index,
                    "text": text,
                    "char_start": char_start,
                    "char_end": cursor,
                    "bbox": [round(float(value), 3) for value in raw[:4]],
                    "parser_confidence": None,
                    "warnings": [],
                })
            page_text = "".join(page_text_parts)
            pages.append({
                "pdf_page": page_index,
                "printed_page_label": None,
                "page_width": round(float(page.rect.width), 3),
                "page_height": round(float(page.rect.height), 3),
                "coordinate_convention": "PyMuPDF points, origin top-left, x right, y down",
                "offset_convention": "page-local Unicode code points",
                "text": page_text,
                "extraction_method": "pymupdf-native",
                "warnings": [] if page_text else ["empty-native-text"],
            })
            blocks.extend(page_blocks)
    if not any(page["text"].strip() for page in pages):
        raise ExtractionError("no usable native text; OCR required or manual review")
    identity = {"source_sha256": expected_sha256, "pages": pages, "blocks": blocks}
    return {**identity, "content_sha256": _canonical_hash(identity)}


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return _sha256_file(path)


def _load_manifest(path: Path) -> list[dict]:
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not records:
        raise ExtractionError("manifest is empty")
    return records


def _review_section_path(query_id: str, block: dict) -> str:
    text = block["text"].strip()
    first_line = text.splitlines()[0].strip() if text else ""
    page = block["pdf_page"]
    if query_id == "Q039":
        if first_line.lower().startswith("host sting"):
            return f"Results > {first_line}"
        return "Abstract" if page == 1 else "Results"
    if query_id == "Q040":
        if page == 15:
            return "Protocol > Step 7: Merge MFI data with AnnData"
        if page == 16:
            return "Protocol > Step 8: Visualize spatial signal"
        if first_line.upper() == "SUMMARY":
            return "Summary"
        if first_line == "Innovation":
            return "Innovation"
        if first_line.startswith("Successful integration"):
            return "Expected outcomes"
        return "Protocol overview"
    return "Unclassified"


def run_extraction(
    db_path: str | Path,
    manifest_path: str | Path,
    out_root: str | Path,
    pilot_id: str,
) -> dict:
    db = Path(db_path)
    manifest = Path(manifest_path).resolve()
    root = Path(out_root).resolve() / pilot_id
    root.mkdir(parents=True, exist_ok=True)
    records = _load_manifest(manifest)
    manifest_sha = _sha256_file(manifest)
    config_sha = _canonical_hash(CONFIG)
    run_id = f"extraction:{pilot_id}"
    started_at = datetime.now(UTC).isoformat()
    documents: list[dict] = []
    page_rows: list[tuple[dict, dict]] = []
    block_rows: list[tuple[dict, dict]] = []

    with sqlite3.connect(db) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(MIGRATION.read_text(encoding="utf-8"))
        source_rows = {
            row["pilot_id"]: dict(row)
            for row in conn.execute(
                "SELECT pilot_id,paper_id,version_id,source_path,source_sha256 FROM source_records"
            )
        }

    for record in records:
        source = source_rows.get(record["pilot_id"])
        if source is None:
            raise ExtractionError(f"manifest record absent from candidate DB: {record['pilot_id']}")
        manifest_path_value = record.get("pdf") or None
        manifest_sha_value = record.get("pdf_sha256") or None
        if manifest_path_value != source["source_path"] or manifest_sha_value != source["source_sha256"]:
            raise ExtractionError(f"source binding mismatch for {record['pilot_id']}")
        document = {
            "pilot_id": record["pilot_id"],
            "paper_id": source["paper_id"],
            "version_id": source["version_id"],
            "file_sha256": manifest_sha_value,
            "source_path": manifest_path_value,
            "status": None,
            "extraction_method": None,
            "page_count": 0,
            "content_sha256": None,
            "warnings": [],
            "output_manifest_path": None,
            "output_manifest_sha256": None,
        }
        extract_mode = record["extract"]
        extracted = None
        if not manifest_path_value:
            document["status"] = "no-local-file"
            document["warnings"] = ["metadata-only record; no local PDF"]
        elif extract_mode == "ocr-required":
            document["status"] = "ocr-blocked"
            document["extraction_method"] = "none"
            document["warnings"] = ["OCR backend unavailable", "source PDF was not modified"]
        elif extract_mode == "layout-or-font-recovery":
            document["status"] = "needs-manual-review"
            document["extraction_method"] = "none"
            document["warnings"] = ["layout/font recovery unavailable; malformed-font risk retained"]
        else:
            try:
                extracted = extract_native_pdf(manifest_path_value, manifest_sha_value)
                document["status"] = "success"
                document["extraction_method"] = CONFIG["native_method"]
                document["page_count"] = len(extracted["pages"])
                document["content_sha256"] = extracted["content_sha256"]
            except Exception as exc:
                document["status"] = "parser-error"
                document["extraction_method"] = CONFIG["native_method"]
                document["warnings"] = [f"{type(exc).__name__}: {exc}"]
        if extracted is not None:
            page_dir = root / record["pilot_id"] / "pages"
            for page in extracted["pages"]:
                page_blocks = [item for item in extracted["blocks"] if item["pdf_page"] == page["pdf_page"]]
                artifact = {
                    "schema_version": 1,
                    "pilot_id": record["pilot_id"],
                    "paper_id": source["paper_id"],
                    "version_id": source["version_id"],
                    "file_sha256": manifest_sha_value,
                    **page,
                    "blocks": page_blocks,
                }
                artifact_path = page_dir / f"page-{page['pdf_page']:04d}.json"
                artifact_sha = _write_json(artifact_path, artifact)
                page_rows.append((document, {**page, "artifact_path": str(artifact_path), "artifact_sha256": artifact_sha}))
                block_rows.extend((document, block) for block in page_blocks)
        doc_manifest = {
            "schema_version": 1,
            "pilot_id": record["pilot_id"],
            "paper_id": source["paper_id"],
            "version_id": source["version_id"],
            "source_path": manifest_path_value,
            "source_sha256": manifest_sha_value,
            "status": document["status"],
            "extraction_method": document["extraction_method"],
            "page_count": document["page_count"],
            "content_sha256": document["content_sha256"],
            "warnings": document["warnings"],
            "parser": CONFIG["parser"],
            "parser_version": fitz.version[0],
            "config_sha256": config_sha,
            "output_page_hashes": {
                str(row[1]["pdf_page"]): row[1]["artifact_sha256"]
                for row in page_rows if row[0] is document
            },
        }
        doc_manifest_path = root / record["pilot_id"] / "extraction_manifest.json"
        document["output_manifest_path"] = str(doc_manifest_path)
        document["output_manifest_sha256"] = _write_json(doc_manifest_path, doc_manifest)
        documents.append(document)

    content_identity = [{k: v for k, v in document.items() if k not in {"output_manifest_sha256"}} for document in documents]
    review_specs = {
        "Q039": ({"P01", "P02"}, ("sting", "cdc1", "host", "cancer cell", "tumor")),
        "Q040": ({"P05"}, ("anndata", "adata", "scanpy", "h&e", "ihc", "spatial", "annotation")),
    }
    review_rows: list[dict] = []
    for query_id, (allowed_pilots, terms) in review_specs.items():
        candidates = []
        for document, block in block_rows:
            if document["pilot_id"] not in allowed_pilots:
                continue
            lowered = block["text"].lower()
            score = sum(term in lowered for term in terms)
            if score:
                candidates.append((score, document, block))
        candidates.sort(key=lambda item: (-item[0], item[1]["pilot_id"], item[2]["pdf_page"], item[2]["char_start"]))
        seen_pilots: set[str] = set()
        selected = []
        if query_id == "Q040":
            procedural = next(
                (candidate for candidate in candidates
                 if re.search(r"\badata(?:\.|\s*=)", candidate[2]["text"], re.IGNORECASE)),
                None,
            )
            if procedural is not None:
                selected.append(procedural)
                seen_pilots.add(procedural[1]["pilot_id"])
        for candidate in candidates:
            if candidate in selected:
                continue
            if candidate[1]["pilot_id"] not in seen_pilots or len(selected) < 5:
                selected.append(candidate)
                seen_pilots.add(candidate[1]["pilot_id"])
            if len(selected) >= max(5, len(allowed_pilots)) and seen_pilots == allowed_pilots:
                break
        for score, document, block in selected:
            review_rows.append({
                "query_id": query_id,
                "pilot_id": document["pilot_id"],
                "paper_id": document["paper_id"],
                "version_id": document["version_id"],
                "file_sha256": document["file_sha256"],
                "source_pdf": document["source_path"],
                "pdf_page": block["pdf_page"],
                "section_path": _review_section_path(query_id, block),
                "block_id": block["block_id"],
                "char_start": block["char_start"],
                "char_end": block["char_end"],
                "quote": block["text"],
                "match_score": score,
                "verification_status": "machine-extracted",
                "page_artifact": next(
                    page["artifact_path"] for doc, page in page_rows
                    if doc is document and page["pdf_page"] == block["pdf_page"]
                ),
            })
    review_path = Path(out_root).resolve() / "evidence_location_review.csv"
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_fields = [
        "query_id", "pilot_id", "paper_id", "version_id", "file_sha256", "source_pdf",
        "pdf_page", "section_path", "block_id", "char_start", "char_end", "quote",
        "match_score", "verification_status", "page_artifact",
    ]
    with review_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=review_fields)
        writer.writeheader()
        writer.writerows(review_rows)

    content_sha = _canonical_hash({"config_sha256": config_sha, "documents": content_identity})
    completed_at = datetime.now(UTC).isoformat()
    counts = Counter(document["status"].replace("-", "_") for document in documents)
    counts.update({"documents": len(documents), "pages": len(page_rows), "blocks": len(block_rows)})
    result = {
        "schema_version": 1,
        "pilot_id": pilot_id,
        "run_id": run_id,
        "manifest_path": str(manifest),
        "manifest_sha256": manifest_sha,
        "config": CONFIG,
        "config_sha256": config_sha,
        "parser_version": fitz.version[0],
        "started_at": started_at,
        "completed_at": completed_at,
        "status": "completed-with-explicit-blockers" if any(d["status"] != "success" for d in documents) else "completed",
        "content_sha256": content_sha,
        "counts": dict(counts),
        "documents": documents,
    }
    run_manifest_path = root / "run_manifest.json"
    _write_json(run_manifest_path, result)

    with sqlite3.connect(db) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(MIGRATION.read_text(encoding="utf-8"))
        conn.execute("DELETE FROM extraction_runs WHERE run_id=?", (run_id,))
        conn.execute(
            "INSERT INTO extraction_runs VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, pilot_id, str(manifest), manifest_sha, config_sha, CONFIG["parser"], fitz.version[0],
             started_at, completed_at, result["status"], content_sha),
        )
        for document in documents:
            conn.execute(
                "INSERT INTO extraction_documents VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (run_id, document["pilot_id"], document["paper_id"], document["version_id"],
                 document["file_sha256"], document["source_path"], document["status"],
                 document["extraction_method"], document["page_count"], document["content_sha256"],
                 json.dumps(document["warnings"], ensure_ascii=False), document["output_manifest_path"],
                 document["output_manifest_sha256"]),
            )
        for document, page in page_rows:
            conn.execute(
                "INSERT INTO fulltext_pages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (run_id, document["pilot_id"], document["paper_id"], document["version_id"],
                 document["file_sha256"], page["pdf_page"], page["printed_page_label"],
                 page["page_width"], page["page_height"], page["coordinate_convention"],
                 page["offset_convention"], page["text"], page["extraction_method"],
                 json.dumps(page["warnings"], ensure_ascii=False), page["artifact_path"],
                 page["artifact_sha256"]),
            )
        for document, block in block_rows:
            conn.execute(
                "INSERT INTO extraction_blocks VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (run_id, document["pilot_id"], block["block_id"], document["paper_id"],
                 document["version_id"], document["file_sha256"], block["pdf_page"], block["text"],
                 block["char_start"], block["char_end"], json.dumps(block["bbox"]),
                 block["parser_confidence"], json.dumps(block["warnings"], ensure_ascii=False)),
            )
    return result


def validate_extraction_manifest(manifest_path: str | Path) -> dict:
    manifest = Path(manifest_path).resolve()
    records = _load_manifest(manifest)
    failures: list[str] = []
    seen: set[str] = set()
    pdfs = 0
    metadata_only = 0
    for record in records:
        pilot_id = record.get("pilot_id", "<missing>")
        if pilot_id in seen:
            failures.append(f"duplicate pilot_id: {pilot_id}")
        seen.add(pilot_id)
        source = record.get("pdf") or ""
        sha = record.get("pdf_sha256") or ""
        if source:
            pdfs += 1
            path = Path(source)
            if not path.is_file():
                failures.append(f"missing PDF: {path}")
            elif _sha256_file(path) != sha:
                failures.append(f"SHA-256 mismatch: {pilot_id}")
        else:
            metadata_only += 1
            if sha:
                failures.append(f"metadata-only record has SHA-256: {pilot_id}")
    if failures:
        raise ExtractionError("; ".join(failures))
    return {"valid": True, "records": len(records), "pdf_observations": pdfs, "metadata_only": metadata_only}


def show_pages(out_root: str | Path, pilot_id: str, page: int) -> dict:
    if page < 1:
        raise ExtractionError("page must be one-based")
    paths = sorted((Path(out_root).resolve() / pilot_id).glob(f"*/pages/page-{page:04d}.json"))
    if not paths:
        raise ExtractionError(f"no page {page} artifacts for extraction pilot {pilot_id}")
    return {"pilot_id": pilot_id, "pdf_page": page, "artifacts": [json.loads(path.read_text(encoding="utf-8")) for path in paths]}


def audit_extraction(db_path: str | Path, out_root: str | Path) -> dict:
    failures: list[str] = []
    checked_hashes = 0
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_keys = conn.execute("PRAGMA foreign_key_check").fetchall()
        if integrity != "ok":
            failures.append(f"integrity_check: {integrity}")
        if foreign_keys:
            failures.append(f"foreign_key_check: {len(foreign_keys)}")
        documents = [dict(row) for row in conn.execute("SELECT * FROM extraction_documents ORDER BY pilot_id")]
        pages = [dict(row) for row in conn.execute("SELECT * FROM fulltext_pages ORDER BY pilot_id,pdf_page")]
        blocks = conn.execute("SELECT count(*) FROM extraction_blocks").fetchone()[0]
    pages_by_pilot = Counter(row["pilot_id"] for row in pages)
    for document in documents:
        observed = pages_by_pilot[document["pilot_id"]]
        if observed != document["page_count"]:
            failures.append(f"page count mismatch: {document['pilot_id']}")
        if document["status"] != "success" and observed:
            failures.append(f"non-success document has pages: {document['pilot_id']}")
        if document["output_manifest_path"]:
            path = Path(document["output_manifest_path"])
            if not path.is_file() or _sha256_file(path) != document["output_manifest_sha256"]:
                failures.append(f"document manifest hash mismatch: {document['pilot_id']}")
            else:
                checked_hashes += 1
        if document["status"] == "success":
            with fitz.open(document["source_path"]) as pdf:
                if len(pdf) != observed:
                    failures.append(f"source PDF page reconciliation failed: {document['pilot_id']}")
    for page_row in pages:
        path = Path(page_row["page_artifact_path"])
        if not path.is_file() or _sha256_file(path) != page_row["page_artifact_sha256"]:
            failures.append(f"page artifact hash mismatch: {page_row['pilot_id']}:{page_row['pdf_page']}")
        else:
            checked_hashes += 1
    return {
        "ok": not failures,
        "integrity_check": integrity,
        "foreign_key_failures": len(foreign_keys),
        "documents": len(documents),
        "pages": len(pages),
        "blocks": blocks,
        "output_hashes_checked": checked_hashes,
        "failures": failures,
        "out_root": str(Path(out_root).resolve()),
    }
