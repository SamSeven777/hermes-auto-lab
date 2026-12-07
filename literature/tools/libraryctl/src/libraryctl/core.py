from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

MIGRATION = Path(__file__).resolve().parents[2] / "migrations" / "001_initial.sql"
DOI_RE = re.compile(r"^10\.[0-9]{4,9}/\S+$", re.IGNORECASE)
PAPER_ID_RE = re.compile(r"^paper:[a-z0-9][a-z0-9._:/-]+$")
PUBLICATION_TYPES = {
    "primary-research", "review", "systematic-review", "meta-analysis",
    "protocol", "preprint", "commentary", "methods", "correction",
    "retraction-notice",
}
REQUIRED_MANIFEST_FIELDS = {
    "pilot_id", "source_kind", "title", "year", "journal", "ptype",
    "doi", "state", "extract", "reason", "issues", "paper_id_candidate",
    "verification_sources", "verified_at",
}


class ManifestValidationError(ValueError):
    def __init__(self, issues: list[str]):
        self.issues = issues
        super().__init__("manifest validation failed: " + "; ".join(issues))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_manifest(manifest_path: str | Path) -> list[dict]:
    path = Path(manifest_path)
    issues: list[str] = []
    records: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ManifestValidationError([f"cannot read {path}: {exc}"]) from exc
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(f"line {line_number}: invalid JSON: {exc.msg}")
            continue
        if not isinstance(value, dict):
            issues.append(f"line {line_number}: record must be an object")
            continue
        value["_line_number"] = line_number
        records.append(value)
    if issues:
        raise ManifestValidationError(issues)
    return records


def validate_manifest(manifest_path: str | Path, *, verify_files: bool = True) -> dict:
    records = load_manifest(manifest_path)
    issues: list[str] = []
    seen_pilot_ids: set[str] = set()
    pdf_count = 0
    metadata_only = 0
    for record in records:
        label = record.get("pilot_id") or f"line {record['_line_number']}"
        missing = sorted(REQUIRED_MANIFEST_FIELDS - record.keys())
        if missing:
            issues.append(f"{label}: missing fields: {', '.join(missing)}")
            continue
        if record["pilot_id"] in seen_pilot_ids:
            issues.append(f"{label}: duplicate pilot_id")
        seen_pilot_ids.add(record["pilot_id"])
        if not isinstance(record["title"], str) or not record["title"].strip():
            issues.append(f"{label}: title must be non-empty")
        if record["ptype"] not in PUBLICATION_TYPES:
            issues.append(f"{label}: unsupported publication type {record['ptype']!r}")
        year = record["year"]
        if not isinstance(year, int) or not 1600 <= year <= 2200:
            issues.append(f"{label}: invalid year")
        doi = record.get("doi")
        if doi and (not isinstance(doi, str) or DOI_RE.fullmatch(doi.strip()) is None):
            issues.append(f"{label}: invalid DOI")
        paper_id = record["paper_id_candidate"]
        if not isinstance(paper_id, str) or PAPER_ID_RE.fullmatch(paper_id) is None:
            issues.append(f"{label}: invalid paper_id_candidate")
        try:
            datetime.fromisoformat(record["verified_at"].replace("Z", "+00:00"))
        except (AttributeError, ValueError):
            issues.append(f"{label}: invalid verified_at")
        pdf_path = record.get("pdf") or ""
        sha = record.get("pdf_sha256") or ""
        byte_count = record.get("pdf_bytes")
        if pdf_path:
            pdf_count += 1
            if not re.fullmatch(r"[a-f0-9]{64}", str(sha)):
                issues.append(f"{label}: invalid pdf_sha256")
            if not isinstance(byte_count, int) or byte_count <= 0:
                issues.append(f"{label}: invalid pdf_bytes")
            if record.get("pdf_magic_ok") is not True:
                issues.append(f"{label}: pdf_magic_ok must be true for file record")
            if verify_files:
                source = Path(pdf_path)
                if not source.is_file():
                    issues.append(f"{label}: PDF not found: {source}")
                else:
                    stat_size = source.stat().st_size
                    if stat_size != byte_count:
                        issues.append(f"{label}: byte count mismatch: {stat_size} != {byte_count}")
                    with source.open("rb") as handle:
                        if handle.read(5) != b"%PDF-":
                            issues.append(f"{label}: invalid PDF magic")
                    actual_hash = _sha256(source)
                    if actual_hash != sha:
                        issues.append(f"{label}: SHA-256 mismatch: {actual_hash} != {sha}")
        else:
            metadata_only += 1
            if sha or byte_count not in (None, "") or record.get("pdf_magic_ok") not in (None, ""):
                issues.append(f"{label}: metadata-only row contains file metadata")
    if not records:
        issues.append("manifest contains no records")
    if issues:
        raise ManifestValidationError(issues)
    return {
        "valid": True,
        "source_rows": len(records),
        "pdf_observations": pdf_count,
        "metadata_only_rows": metadata_only,
    }


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str | Path) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as conn:
        conn.executescript(MIGRATION.read_text(encoding="utf-8"))


def _utc_now() -> str:
    from datetime import UTC
    return datetime.now(UTC).isoformat()


def _manifest_hash(path: str | Path) -> str:
    return _sha256(Path(path))


def _catalog_counts(conn: sqlite3.Connection) -> dict:
    return {
        "papers": conn.execute("SELECT count(*) FROM papers").fetchone()[0],
        "versions": conn.execute("SELECT count(*) FROM paper_versions").fetchone()[0],
        "files": conn.execute("SELECT count(*) FROM files").fetchone()[0],
        "source_rows": conn.execute("SELECT count(*) FROM source_records").fetchone()[0],
        "validation_issues": conn.execute("SELECT count(*) FROM validation_issues").fetchone()[0],
    }


def ingest_manifest(
    db_path: str | Path,
    manifest_path: str | Path,
    *,
    dry_run: bool = False,
) -> dict:
    validation = validate_manifest(manifest_path, verify_files=True)
    records = load_manifest(manifest_path)
    if dry_run:
        return {**validation, "dry_run": True}

    init_db(db_path)
    manifest_sha = _manifest_hash(manifest_path)
    run_id = f"run:{manifest_sha[:24]}"
    with connect(db_path) as conn:
        existing = conn.execute(
            "SELECT status FROM ingestion_runs WHERE run_id=?", (run_id,)
        ).fetchone()
        if existing and existing["status"] == "completed":
            return {**_catalog_counts(conn), "run_id": run_id, "idempotent_noop": True}

        now = _utc_now()
        conn.execute(
            "INSERT INTO ingestion_runs(run_id, manifest_path, manifest_sha256, "
            "started_at, status, source_rows) VALUES(?,?,?,?,?,?)",
            (run_id, str(Path(manifest_path).resolve()), manifest_sha, now,
             "running", len(records)),
        )
        for record in records:
            doi = (record.get("doi") or "").strip().lower()
            paper_id = record["paper_id_candidate"]
            if doi:
                resolved = conn.execute(
                    "SELECT paper_id FROM identifiers WHERE identifier_type='doi' AND normalized_value=?",
                    (doi,),
                ).fetchone()
                if resolved is not None:
                    paper_id = resolved["paper_id"]
            conn.execute(
                "INSERT INTO papers(paper_id,title,journal,year,publication_type,status,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(paper_id) DO NOTHING",
                (paper_id, record["title"], record["journal"], record["year"],
                 record["ptype"], record["state"], now, now),
            )
            if doi:
                conn.execute(
                    "INSERT INTO identifiers(identifier_type,normalized_value,paper_id,is_canonical,provenance,relation) "
                    "VALUES('doi',?,?,1,?,NULL) ON CONFLICT(identifier_type,normalized_value) DO NOTHING",
                    (doi, paper_id, record["verification_sources"]),
                )
            version_id = f"version:pilot:{record['pilot_id'].lower()}"
            version_type = "metadata-only" if not record.get("pdf") else "source-observation"
            conn.execute(
                "INSERT INTO paper_versions(version_id,paper_id,version_type,source_pilot_id,source_kind,"
                "source_index,state,extraction_state,verified_at,verification_sources,reason,duplicate_hint) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(version_id) DO NOTHING",
                (version_id, paper_id, version_type, record["pilot_id"], record["source_kind"],
                 record.get("idx"), record["state"], record["extract"], record["verified_at"],
                 record["verification_sources"], record.get("reason"), record.get("dup")),
            )
            pdf_path = record.get("pdf") or None
            pdf_sha = record.get("pdf_sha256") or None
            if pdf_path:
                conn.execute(
                    "INSERT INTO files(file_id,version_id,sha256,bytes,mime_type,path,pdf_magic_ok,verified_at) "
                    "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(sha256) DO NOTHING",
                    (f"file:sha256:{pdf_sha}", version_id, pdf_sha, record["pdf_bytes"],
                     "application/pdf", pdf_path, 1, record["verified_at"]),
                )
            raw_record = {k: v for k, v in record.items() if k != "_line_number"}
            conn.execute(
                "INSERT INTO source_records(pilot_id,run_id,paper_id,version_id,raw_json,source_kind,"
                "source_path,source_sha256,source_bytes,ingested_at) VALUES(?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(pilot_id) DO NOTHING",
                (record["pilot_id"], run_id, paper_id, version_id,
                 json.dumps(raw_record, ensure_ascii=False, sort_keys=True), record["source_kind"],
                 pdf_path, pdf_sha, record.get("pdf_bytes") or None, now),
            )
            message = (record.get("issues") or "").strip()
            if message:
                conn.execute(
                    "INSERT INTO validation_issues(run_id,pilot_id,paper_id,severity,issue_type,message,source,created_at) "
                    "VALUES(?,?,?,?,?,?,?,?)",
                    (run_id, record["pilot_id"], paper_id, "warning", "manifest-issue",
                     message, "verified_manifest", now),
                )
            if record["pilot_id"] == "P06":
                legacy_preprint_doi = "10.1101/2025.04.01.646727"
                if legacy_preprint_doi not in message:
                    raise ManifestValidationError([
                        "P06: required legacy preprint DOI is absent from conflict text"
                    ])
                conn.execute(
                    "INSERT INTO identifiers(identifier_type,normalized_value,paper_id,is_canonical,provenance,relation) "
                    "VALUES('doi',?,?,0,?,'legacy-preprint-conflict') "
                    "ON CONFLICT(identifier_type,normalized_value) DO NOTHING",
                    (legacy_preprint_doi, paper_id, "verified_manifest:P06 conflict"),
                )
        conn.execute(
            "UPDATE ingestion_runs SET status='completed', completed_at=? WHERE run_id=?",
            (_utc_now(), run_id),
        )
        result = _catalog_counts(conn)
    return {**result, "run_id": run_id, "idempotent_noop": False}


class CatalogError(RuntimeError):
    pass


PROJECT_ROLES = {
    "background", "mechanistic", "methods", "benchmark", "translational",
    "contradictory", "null", "protocol", "dataset-source", "excluded",
}
PROJECT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]+$")


def _rows(conn: sqlite3.Connection, query: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in conn.execute(query, params).fetchall()]


def show_paper(db_path: str | Path, paper_id: str) -> dict:
    with connect(db_path) as conn:
        paper = conn.execute("SELECT * FROM papers WHERE paper_id=?", (paper_id,)).fetchone()
        if paper is None:
            raise CatalogError(f"paper not found: {paper_id}")
        result = dict(paper)
        result["identifiers"] = _rows(
            conn, "SELECT identifier_type,normalized_value,is_canonical,provenance,relation "
            "FROM identifiers WHERE paper_id=? ORDER BY is_canonical DESC,identifier_type,normalized_value",
            (paper_id,),
        )
        result["versions"] = _rows(
            conn, "SELECT * FROM paper_versions WHERE paper_id=? ORDER BY version_id", (paper_id,)
        )
        result["files"] = _rows(
            conn, "SELECT f.* FROM files f JOIN paper_versions v ON v.version_id=f.version_id "
            "WHERE v.paper_id=? ORDER BY f.file_id", (paper_id,)
        )
        result["validation_issues"] = _rows(
            conn, "SELECT issue_id,run_id,pilot_id,severity,issue_type,message,source,created_at "
            "FROM validation_issues WHERE paper_id=? ORDER BY issue_id", (paper_id,)
        )
        result["source_records"] = _rows(
            conn, "SELECT pilot_id,run_id,version_id,raw_json,source_kind,source_path,source_sha256,"
            "source_bytes,ingested_at FROM source_records WHERE paper_id=? ORDER BY pilot_id", (paper_id,)
        )
        result["tags"] = _rows(
            conn, "SELECT tag,provenance_type,provenance_detail FROM paper_tags "
            "WHERE paper_id=? ORDER BY tag", (paper_id,)
        )
        result["accessions"] = _rows(
            conn, "SELECT database_name,accession,url,provenance FROM accessions "
            "WHERE paper_id=? ORDER BY database_name,accession", (paper_id,)
        )
    return result


def add_project_paper(
    db_path: str | Path,
    project_id: str,
    paper_id: str,
    role: str,
) -> dict:
    if PROJECT_ID_RE.fullmatch(project_id) is None:
        raise CatalogError(f"invalid project_id: {project_id}")
    if role not in PROJECT_ROLES:
        raise CatalogError(f"unknown project role: {role}")
    with connect(db_path) as conn:
        if conn.execute("SELECT 1 FROM papers WHERE paper_id=?", (paper_id,)).fetchone() is None:
            raise CatalogError(f"paper not found: {paper_id}")
        now = _utc_now()
        conn.execute(
            "INSERT INTO projects(project_id,created_at,updated_at) VALUES(?,?,?) "
            "ON CONFLICT(project_id) DO UPDATE SET updated_at=excluded.updated_at",
            (project_id, now, now),
        )
        conn.execute(
            "INSERT INTO paper_projects(project_id,paper_id,role,status,notes,created_at,updated_at) "
            "VALUES(?,?,?,'included',NULL,?,?) ON CONFLICT(project_id,paper_id,role) "
            "DO UPDATE SET updated_at=excluded.updated_at",
            (project_id, paper_id, role, now, now),
        )
    return {"project_id": project_id, "paper_id": paper_id, "role": role, "status": "included"}


def _project_records(db_path: str | Path, project_id: str) -> list[dict]:
    with connect(db_path) as conn:
        memberships = _rows(
            conn, "SELECT pp.paper_id,pp.role,pp.status,pp.notes,pp.created_at,pp.updated_at "
            "FROM paper_projects pp WHERE pp.project_id=? ORDER BY pp.paper_id,pp.role",
            (project_id,),
        )
    if not memberships:
        raise CatalogError(f"project not found or empty: {project_id}")
    records: list[dict] = []
    memberships_by_paper: dict[str, list[dict]] = {}
    for membership in memberships:
        memberships_by_paper.setdefault(membership["paper_id"], []).append(membership)
    for paper_id, paper_memberships in memberships_by_paper.items():
        paper = show_paper(db_path, paper_id)
        paper["project"] = {
            "project_id": project_id,
            "paper_id": paper_id,
            "roles": [membership["role"] for membership in paper_memberships],
            "memberships": paper_memberships,
        }
        records.append(paper)
    return records


def _bibtex_value(value: object) -> str:
    return str(value).replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def export_project(
    db_path: str | Path,
    project_id: str,
    export_format: str,
    out_path: str | Path,
) -> dict:
    if export_format not in {"csv", "bibtex", "jsonl"}:
        raise CatalogError(f"unsupported export format: {export_format}")
    records = _project_records(db_path, project_id)
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if export_format == "jsonl":
        with path.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    elif export_format == "csv":
        fields = [
            "project_id", "paper_id", "roles_json", "memberships_json", "title", "journal",
            "year", "publication_type", "paper_status", "created_at", "updated_at",
            "identifiers_json", "versions_json", "files_json", "validation_issues_json",
            "source_records_json", "tags_json", "accessions_json",
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for record in records:
                project = record["project"]
                writer.writerow({
                    "project_id": project_id, "paper_id": record["paper_id"],
                    "roles_json": json.dumps(project["roles"], ensure_ascii=False),
                    "memberships_json": json.dumps(
                        project["memberships"], ensure_ascii=False, sort_keys=True
                    ),
                    "title": record["title"], "journal": record["journal"], "year": record["year"],
                    "publication_type": record["publication_type"], "paper_status": record["status"],
                    "created_at": record["created_at"], "updated_at": record["updated_at"],
                    "identifiers_json": json.dumps(record["identifiers"], ensure_ascii=False, sort_keys=True),
                    "versions_json": json.dumps(record["versions"], ensure_ascii=False, sort_keys=True),
                    "files_json": json.dumps(record["files"], ensure_ascii=False, sort_keys=True),
                    "validation_issues_json": json.dumps(record["validation_issues"], ensure_ascii=False, sort_keys=True),
                    "source_records_json": json.dumps(record["source_records"], ensure_ascii=False, sort_keys=True),
                    "tags_json": json.dumps(record["tags"], ensure_ascii=False, sort_keys=True),
                    "accessions_json": json.dumps(record["accessions"], ensure_ascii=False, sort_keys=True),
                })
    else:
        entries: list[str] = []
        for index, record in enumerate(records, 1):
            canonical_doi = next((item["normalized_value"] for item in record["identifiers"]
                                  if item["identifier_type"] == "doi" and item["is_canonical"]), "")
            fields = {
                "title": record["title"], "journal": record["journal"] or "", "year": record["year"],
                "doi": canonical_doi, "paper_id": record["paper_id"],
                "project_id": project_id,
                "project_roles": ";".join(record["project"]["roles"]),
                "paper_status": record["status"],
                "version_ids": ";".join(v["version_id"] for v in record["versions"]),
                "source_pilot_ids": ";".join(v["source_pilot_id"] for v in record["versions"]),
                "file_sha256": ";".join(f["sha256"] for f in record["files"]),
                "file_paths": ";".join(f["path"] for f in record["files"]),
                "verified_at": ";".join(v["verified_at"] for v in record["versions"]),
                "conflict_states": ";".join(sorted({v["state"] for v in record["versions"]})),
                "validation_issues": " | ".join(i["message"] for i in record["validation_issues"]),
            }
            citation_key = f"runyu{record['year'] or 'nd'}_{index}"
            body = ",\n".join(f"  {key} = {{{_bibtex_value(value)}}}" for key, value in fields.items())
            entries.append(f"@article{{{citation_key},\n{body}\n}}")
        path.write_text("\n\n".join(entries) + "\n", encoding="utf-8")
    return {"project_id": project_id, "format": export_format, "out": str(path.resolve()), "records": len(records)}


def audit_catalog(db_path: str | Path) -> dict:
    failures: list[str] = []
    file_checks = {"checked": 0, "missing": 0, "hash_mismatch": 0, "size_mismatch": 0, "magic_invalid": 0}
    with connect(db_path) as conn:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            failures.append(f"integrity_check: {integrity}")
        foreign_key_failures = [tuple(row) for row in conn.execute("PRAGMA foreign_key_check")]
        if foreign_key_failures:
            failures.append(f"foreign_key_check: {foreign_key_failures}")
        counts = _catalog_counts(conn)
        counts["metadata_only_source_rows"] = conn.execute(
            "SELECT count(*) FROM source_records WHERE source_path IS NULL"
        ).fetchone()[0]
        counts["distinct_dois"] = conn.execute(
            "SELECT count(*) FROM identifiers WHERE identifier_type='doi'"
        ).fetchone()[0]
        counts["ingestion_runs"] = conn.execute("SELECT count(*) FROM ingestion_runs").fetchone()[0]
        source_identity_count = conn.execute("SELECT count(DISTINCT paper_id) FROM source_records").fetchone()[0]
        if source_identity_count != counts["papers"]:
            failures.append("paper count differs from distinct source work identities")
        file_rows = _rows(conn, "SELECT path,sha256,bytes FROM files ORDER BY path")
        source_ids = {row[0] for row in conn.execute("SELECT pilot_id FROM source_records")}
        if {"P01", "P02"} <= source_ids:
            p01_p02 = conn.execute(
                "SELECT count(DISTINCT paper_id),count(DISTINCT version_id) FROM source_records "
                "WHERE pilot_id IN ('P01','P02')"
            ).fetchone()
            if tuple(p01_p02) != (1, 2):
                failures.append("P01/P02 identity resolution failed")
        if "P06" in source_ids:
            canonical = conn.execute(
                "SELECT count(*) FROM identifiers WHERE normalized_value='10.1038/s44319-025-00631-1' "
                "AND is_canonical=1"
            ).fetchone()[0]
            legacy = conn.execute(
                "SELECT count(*) FROM identifiers WHERE normalized_value='10.1101/2025.04.01.646727' "
                "AND is_canonical=0 AND relation='legacy-preprint-conflict'"
            ).fetchone()[0]
            if canonical != 1 or legacy != 1:
                failures.append("P06 canonical/preprint conflict preservation failed")
    for file_row in file_rows:
        file_checks["checked"] += 1
        path = Path(file_row["path"])
        if not path.is_file():
            file_checks["missing"] += 1
            failures.append(f"missing file: {path}")
            continue
        if path.stat().st_size != file_row["bytes"]:
            file_checks["size_mismatch"] += 1
            failures.append(f"file size mismatch: {path}")
        with path.open("rb") as handle:
            if handle.read(5) != b"%PDF-":
                file_checks["magic_invalid"] += 1
                failures.append(f"invalid PDF magic: {path}")
        if _sha256(path) != file_row["sha256"]:
            file_checks["hash_mismatch"] += 1
            failures.append(f"file hash mismatch: {path}")
    return {
        "ok": not failures,
        "integrity_check": integrity,
        "foreign_key_failures": len(foreign_key_failures),
        "counts": counts,
        "file_checks": file_checks,
        "failures": failures,
    }
