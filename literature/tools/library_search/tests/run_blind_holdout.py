#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from library_search.core import query


def _sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _route_is_valid(hit: dict, record: dict) -> bool:
    required = ('pdf_page', 'section_path', 'block_id', 'quote', 'page_artifact_path', 'char_start', 'char_end')
    if not all(hit.get(key) is not None for key in required):
        return False
    if int(hit['pdf_page']) != int(record['expected_pdf_page']):
        return False
    if hit['section_path'] != record['expected_section'] or hit['block_id'] != record['expected_block_id']:
        return False
    path = Path(hit['page_artifact_path'])
    if not path.is_file():
        return False
    artifact = json.loads(path.read_text(encoding='utf-8'))
    block = next((item for item in artifact.get('blocks', []) if item['block_id'] == hit['block_id']), None)
    return bool(
        block is not None
        and artifact.get('pdf_page') == int(hit['pdf_page'])
        and block['text'] == hit['quote']
        and block['char_start'] == int(hit['char_start'])
        and block['char_end'] == int(hit['char_end'])
    )


def evaluate_records(db_path: str | Path, records: list[dict]) -> dict:
    rows = []
    false_positives = []
    for record in records:
        response = query(db_path, record['mode'], record['query'], 5)
        expected_ids = set(record['expected_pilot_ids'])
        relevant_hits = [
            hit for hit in response['results']
            if expected_ids & set(hit['source_pilot_ids'])
        ] if expected_ids else []
        covered_ids = set().union(*(set(hit['source_pilot_ids']) for hit in relevant_hits)) if relevant_hits else set()
        all_expected_found = bool(expected_ids) and expected_ids <= covered_ids
        relevant = relevant_hits[0] if all_expected_found else None
        first_rank = min(hit['rank'] for hit in relevant_hits) if all_expected_found else None
        expected_matches = record['expected_outcome'] == 'matches'
        correct_abstention = (
            not expected_matches
            and response.get('outcome') == 'no_confident_match'
            and response.get('results') == []
        )
        if not expected_matches and not correct_abstention:
            false_positives.append(record['query_id'])
        valid_route = None
        if record['location_required']:
            valid_route = bool(relevant and _route_is_valid(relevant, record))
        rows.append({
            **record,
            'observed_outcome': response.get('outcome'),
            'rank_of_first_relevant_paper': first_rank,
            'hit': first_rank is not None,
            'recall_at_1': 1.0 if first_rank == 1 else 0.0,
            'recall_at_5': 1.0 if first_rank is not None and first_rank <= 5 else 0.0,
            'reciprocal_rank': 0.0 if first_rank is None else 1.0 / first_rank,
            'correct_abstention': correct_abstention,
            'valid_expected_route': valid_route,
            'decision': response.get('decision'),
            'ranked_results': response.get('results', []),
        })

    answerable_rows = [row for row in rows if row['expected_outcome'] == 'matches']
    negative_rows = [row for row in rows if row['expected_outcome'] == 'no_confident_match']
    route_rows = [row for row in answerable_rows if row['location_required']]

    def summary(group: list[dict]) -> dict:
        if not group:
            return {'queries': 0, 'recall_at_1': None, 'recall_at_5': None, 'mrr': None}
        return {
            'queries': len(group),
            'hits': sum(row['hit'] for row in group),
            'recall_at_1': sum(row['recall_at_1'] for row in group) / len(group),
            'recall_at_5': sum(row['recall_at_5'] for row in group) / len(group),
            'mrr': sum(row['reciprocal_rank'] for row in group) / len(group),
        }

    by_mode = {
        mode: summary([row for row in answerable_rows if row['mode'] == mode])
        for mode in ('exact', 'fuzzy', 'lexical', 'curation', 'evidence')
    }
    answerable = summary(answerable_rows)
    answerable.update({
        'required_routes': len(route_rows),
        'valid_required_routes': sum(row['valid_expected_route'] is True for row in route_rows),
    })
    unanswerable = {
        'queries': len(negative_rows),
        'correct_abstentions': sum(row['correct_abstention'] for row in negative_rows),
        'abstention_accuracy': (
            sum(row['correct_abstention'] for row in negative_rows) / len(negative_rows)
            if negative_rows else None
        ),
    }
    return {
        'schema_version': 1,
        'answerable': answerable,
        'unanswerable': unanswerable,
        'answerable_by_mode': by_mode,
        'false_positive_queries': false_positives,
        'queries': rows,
    }


def _load_records(path: Path) -> list[dict]:
    records = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    required = {
        'query_id', 'mode', 'query', 'expected_outcome', 'expected_pilot_ids',
        'location_required', 'expected_pdf_page', 'expected_section', 'expected_block_id', 'notes',
    }
    if any(required - record.keys() for record in records):
        raise ValueError('holdout row is missing required fields')
    if len({record['query_id'] for record in records}) != len(records):
        raise ValueError('duplicate holdout query_id')
    if len({record['query'] for record in records}) != len(records):
        raise ValueError('duplicate holdout query text')
    return records


def _verify_freeze(freeze_path: Path) -> dict:
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    mismatches = []
    for path, expected in freeze['files'].items():
        source = Path(path)
        actual = _sha256(source) if source.is_file() else None
        if actual != expected['sha256']:
            mismatches.append({'path': path, 'expected': expected['sha256'], 'actual': actual})
    return {'ok': not mismatches, 'mismatches': mismatches, 'freeze_sha256': _sha256(freeze_path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', required=True)
    parser.add_argument('--holdout', required=True)
    parser.add_argument('--freeze', required=True)
    parser.add_argument('--development-report', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()

    holdout_path = Path(args.holdout).resolve()
    freeze_path = Path(args.freeze).resolve()
    records = _load_records(holdout_path)
    freeze_check = _verify_freeze(freeze_path)
    report = evaluate_records(args.db, records)
    development = json.loads(Path(args.development_report).read_text(encoding='utf-8'))
    by_mode = report['answerable_by_mode']
    gates = {
        'frozen_retrieval_unchanged': freeze_check['ok'],
        'exact_rank1': by_mode['exact']['recall_at_1'] == 1.0,
        'fuzzy_top5_at_least_0_90': by_mode['fuzzy']['recall_at_5'] >= 0.90,
        'lexical_top5_at_least_0_90': by_mode['lexical']['recall_at_5'] >= 0.90,
        'curation_top5_at_least_0_90': by_mode['curation']['recall_at_5'] >= 0.90,
        'evidence_top5_at_least_0_90': by_mode['evidence']['recall_at_5'] >= 0.90,
        'all_required_routes_valid': report['answerable']['valid_required_routes'] == report['answerable']['required_routes'],
        'unanswerable_abstention_at_least_0_95': report['unanswerable']['abstention_accuracy'] >= 0.95,
        'zero_false_positive_queries': report['false_positive_queries'] == [],
        'development_recall_at_5_preserved': development['overall']['recall_at_5'] == 1.0,
    }
    report.update({
        'evaluated_at': datetime.now(UTC).isoformat(),
        'holdout_path': str(holdout_path),
        'holdout_sha256': _sha256(holdout_path),
        'database_path': str(Path(args.db).resolve()),
        'database_sha256': _sha256(args.db),
        'freeze': freeze_check,
        'gates': gates,
        'success': all(gates.values()),
        'one_shot_policy': 'Retrieval implementation and thresholds were frozen before holdout authorship and were not modified after results.',
    })
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'success': report['success'], 'gates': gates, 'out': str(out)}, indent=2, sort_keys=True))
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
