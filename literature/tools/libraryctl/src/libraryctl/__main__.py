from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import (
    CatalogError,
    ManifestValidationError,
    add_project_paper,
    audit_catalog,
    export_project,
    ingest_manifest,
    init_db,
    show_paper,
    validate_manifest,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="libraryctl", description="Runyu Lab literature catalog CLI")
    commands = parser.add_subparsers(dest="command", required=True)

    init_cmd = commands.add_parser("init", help="initialize a catalog database")
    init_cmd.add_argument("--db", required=True)

    validate_cmd = commands.add_parser("validate-manifest", help="validate a JSONL manifest and files")
    validate_cmd.add_argument("manifest")

    ingest_cmd = commands.add_parser("ingest", help="transactionally ingest a JSONL manifest")
    ingest_cmd.add_argument("--db", required=True)
    ingest_cmd.add_argument("manifest")
    ingest_cmd.add_argument("--dry-run", action="store_true")

    paper_cmd = commands.add_parser("paper", help="paper operations")
    paper_sub = paper_cmd.add_subparsers(dest="paper_command", required=True)
    show_cmd = paper_sub.add_parser("show", help="show one canonical paper and provenance")
    show_cmd.add_argument("--db", required=True)
    show_cmd.add_argument("paper_id")

    project_cmd = commands.add_parser("project", help="project collection operations")
    project_sub = project_cmd.add_subparsers(dest="project_command", required=True)
    add_cmd = project_sub.add_parser("add", help="add a paper role to a project")
    add_cmd.add_argument("--db", required=True)
    add_cmd.add_argument("project_id")
    add_cmd.add_argument("paper_id")
    add_cmd.add_argument("--role", required=True)
    export_cmd = project_sub.add_parser("export", help="export a project collection")
    export_cmd.add_argument("--db", required=True)
    export_cmd.add_argument("project_id")
    export_cmd.add_argument("--format", choices=("csv", "bibtex", "jsonl"), required=True)
    export_cmd.add_argument("--out", required=True)

    audit_cmd = commands.add_parser("audit", help="audit database and referenced file integrity")
    audit_cmd.add_argument("--db", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "init":
            init_db(args.db)
            result = {"ok": True, "db": str(Path(args.db).resolve()), "initialized": True}
        elif args.command == "validate-manifest":
            result = validate_manifest(args.manifest, verify_files=True)
            result["manifest"] = str(Path(args.manifest).resolve())
        elif args.command == "ingest":
            result = ingest_manifest(args.db, args.manifest, dry_run=args.dry_run)
        elif args.command == "paper":
            result = show_paper(args.db, args.paper_id)
        elif args.command == "project" and args.project_command == "add":
            result = add_project_paper(args.db, args.project_id, args.paper_id, args.role)
        elif args.command == "project" and args.project_command == "export":
            result = export_project(args.db, args.project_id, args.format, args.out)
        elif args.command == "audit":
            result = audit_catalog(args.db)
        else:
            raise AssertionError("unhandled command")
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if result.get("ok", True) else 1
    except (CatalogError, ManifestValidationError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
