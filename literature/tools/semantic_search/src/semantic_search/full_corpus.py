from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for piece in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(piece)
    return digest.hexdigest()


def _word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text, flags=re.UNICODE))


def _is_heading(text: str) -> bool:
    stripped = " ".join(text.split())
    letters = [character for character in stripped if character.isalpha()]
    return bool(letters) and len(stripped) <= 120 and len(stripped.split()) <= 12 and all(
        not character.isalpha() or character.isupper() for character in stripped
    )


def build_page_chunk_artifact(
    source_page_artifact: str | Path,
    *,
    title: str,
    source_pdf_path: str,
    min_words: int = 120,
    max_words: int = 300,
    default_chunk_type: str = "main_text",
) -> dict:
    if min_words < 1 or max_words < min_words:
        raise ValueError("word limits must satisfy 1 <= min_words <= max_words")
    if default_chunk_type not in {"main_text", "reference", "supplement", "table"}:
        raise ValueError("unsupported default chunk type")
    source_path = Path(source_page_artifact).resolve()
    page = json.loads(source_path.read_text(encoding="utf-8"))
    source_blocks = [block for block in page.get("blocks", []) if block.get("text", "").strip()]
    groups: list[list[dict]] = []
    current: list[dict] = []
    current_words = 0
    for block in source_blocks:
        block_words = _word_count(block["text"])
        if current and current_words + block_words > max_words:
            groups.append(current)
            current = []
            current_words = 0
        current.append(block)
        current_words += block_words
    if current:
        if groups and current_words < min_words:
            previous_words = sum(_word_count(block["text"]) for block in groups[-1])
            if previous_words + current_words <= max_words:
                groups[-1].extend(current)
            else:
                groups.append(current)
        else:
            groups.append(current)

    chunk_blocks = []
    cursor = 0
    for group in groups:
        quote = "\n\n".join(block["text"] for block in group)
        seed = ":".join(
            [page["file_sha256"], str(page["pdf_page"])]
            + [f"{block['block_id']}:{block['char_start']}:{block['char_end']}" for block in group]
        )
        chunk_id = f"chunk:{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:24]}"
        if default_chunk_type == "main_text":
            types = ["heading" if _is_heading(block["text"]) else "main_text" for block in group]
            chunk_type = "+".join(dict.fromkeys(types))
        else:
            chunk_type = default_chunk_type
        chunk_blocks.append(
            {
                "block_id": chunk_id,
                "chunk_type": chunk_type,
                "text": quote,
                "embedding_text": f"Title: {title}\nPassage: {quote}",
                "word_count": _word_count(quote),
                "char_start": cursor,
                "char_end": cursor + len(quote),
                "source_spans": [
                    {
                        "block_id": block["block_id"],
                        "char_start": int(block["char_start"]),
                        "char_end": int(block["char_end"]),
                        "text": block["text"],
                    }
                    for block in group
                ],
            }
        )
        cursor += len(quote) + 2
    return {
        "schema_version": 1,
        "paper_id": page["paper_id"],
        "version_id": page["version_id"],
        "file_sha256": page["file_sha256"],
        "source_pdf_path": source_pdf_path,
        "pdf_page": int(page["pdf_page"]),
        "source_page_artifact_path": str(source_path),
        "source_page_artifact_sha256": _sha256_file(source_path),
        "offset_convention": "chunk-artifact Unicode code points; source_spans use page-local offsets",
        "blocks": chunk_blocks,
    }


def validate_chunk_route(result: dict) -> dict:
    required = (
        "file_sha256",
        "source_pdf_path",
        "pdf_page",
        "page_artifact_path",
        "block_id",
        "char_start",
        "char_end",
        "quote",
    )
    if any(result.get(field) is None for field in required):
        return {"valid": False, "reason": "incomplete-route"}
    pdf_path = Path(result["source_pdf_path"])
    chunk_path = Path(result["page_artifact_path"])
    if not pdf_path.is_file() or _sha256_file(pdf_path) != result["file_sha256"]:
        return {"valid": False, "reason": "source-pdf-hash-mismatch"}
    if not chunk_path.is_file():
        return {"valid": False, "reason": "missing-chunk-artifact"}
    artifact = json.loads(chunk_path.read_text(encoding="utf-8"))
    if int(artifact.get("pdf_page", -1)) != int(result["pdf_page"]):
        return {"valid": False, "reason": "page-mismatch"}
    chunk = next(
        (block for block in artifact.get("blocks", []) if block.get("block_id") == result["block_id"]),
        None,
    )
    if chunk is None:
        return {"valid": False, "reason": "chunk-not-found"}
    if (
        chunk.get("text") != result["quote"]
        or int(chunk.get("char_start", -1)) != int(result["char_start"])
        or int(chunk.get("char_end", -1)) != int(result["char_end"])
    ):
        return {"valid": False, "reason": "chunk-content-mismatch"}
    source_page_path = Path(artifact["source_page_artifact_path"])
    if not source_page_path.is_file() or _sha256_file(source_page_path) != artifact["source_page_artifact_sha256"]:
        return {"valid": False, "reason": "source-page-hash-mismatch"}
    source_page = json.loads(source_page_path.read_text(encoding="utf-8"))
    source_blocks = {block["block_id"]: block for block in source_page.get("blocks", [])}
    span_texts = []
    for span in chunk.get("source_spans", []):
        block = source_blocks.get(span["block_id"])
        if block is None:
            return {"valid": False, "reason": "source-block-not-found"}
        if any(
            (
                block.get("text") != span.get("text"),
                int(block.get("char_start", -1)) != int(span.get("char_start", -2)),
                int(block.get("char_end", -1)) != int(span.get("char_end", -2)),
            )
        ):
            return {"valid": False, "reason": "source-span-mismatch"}
        span_texts.append(span["text"])
    if "\n\n".join(span_texts) != chunk["text"]:
        return {"valid": False, "reason": "source-span-reconstruction-mismatch"}
    return {"valid": True, "reason": "reopened-chunk-and-source-spans"}
