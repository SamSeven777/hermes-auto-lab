from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import SearchError, audit, build_index, evaluate, query


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='library-search', description='Runyu Lab bounded SQLite retrieval pilot')
    commands = parser.add_subparsers(dest='command', required=True)

    build = commands.add_parser('build', help='rebuild derived FTS5 indexes')
    build.add_argument('--db', required=True)
    build.add_argument('--evidence-review')
    build.add_argument('--claims')

    search = commands.add_parser('query', help='query exact, lexical, fuzzy, curation, claim, or evidence indexes')
    search.add_argument('--db', required=True)
    search.add_argument('--mode', choices=('exact', 'lexical', 'fuzzy', 'curation', 'claim', 'evidence', 'semantic'), required=True)
    search.add_argument('--query', required=True)
    search.add_argument('--limit', type=int, default=5)

    evaluation = commands.add_parser('evaluate', help='evaluate against the fixed gold-query set')
    evaluation.add_argument('--db', required=True)
    evaluation.add_argument('--gold', required=True)
    evaluation.add_argument('--out', required=True)

    audit_cmd = commands.add_parser('audit', help='audit search indexes and source routes')
    audit_cmd.add_argument('--db', required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == 'build':
            kwargs = {}
            if args.evidence_review:
                kwargs['evidence_review_path'] = args.evidence_review
            if args.claims:
                kwargs['claims_path'] = args.claims
            result = build_index(args.db, **kwargs)
        elif args.command == 'query':
            result = query(args.db, args.mode, args.query, args.limit)
        elif args.command == 'evaluate':
            result = evaluate(args.db, args.gold)
            out = Path(args.out).resolve()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
            result = {**result, 'out': str(out)}
        elif args.command == 'audit':
            result = audit(args.db)
        else:
            raise AssertionError('unhandled command')
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if result.get('ok', True) else 1
    except (SearchError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
