#!/usr/bin/env python3
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path("/srv/literature/tools/evidence_extract")
CLI = ROOT / "evidence-extract"
BASELINE = Path("/srv/literature/pilots/pilot_v1/library_pilot.db")
MANIFEST = Path("/srv/literature/pilots/pilot_v1/verified_manifest.jsonl")
CANDIDATE_ROOT = Path("/srv/literature/pilots/extraction_v1")
DB = CANDIDATE_ROOT / "library_extraction_pilot.db"
REPORT = CANDIDATE_ROOT / "extraction_test_report.json"
REVIEW = CANDIDATE_ROOT / "evidence_location_review.csv"
PILOT_ID = "extracted"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def snapshot(path: Path) -> dict:
    stat = path.stat()
    return {"path": str(path), "size": stat.st_size, "mtime_ns": stat.st_mtime_ns, "inode": stat.st_ino, "sha256": sha(path)}


def source_paths() -> list[Path]:
    return [Path(record["pdf"]) for record in map(json.loads, MANIFEST.read_text(encoding="utf-8").splitlines()) if record.get("pdf")]


def run(command: list[str], cwd: Path = ROOT, env: dict | None = None) -> dict:
    started = datetime.now(UTC).isoformat()
    completed = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True, check=False)
    return {
        "command": " ".join(command),
        "started_at": started,
        "completed_at": datetime.now(UTC).isoformat(),
        "exit_code": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def main() -> int:
    CANDIDATE_ROOT.mkdir(parents=True, exist_ok=True)
    before = {str(path): snapshot(path) for path in source_paths()}
    baseline_before = snapshot(BASELINE)
    if (CANDIDATE_ROOT / PILOT_ID).exists():
        shutil.rmtree(CANDIDATE_ROOT / PILOT_ID)
    shutil.copy2(BASELINE, DB)

    env = dict(os.environ)
    env["UV_LINK_MODE"] = "copy"
    fresh_env = ROOT / ".fresh-smoke"
    if fresh_env.exists():
        shutil.rmtree(fresh_env)
    fresh_sync_env = {**env, "UV_PROJECT_ENVIRONMENT": str(fresh_env)}
    commands = [
        run([str(ROOT / ".bootstrap" / "uv"), "sync", "--locked"], env=env),
        run([str(ROOT / ".bootstrap" / "uv"), "sync", "--locked", "--no-editable"], env=fresh_sync_env),
        run([str(fresh_env / "bin" / "python"), "-c", "import fitz, evidence_extract; print(f'PyMuPDF={fitz.version[0]} evidence_extract={evidence_extract.__version__}')"]),
        run([str(ROOT / ".venv" / "bin" / "python"), "-m", "unittest", "discover", "-s", "tests", "-v"]),
        run(["python3", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=Path("/srv/literature/tools/libraryctl"), env={**os.environ, "PYTHONPATH": "src"}),
        run([str(CLI), "validate", "--manifest", str(MANIFEST)]),
        run([str(CLI), "run", "--db", str(DB), "--manifest", str(MANIFEST), "--out-root", str(CANDIDATE_ROOT), "--pilot-id", PILOT_ID]),
        run([str(CLI), "run", "--db", str(DB), "--manifest", str(MANIFEST), "--out-root", str(CANDIDATE_ROOT), "--pilot-id", PILOT_ID]),
        run([str(CLI), "show", "--out-root", str(CANDIDATE_ROOT), "--pilot-id", PILOT_ID, "--page", "1"]),
        run([str(CLI), "audit", "--db", str(DB), "--out-root", str(CANDIDATE_ROOT)]),
    ]
    after = {str(path): snapshot(path) for path in source_paths()}
    baseline_after = snapshot(BASELINE)

    first_run = json.loads(commands[6]["stdout"]) if commands[6]["exit_code"] == 0 else {}
    second_run = json.loads(commands[7]["stdout"]) if commands[7]["exit_code"] == 0 else {}
    audit = json.loads(commands[9]["stdout"]) if commands[9]["exit_code"] == 0 else {}
    with sqlite3.connect(DB) as conn:
        reopen = {
            "integrity_check": conn.execute("PRAGMA integrity_check").fetchone()[0],
            "foreign_key_failures": len(conn.execute("PRAGMA foreign_key_check").fetchall()),
            "extraction_runs": conn.execute("SELECT count(*) FROM extraction_runs").fetchone()[0],
            "documents": conn.execute("SELECT count(*) FROM extraction_documents").fetchone()[0],
            "success": conn.execute("SELECT count(*) FROM extraction_documents WHERE status='success'").fetchone()[0],
            "ocr_blocked": conn.execute("SELECT count(*) FROM extraction_documents WHERE status='ocr-blocked'").fetchone()[0],
            "needs_manual_review": conn.execute("SELECT count(*) FROM extraction_documents WHERE status='needs-manual-review'").fetchone()[0],
            "no_local_file": conn.execute("SELECT count(*) FROM extraction_documents WHERE status='no-local-file'").fetchone()[0],
            "pages": conn.execute("SELECT count(*) FROM fulltext_pages").fetchone()[0],
            "blocks": conn.execute("SELECT count(*) FROM extraction_blocks").fetchone()[0],
            "metadata_pages": conn.execute("SELECT count(*) FROM fulltext_pages WHERE pilot_id IN ('P19','P20')").fetchone()[0],
            "p01_p02_files": conn.execute("SELECT count(DISTINCT file_sha256) FROM extraction_documents WHERE pilot_id IN ('P01','P02')").fetchone()[0],
            "p01_p02_papers": conn.execute("SELECT count(DISTINCT paper_id) FROM extraction_documents WHERE pilot_id IN ('P01','P02')").fetchone()[0],
        }
        gate_status = dict(conn.execute("SELECT pilot_id,status FROM extraction_documents WHERE pilot_id IN ('P01','P05','P09','P15','P16','P17','P18','P19','P20')"))
    expected_reopen = {
        "integrity_check": "ok", "foreign_key_failures": 0, "extraction_runs": 1,
        "documents": 20, "success": 14, "ocr_blocked": 3, "needs_manual_review": 1,
        "no_local_file": 2, "metadata_pages": 0, "p01_p02_files": 2, "p01_p02_papers": 1,
    }
    with REVIEW.open(encoding="utf-8", newline="") as handle:
        review_rows = list(csv.DictReader(handle))
    review_checks = {
        "rows": len(review_rows),
        "q039_p01": any(row["query_id"] == "Q039" and row["pilot_id"] == "P01" for row in review_rows),
        "q039_p02": any(row["query_id"] == "Q039" and row["pilot_id"] == "P02" for row in review_rows),
        "q040_p05": any(row["query_id"] == "Q040" and row["pilot_id"] == "P05" for row in review_rows),
        "q040_step7_code": any(
            row["query_id"] == "Q040" and row["pdf_page"] == "15"
            and "adata" in row["quote"].lower() for row in review_rows
        ),
        "all_section_paths_present": all(bool(row["section_path"].strip()) for row in review_rows),
        "all_machine_extracted": all(row["verification_status"] == "machine-extracted" for row in review_rows),
        "all_routes_exist": all(Path(row["page_artifact"]).is_file() and int(row["pdf_page"]) >= 1 for row in review_rows),
    }
    fixed_reopen = {key: reopen[key] for key in expected_reopen}
    gates_ok = gate_status == {
        "P01": "success", "P05": "success", "P09": "success",
        "P15": "ocr-blocked", "P16": "ocr-blocked", "P17": "needs-manual-review",
        "P18": "ocr-blocked", "P19": "no-local-file", "P20": "no-local-file",
    }
    success = (
        all(item["exit_code"] == 0 for item in commands)
        and fixed_reopen == expected_reopen
        and reopen["pages"] > 0 and reopen["blocks"] > 0
        and first_run.get("content_sha256") == second_run.get("content_sha256")
        and audit.get("ok") is True
        and before == after and baseline_before == baseline_after
        and gates_ok and all(review_checks.values())
    )
    report = {
        "report_version": 1,
        "generated_at": datetime.now(UTC).isoformat(),
        "success": success,
        "artifacts": {
            "implementation_root": str(ROOT), "database": str(DB), "extracted": str(CANDIDATE_ROOT / PILOT_ID),
            "run_manifest": str(CANDIDATE_ROOT / PILOT_ID / "run_manifest.json"),
            "review_queue": str(REVIEW), "report": str(REPORT), "baseline_database": str(BASELINE),
        },
        "commands": commands,
        "reopen_checks": reopen,
        "expected_reopen_subset": expected_reopen,
        "gate_status": gate_status,
        "deterministic_content_hash": first_run.get("content_sha256"),
        "deterministic_rerun_verified": first_run.get("content_sha256") == second_run.get("content_sha256"),
        "audit": audit,
        "review_checks": review_checks,
        "source_snapshots_unchanged": before == after,
        "source_files_checked": len(before),
        "source_snapshot_before": before,
        "source_snapshot_after": after,
        "accepted_baseline_unchanged": baseline_before == baseline_after,
        "accepted_baseline_snapshot_before": baseline_before,
        "accepted_baseline_snapshot": baseline_after,
        "dependency_blockers": [
            "No OCR engine/backend is installed; P15/P16/P18 are truthfully ocr-blocked.",
            "No mature malformed-font recovery backend is configured; P17 remains needs-manual-review.",
        ],
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"success": success, "report": str(REPORT), "database": str(DB), "reopen": reopen, "review_checks": review_checks}, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
