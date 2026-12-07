from __future__ import annotations

import argparse
import json
import sys

from .core import (
    ExtractionError,
    audit_extraction,
    run_extraction,
    show_pages,
    validate_extraction_manifest,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="evidence-extract")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate")
    validate.add_argument("--manifest", required=True)
    run = sub.add_parser("run")
    run.add_argument("--db", required=True)
    run.add_argument("--manifest", required=True)
    run.add_argument("--out-root", required=True)
    run.add_argument("--pilot-id", default="extraction-v1")
    show = sub.add_parser("show")
    show.add_argument("--out-root", required=True)
    show.add_argument("--pilot-id", required=True)
    show.add_argument("--page", required=True, type=int)
    audit = sub.add_parser("audit")
    audit.add_argument("--db", required=True)
    audit.add_argument("--out-root", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate":
            result = validate_extraction_manifest(args.manifest)
        elif args.command == "run":
            result = run_extraction(args.db, args.manifest, args.out_root, args.pilot_id)
        elif args.command == "show":
            result = show_pages(args.out_root, args.pilot_id, args.page)
        else:
            result = audit_extraction(args.db, args.out_root)
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if result.get("ok", True) else 1
    except (ExtractionError, OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
