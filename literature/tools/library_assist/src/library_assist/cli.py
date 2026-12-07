from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import WorkflowError, audit_workflow, evaluate_files, generate_packets, validate_verdicts

DEFAULT_SEARCH_DB = '/srv/literature/pilots/search_v3/library_search_v3.db'
DEFAULT_EXTRACTION_DB = '/srv/literature/pilots/extraction_v1/library_extraction_pilot.db'
DEFAULT_QUESTIONS = '/srv/literature/evaluation/assist_questions_v2.jsonl'
DEFAULT_PACKETS = '/srv/literature/pilots/assist_v1/candidate_packets_v2.jsonl'


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog='library-assist')
    sub = root.add_subparsers(dest='command', required=True)
    candidate = sub.add_parser('candidates')
    candidate.add_argument('--questions', default=DEFAULT_QUESTIONS)
    candidate.add_argument('--db', default=DEFAULT_SEARCH_DB)
    candidate.add_argument('--out', default=DEFAULT_PACKETS)
    validate = sub.add_parser('validate')
    validate.add_argument('--verdicts', required=True)
    validate.add_argument('--questions', default=DEFAULT_QUESTIONS)
    validate.add_argument('--db', default=DEFAULT_SEARCH_DB)
    validate.add_argument('--out', required=True)
    evaluate = sub.add_parser('evaluate')
    evaluate.add_argument('--validated-verdicts', required=True)
    evaluate.add_argument('--hidden-gold', required=True)
    evaluate.add_argument('--db', default=DEFAULT_SEARCH_DB)
    evaluate.add_argument('--out', required=True)
    audit = sub.add_parser('audit')
    audit.add_argument('--db', default=DEFAULT_SEARCH_DB)
    audit.add_argument('--extraction-db', default=DEFAULT_EXTRACTION_DB)
    audit.add_argument('--packets')
    audit.add_argument('--validated-verdicts')
    audit.add_argument('--out')
    return root


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == 'candidates':
            report = generate_packets(args.questions, args.db, args.out)
        elif args.command == 'validate':
            report = validate_verdicts(args.verdicts, args.db, args.out, args.questions)
        elif args.command == 'evaluate':
            report = evaluate_files(args.validated_verdicts, args.hidden_gold, args.db, args.out)
        else:
            report = audit_workflow(args.db, args.extraction_db, args.packets, args.validated_verdicts)
            if args.out:
                target = Path(args.out); target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if report.get('ok', True) else 1
    except (WorkflowError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
