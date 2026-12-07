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

ROOT = Path('/srv/literature/tools/library_search')
CLI = ROOT / 'library-search'
CATALOG_BASELINE = Path('/srv/literature/pilots/pilot_v1/library_pilot.db')
EXTRACTION_BASELINE = Path('/srv/literature/pilots/extraction_v1/library_extraction_pilot.db')
MANIFEST = Path('/srv/literature/pilots/pilot_v1/verified_manifest.jsonl')
GOLD = Path('/srv/literature/evaluation/gold_queries_v1.jsonl')
JUDGMENTS = Path('/srv/literature/evaluation/relevance_judgments_v2.csv')
OUT = Path('/srv/literature/pilots/search_v1')
DB = OUT / 'library_search_pilot.db'
EVALUATION = OUT / 'search_evaluation_report.json'
SAMPLES = OUT / 'query_samples.jsonl'
REPORT = OUT / 'search_test_report.json'


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot(path: Path) -> dict:
    stat = path.stat()
    return {'path': str(path), 'size': stat.st_size, 'mtime_ns': stat.st_mtime_ns, 'inode': stat.st_ino, 'sha256': sha(path)}


def source_paths() -> list[Path]:
    return [Path(row['pdf']) for row in map(json.loads, MANIFEST.read_text(encoding='utf-8').splitlines()) if row.get('pdf')]


def run(command: list[str], *, cwd: Path = ROOT, env: dict | None = None) -> dict:
    started = datetime.now(UTC).isoformat()
    completed = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True, check=False)
    return {
        'command': ' '.join(command),
        'started_at': started,
        'completed_at': datetime.now(UTC).isoformat(),
        'exit_code': completed.returncode,
        'stdout': completed.stdout,
        'stderr': completed.stderr,
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    source_before = {str(path): snapshot(path) for path in source_paths()}
    catalog_before = snapshot(CATALOG_BASELINE)
    extraction_before = snapshot(EXTRACTION_BASELINE)
    shutil.copy2(EXTRACTION_BASELINE, DB)

    no_bytecode = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
    commands = [
        run([str(ROOT / '.venv/bin/python'), '-m', 'unittest', 'discover', '-s', 'tests', '-v'], env=no_bytecode),
        run(['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=Path('/srv/literature/tools/libraryctl'), env={**no_bytecode, 'PYTHONPATH': 'src'}),
        run([str(Path('/srv/literature/tools/evidence_extract/.venv/bin/python')), '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=Path('/srv/literature/tools/evidence_extract'), env=no_bytecode),
        run([str(CLI), 'build', '--db', str(DB)], env=no_bytecode),
        run([str(CLI), 'query', '--db', str(DB), '--mode', 'exact', '--query', 'https://doi.org/10.1126/SCIIMMUNOL.ADJ3945', '--limit', '5'], env=no_bytecode),
        run([str(CLI), 'query', '--db', str(DB), '--mode', 'evidence', '--query', 'Locate the protocol steps that place spatially aligned IHC or H&E information into a Scanpy-compatible AnnData object.', '--limit', '5'], env=no_bytecode),
        run([str(CLI), 'query', '--db', str(DB), '--mode', 'semantic', '--query', '哪篇文章证明树突状细胞内在的STING信号对抗肿瘤免疫很重要？', '--limit', '5'], env=no_bytecode),
        run([str(CLI), 'evaluate', '--db', str(DB), '--gold', str(GOLD), '--out', str(EVALUATION)], env=no_bytecode),
        run([str(CLI), 'audit', '--db', str(DB)], env=no_bytecode),
    ]

    evaluation = json.loads(EVALUATION.read_text(encoding='utf-8')) if EVALUATION.is_file() else {}
    audit_result = json.loads(commands[-1]['stdout']) if commands[-1]['exit_code'] == 0 else {}
    sample_ids = {'Q001', 'Q006', 'Q011', 'Q036', 'Q039', 'Q040', 'Q021'}
    samples = [row for row in evaluation.get('queries', []) if row['query_id'] in sample_ids]
    SAMPLES.write_text(''.join(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n' for row in samples), encoding='utf-8')

    with sqlite3.connect(DB) as conn:
        reopen = {
            'integrity_check': conn.execute('PRAGMA integrity_check').fetchone()[0],
            'foreign_key_failures': len(conn.execute('PRAGMA foreign_key_check').fetchall()),
            'papers': conn.execute('SELECT count(*) FROM papers').fetchone()[0],
            'extraction_blocks': conn.execute('SELECT count(*) FROM extraction_blocks').fetchone()[0],
            'search_paper_fts': conn.execute('SELECT count(*) FROM search_paper_fts').fetchone()[0],
            'search_block_fts': conn.execute('SELECT count(*) FROM search_block_fts').fetchone()[0],
        }

    source_after = {str(path): snapshot(path) for path in source_paths()}
    catalog_after = snapshot(CATALOG_BASELINE)
    extraction_after = snapshot(EXTRACTION_BASELINE)
    modes = evaluation.get('modes', {})
    with JUDGMENTS.open(encoding='utf-8', newline='') as handle:
        judgment_rows = list(csv.DictReader(handle))
    evaluated_by_id = {row['query_id']: row for row in evaluation.get('queries', [])}

    def curator_route_matches(query_id: str) -> bool:
        expected_rows = [row for row in judgment_rows if row['query_id'] == query_id]
        if not expected_rows or any(row['judgment_status'] != 'paper-verified; evidence-curator-verified' for row in expected_rows):
            return False
        query_row = evaluated_by_id.get(query_id, {})
        expected_ids = {row['expected_pilot_id'] for row in expected_rows}
        expected_page = {int(row['expected_page']) for row in expected_rows}
        expected_section = {row['expected_section'] for row in expected_rows}
        return any(
            expected_ids <= set(hit.get('source_pilot_ids', []))
            and hit.get('pdf_page') in expected_page
            and hit.get('section_path') in expected_section
            and all(hit.get(key) is not None for key in ('block_id', 'quote', 'page_artifact_path', 'char_start', 'char_end'))
            for hit in query_row.get('ranked_results', [])[:5]
        )

    scoped_gates = {
        'exact_rank1': modes.get('exact', {}).get('recall_at_1') == 1.0,
        'fuzzy_top5': modes.get('fuzzy', {}).get('recall_at_5') == 1.0,
        'lexical_top5': modes.get('lexical', {}).get('recall_at_5') == 1.0,
        'curation_top5': modes.get('curation', {}).get('recall_at_5') == 1.0,
        'evidence_top5': modes.get('evidence', {}).get('recall_at_5') == 1.0,
        'all_required_routes_valid': all(
            row['valid_source_route'] is True
            for row in evaluation.get('queries', [])
            if row['included_in_score'] and row['location_required']
        ),
        'q039_curator_gold_route': curator_route_matches('Q039'),
        'q040_curator_gold_route': curator_route_matches('Q040'),
        'semantic_abstentions': evaluation.get('scope', {}).get('unsupported_query_ids') == [f'Q{i:03d}' for i in range(21, 36)],
        'scoped_denominator_25': evaluation.get('overall', {}).get('denominator') == 25,
        'all_scoped_hit_top5': evaluation.get('overall', {}).get('hits_at_5') == 25.0,
    }
    exact_response = json.loads(commands[4]['stdout']) if commands[4]['exit_code'] == 0 else {}
    evidence_response = json.loads(commands[5]['stdout']) if commands[5]['exit_code'] == 0 else {}
    semantic_response = json.loads(commands[6]['stdout']) if commands[6]['exit_code'] == 0 else {}
    public_cli_checks = {
        'exact_deduplicates_p01_p02': exact_response.get('results', [{}])[0].get('source_pilot_ids') == ['P01', 'P02'],
        'evidence_has_route': bool(evidence_response.get('results')) and all(
            evidence_response['results'][0].get(key) is not None
            for key in ('pdf_page', 'block_id', 'quote', 'page_artifact_path')
        ),
        'evidence_returns_specific_protocol_step': bool(evidence_response.get('results'))
        and evidence_response['results'][0].get('pdf_page') == 15
        and 'Step 7' in (evidence_response['results'][0].get('section_path') or '')
        and 'adata' in (evidence_response['results'][0].get('quote') or '').lower(),
        'semantic_abstains': semantic_response.get('supported') is False and semantic_response.get('results') == [],
    }
    expected_reopen = {
        'integrity_check': 'ok', 'foreign_key_failures': 0, 'papers': 19,
        'extraction_blocks': 5667, 'search_paper_fts': 19, 'search_block_fts': 5667,
    }
    success = (
        all(item['exit_code'] == 0 for item in commands)
        and reopen == expected_reopen
        and all(scoped_gates.values())
        and all(public_cli_checks.values())
        and audit_result.get('ok') is True
        and audit_result.get('routes_checked') == 5667
        and source_before == source_after
        and catalog_before == catalog_after
        and extraction_before == extraction_after
        and len(samples) == len(sample_ids)
    )
    artifact_paths = [DB, EVALUATION, SAMPLES]
    report = {
        'report_version': 1,
        'generated_at': datetime.now(UTC).isoformat(),
        'success': success,
        'artifacts': {
            'implementation_root': str(ROOT),
            'database': str(DB),
            'evaluation': str(EVALUATION),
            'query_samples': str(SAMPLES),
            'curator_judgments': str(JUDGMENTS),
            'report': str(REPORT),
            'files': {str(path): {'bytes': path.stat().st_size, 'sha256': sha(path)} for path in artifact_paths},
        },
        'commands': commands,
        'reopen_checks': reopen,
        'expected_reopen_checks': expected_reopen,
        'scoped_gates': scoped_gates,
        'public_cli_checks': public_cli_checks,
        'evaluation_summary': {'scope': evaluation.get('scope'), 'modes': modes, 'overall': evaluation.get('overall')},
        'curator_judgments_snapshot': snapshot(JUDGMENTS),
        'audit': audit_result,
        'source_files_checked': len(source_before),
        'source_snapshots_unchanged': source_before == source_after,
        'catalog_baseline_unchanged': catalog_before == catalog_after,
        'extraction_baseline_unchanged': extraction_before == extraction_after,
        'catalog_snapshot': catalog_after,
        'extraction_snapshot': extraction_after,
        'limitations': [
            'Q021-Q035 semantic queries are explicitly unsupported and excluded from the scored denominator.',
            'Immutable relevance_judgments_v1.csv retains historical TBD locations; additive relevance_judgments_v2.csv contains curator-verified Q039/Q040 page and section gold routes.',
            'This pilot does not include OCR, embeddings, Qdrant, LLM answer generation, UI, or production promotion.',
        ],
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({
        'success': success,
        'report': str(REPORT),
        'reopen': reopen,
        'scoped_gates': scoped_gates,
        'public_cli_checks': public_cli_checks,
        'command_exit_codes': [item['exit_code'] for item in commands],
    }, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
