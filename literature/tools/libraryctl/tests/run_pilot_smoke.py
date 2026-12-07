#!/usr/bin/env python3
from __future__ import annotations

import csv
import hashlib
import json
import os
import sqlite3
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path("/srv/literature/tools/libraryctl")
CLI = ROOT / "libraryctl"
PILOT = Path("/srv/literature/pilots/pilot_v1")
MANIFEST = PILOT / "verified_manifest.jsonl"
DB = PILOT / "library_pilot.db"
REPORT = PILOT / "catalog_test_report.json"
EXPORT_DIR = PILOT / "catalog_smoke_exports"
PROJECT = "catalog_pilot_smoke"


def run(command: list[str], *, env: dict[str, str] | None = None) -> dict:
    started = datetime.now(UTC).isoformat()
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
        env=env,
    )
    return {
        "command": " ".join(command),
        "started_at": started,
        "completed_at": datetime.now(UTC).isoformat(),
        "exit_code": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def archive_snapshot() -> dict[str, dict[str, int]]:
    paths = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        path = record.get("pdf") or ""
        if path.startswith("/archive/home.old/home/s441857/project/rag_corpus/"):
            paths.append(Path(path))
    result = {}
    for path in paths:
        stat = path.stat()
        result[str(path)] = {
            "size": stat.st_size,
            "mtime_ns": stat.st_mtime_ns,
            "inode": stat.st_ino,
        }
    return result


def file_snapshot(path: Path) -> dict[str, int | str]:
    stat = path.stat()
    return {
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "inode": stat.st_ino,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def main() -> int:
    before = archive_snapshot()
    manifest_before = file_snapshot(MANIFEST)
    DB.unlink(missing_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for old in EXPORT_DIR.iterdir():
        if old.is_file():
            old.unlink()

    test_env = dict(os.environ)
    test_env["PYTHONPATH"] = "src"
    commands = [
        (["python3", "-m", "unittest", "discover", "-s", "tests", "-v"], test_env),
        ([str(CLI), "init", "--db", str(DB)], None),
        ([str(CLI), "validate-manifest", str(MANIFEST)], None),
        ([str(CLI), "ingest", "--db", str(DB), str(MANIFEST), "--dry-run"], None),
        ([str(CLI), "ingest", "--db", str(DB), str(MANIFEST)], None),
        ([str(CLI), "ingest", "--db", str(DB), str(MANIFEST)], None),
        ([str(CLI), "paper", "show", "--db", str(DB), "paper:doi:10.1126/sciimmunol.adj3945"], None),
        ([str(CLI), "project", "add", "--db", str(DB), PROJECT,
          "paper:doi:10.1126/sciimmunol.adj3945", "--role", "mechanistic"], None),
        ([str(CLI), "project", "add", "--db", str(DB), PROJECT,
          "paper:doi:10.1126/sciimmunol.adj3945", "--role", "background"], None),
        ([str(CLI), "project", "export", "--db", str(DB), PROJECT, "--format", "csv",
          "--out", str(EXPORT_DIR / "papers.csv")], None),
        ([str(CLI), "project", "export", "--db", str(DB), PROJECT, "--format", "bibtex",
          "--out", str(EXPORT_DIR / "references.bib")], None),
        ([str(CLI), "project", "export", "--db", str(DB), PROJECT, "--format", "jsonl",
          "--out", str(EXPORT_DIR / "papers.jsonl")], None),
        ([str(CLI), "audit", "--db", str(DB)], None),
    ]
    results = [run(command, env=env) for command, env in commands]
    after = archive_snapshot()
    manifest_after = file_snapshot(MANIFEST)

    with sqlite3.connect(DB) as conn:
        reopen_checks = {
            "integrity_check": conn.execute("PRAGMA integrity_check").fetchone()[0],
            "foreign_key_failures": len(conn.execute("PRAGMA foreign_key_check").fetchall()),
            "source_rows": conn.execute("SELECT count(*) FROM source_records").fetchone()[0],
            "work_identities": conn.execute("SELECT count(*) FROM papers").fetchone()[0],
            "version_observations": conn.execute("SELECT count(*) FROM paper_versions").fetchone()[0],
            "pdf_observations": conn.execute("SELECT count(*) FROM files").fetchone()[0],
            "metadata_only_source_rows": conn.execute(
                "SELECT count(*) FROM source_records WHERE source_path IS NULL"
            ).fetchone()[0],
            "distinct_file_hashes": conn.execute("SELECT count(DISTINCT sha256) FROM files").fetchone()[0],
            "p01_p02_work_identities": conn.execute(
                "SELECT count(DISTINCT paper_id) FROM source_records WHERE pilot_id IN ('P01','P02')"
            ).fetchone()[0],
            "p01_p02_version_observations": conn.execute(
                "SELECT count(DISTINCT version_id) FROM source_records WHERE pilot_id IN ('P01','P02')"
            ).fetchone()[0],
            "p06_canonical_publisher_doi": conn.execute(
                "SELECT count(*) FROM identifiers WHERE normalized_value='10.1038/s44319-025-00631-1' "
                "AND is_canonical=1"
            ).fetchone()[0],
            "p06_legacy_preprint_conflict": conn.execute(
                "SELECT count(*) FROM identifiers WHERE normalized_value='10.1101/2025.04.01.646727' "
                "AND is_canonical=0 AND relation='legacy-preprint-conflict'"
            ).fetchone()[0],
            "validation_issues": conn.execute("SELECT count(*) FROM validation_issues").fetchone()[0],
            "ingestion_runs": conn.execute("SELECT count(*) FROM ingestion_runs").fetchone()[0],
            "project_paper_identities": conn.execute(
                "SELECT count(DISTINCT paper_id) FROM paper_projects WHERE project_id=?", (PROJECT,)
            ).fetchone()[0],
            "project_role_memberships": conn.execute(
                "SELECT count(*) FROM paper_projects WHERE project_id=?", (PROJECT,)
            ).fetchone()[0],
        }

    expected = {
        "integrity_check": "ok", "foreign_key_failures": 0, "source_rows": 20,
        "work_identities": 19, "version_observations": 20, "pdf_observations": 18,
        "metadata_only_source_rows": 2, "distinct_file_hashes": 18,
        "p01_p02_work_identities": 1, "p01_p02_version_observations": 2,
        "p06_canonical_publisher_doi": 1, "p06_legacy_preprint_conflict": 1,
        "validation_issues": 15, "ingestion_runs": 1,
        "project_paper_identities": 1, "project_role_memberships": 2,
    }
    exports = {
        str(path): {
            "exists": path.is_file(),
            "bytes": path.stat().st_size if path.is_file() else 0,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,
        }
        for path in (
            EXPORT_DIR / "papers.csv",
            EXPORT_DIR / "references.bib",
            EXPORT_DIR / "papers.jsonl",
        )
    }
    second_ingest = json.loads(results[5]["stdout"]) if results[5]["exit_code"] == 0 else {}
    audit = json.loads(results[-1]["stdout"]) if results[-1]["exit_code"] == 0 else {}
    jsonl_records = [
        json.loads(line)
        for line in (EXPORT_DIR / "papers.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    with (EXPORT_DIR / "papers.csv").open(encoding="utf-8", newline="") as handle:
        csv_records = list(csv.DictReader(handle))
    bibtex = (EXPORT_DIR / "references.bib").read_text(encoding="utf-8")
    expected_roles = ["background", "mechanistic"]
    export_checks = {
        "jsonl_records": len(jsonl_records),
        "jsonl_roles": jsonl_records[0]["project"]["roles"] if jsonl_records else [],
        "jsonl_membership_roles": [
            item["role"] for item in jsonl_records[0]["project"]["memberships"]
        ] if jsonl_records else [],
        "csv_records": len(csv_records),
        "csv_roles": json.loads(csv_records[0]["roles_json"]) if csv_records else [],
        "csv_membership_roles": [
            item["role"] for item in json.loads(csv_records[0]["memberships_json"])
        ] if csv_records else [],
        "bibtex_entries": bibtex.count("@article{"),
        "bibtex_has_expected_roles": "project_roles = {background;mechanistic}" in bibtex,
    }
    expected_export_checks = {
        "jsonl_records": 1,
        "jsonl_roles": expected_roles,
        "jsonl_membership_roles": expected_roles,
        "csv_records": 1,
        "csv_roles": expected_roles,
        "csv_membership_roles": expected_roles,
        "bibtex_entries": 1,
        "bibtex_has_expected_roles": True,
    }
    success = (
        all(result["exit_code"] == 0 for result in results)
        and reopen_checks == expected
        and before == after
        and manifest_before == manifest_after
        and all(item["exists"] and item["bytes"] > 0 for item in exports.values())
        and export_checks == expected_export_checks
        and second_ingest.get("idempotent_noop") is True
        and audit.get("ok") is True
    )
    report = {
        "report_version": 2,
        "generated_at": datetime.now(UTC).isoformat(),
        "success": success,
        "artifacts": {
            "implementation_root": str(ROOT),
            "database": str(DB),
            "manifest": str(MANIFEST),
            "report": str(REPORT),
            "exports": exports,
        },
        "commands": results,
        "reopen_checks": reopen_checks,
        "expected_reopen_checks": expected,
        "idempotency_verified": second_ingest.get("idempotent_noop") is True,
        "archive_read_only_snapshot_unchanged": before == after,
        "archive_file_count_checked": len(before),
        "manifest_read_only_snapshot_unchanged": manifest_before == manifest_after,
        "manifest_snapshot": manifest_after,
        "export_checks": export_checks,
        "expected_export_checks": expected_export_checks,
        "audit": audit,
        "ambiguities": [
            "Manifest rows do not explicitly declare version_type, license, access_scope, authors, tags, or accessions; the catalog preserves neutral source-observation versions and does not infer those semantics."
        ],
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "success": success,
        "report": str(REPORT),
        "database": str(DB),
        "reopen_checks": reopen_checks,
        "archive_unchanged": before == after,
        "command_exit_codes": [result["exit_code"] for result in results],
    }, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
