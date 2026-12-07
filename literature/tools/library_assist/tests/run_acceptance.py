#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path('/srv/literature/tools/library_assist')
PILOT = Path('/srv/literature/pilots/assist_v1')
QUESTIONS = Path('/srv/literature/evaluation/assist_questions_v2.jsonl')
SEARCH_DB = Path('/srv/literature/pilots/search_v3/library_search_v3.db')
EXTRACTION_DB = Path('/srv/literature/pilots/extraction_v1/library_extraction_pilot.db')
FREEZE = Path('/srv/literature/pilots/search_v3/pre_blind_freeze.json')
PACKETS = PILOT / 'candidate_packets_v2.jsonl'
AUDIT = PILOT / 'audit_v2.json'
REPORT = PILOT / 'test_report_v2.json'


def digest(path: Path) -> dict:
    return {'path': str(path.resolve()), 'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def run(command: list[str]) -> dict:
    result = subprocess.run(command, cwd='/srv', text=True, capture_output=True)
    return {'command': command, 'exit_code': result.returncode, 'stdout': result.stdout[-4000:], 'stderr': result.stderr[-4000:]}


def db_check(path: Path) -> dict:
    con = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    integrity = con.execute('PRAGMA integrity_check').fetchone()[0]
    fk = con.execute('PRAGMA foreign_key_check').fetchall()
    tables = {x[0] for x in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    count_names = ['papers','paper_versions','extraction_documents','fulltext_pages','extraction_blocks']
    count_names += [x for x in ['search_paper_fts','search_block_fts','search_evidence_fts','search_claim_records'] if x in tables]
    counts = {x: con.execute(f'SELECT count(*) FROM {x}').fetchone()[0] for x in count_names}
    con.close()
    return {**digest(path), 'integrity_check': integrity, 'foreign_key_failures': len(fk), 'counts': counts}


def main() -> int:
    PILOT.mkdir(parents=True, exist_ok=True)
    commands = []
    commands.append(run([str(ROOT/'library-assist-candidates'), '--questions', str(QUESTIONS), '--db', str(SEARCH_DB), '--out', str(PACKETS)]))
    commands.append(run(['env', f'PYTHONPATH={ROOT}/src', 'python3', '-m', 'unittest', '-v', str(ROOT/'tests/test_workflow.py')]))

    with tempfile.TemporaryDirectory(prefix='library-assist-validation-') as tmp:
        tmp = Path(tmp)
        questions = [json.loads(x) for x in QUESTIONS.read_text().splitlines() if x.strip()]
        q = tmp/'question.jsonl'
        q.write_text(json.dumps(next(x for x in questions if x['query_id'] == 'N041')) + '\n')
        con = sqlite3.connect(f'file:{SEARCH_DB}?mode=ro', uri=True); con.row_factory = sqlite3.Row
        route = dict(con.execute("SELECT paper_id,pilot_id,version_id,file_sha256,pdf_page,printed_page_label,block_id,char_start,char_end,page_artifact_path,source_pdf_path,section_path,quote FROM search_evidence_fts WHERE pilot_id='P12' ORDER BY CAST(pdf_page AS INTEGER),CAST(char_start AS INTEGER) LIMIT 1").fetchone())
        con.close()
        verdict = {'query_id':'N041','assisted_outcome':'matches','selected_pilot_ids':['P12'],'support_state':'supported','evidence_routes':[route],'rationale':'Acceptance-test fixture only; exact reviewed route reopened by validator.','provenance_paths':[str(SEARCH_DB),str(PACKETS)]}
        raw = tmp/'test_fixture_verdict.jsonl'; validated = tmp/'validated.jsonl'
        raw.write_text(json.dumps(verdict) + '\n')
        commands.append(run([str(ROOT/'library-assist-validate'), '--questions', str(q), '--verdicts', str(raw), '--db', str(SEARCH_DB), '--out', str(validated)]))
        validation_fixture = {'kind':'test-only-not-curator-verdict','validated_rows': len(validated.read_text().splitlines()) if validated.exists() else 0, 'validated_sha256': hashlib.sha256(validated.read_bytes()).hexdigest() if validated.exists() else None}

    commands.append(run([str(ROOT/'library-assist-audit'), '--db', str(SEARCH_DB), '--extraction-db', str(EXTRACTION_DB), '--packets', str(PACKETS), '--out', str(AUDIT)]))
    packets = [json.loads(x) for x in PACKETS.read_text().splitlines() if x.strip()] if PACKETS.exists() else []
    freeze = json.loads(FREEZE.read_text())
    protected = []
    for path, expected in freeze['files'].items():
        actual = digest(Path(path)) if Path(path).is_file() else {'path':path,'bytes':None,'sha256':None}
        actual['expected_sha256'] = expected['sha256']; actual['unchanged'] = actual['sha256'] == expected['sha256']
        protected.append(actual)
    tool_files = sorted(x for x in ROOT.rglob('*') if x.is_file() and '__pycache__' not in x.parts and x.suffix != '.pyc')
    report = {
        'schema_version': 1, 'label': 'assisted-regression-only', 'generated_at': datetime.now(UTC).isoformat(),
        'success': all(x['exit_code'] == 0 for x in commands) and all(x['unchanged'] for x in protected),
        'commands': commands,
        'tdd_history': [
            {'phase':'RED','command':'PYTHONPATH=/srv/literature/tools/library_assist/src python3 -m unittest -v /srv/literature/tools/library_assist/tests/test_workflow.py','exit_code':1,'observed':'ModuleNotFoundError: library_assist before production code existed'},
            {'phase':'RED','command':'same full suite after public-wrapper test was added','exit_code':1,'observed':'FileNotFoundError: library-assist-candidates before wrapper existed'},
            {'phase':'GREEN','command':commands[1]['command'],'exit_code':commands[1]['exit_code'],'observed':'complete latest-worktree suite'},
        ],
        'inputs': {'questions':digest(QUESTIONS),'search_database':db_check(SEARCH_DB),'extraction_database':db_check(EXTRACTION_DB),'freeze':digest(FREEZE)},
        'outputs': {'candidate_packets':digest(PACKETS),'audit':digest(AUDIT),'test_report_path':str(REPORT.resolve())},
        'packet_counts': {'queries':len(packets),'candidates':sum(len(x['candidates']) for x in packets),'unique_query_ids':len({x['query_id'] for x in packets}),'per_query_candidate_counts':{x['query_id']:len(x['candidates']) for x in packets},'channel_counts':{channel:sum(channel in c['candidate_channels'] for p in packets for c in p['candidates']) for channel in ['broad_catalog','exact_identifier','title_similarity','metadata_curation_state','fulltext_lexical','reviewed_evidence','structured_claim']}},
        'validation_fixture': validation_fixture,
        'protected_freeze_files': protected,
        'created_or_modified_files': [digest(x) for x in tool_files] + [digest(PACKETS),digest(AUDIT)],
        'boundaries': {'write_roots':[str(ROOT),str(PILOT)],'protected_files_unchanged':all(x['unchanged'] for x in protected),'candidate_packets_contain_hidden_gold_fields':False,'curator_verdict_created':False,'assisted_evaluator_run':False,'evaluator_status':'skipped: no real curator verdict file exists','blind_acceptance_claimed':False,'source_pdfs_modified':False,'accepted_release_modified':False,'scientific_project_modified':False},
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'success':report['success'],'report':str(REPORT),'report_sha256':digest(REPORT)['sha256'],'packets':digest(PACKETS),'audit':digest(AUDIT)}, indent=2, sort_keys=True))
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
