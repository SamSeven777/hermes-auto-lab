from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Iterable

LABEL = 'assisted-regression-only'
FORBIDDEN_QUESTION_PREFIXES = ('expected_', 'gold', 'hidden_')
VERDICT_FIELDS = {
    'query_id', 'assisted_outcome', 'selected_pilot_ids', 'support_state',
    'evidence_routes', 'rationale', 'provenance_paths',
}
ROUTE_FIELDS = (
    'paper_id', 'pilot_id', 'version_id', 'file_sha256', 'pdf_page',
    'printed_page_label', 'block_id', 'char_start', 'char_end',
    'page_artifact_path', 'source_pdf_path', 'section_path', 'quote',
)
OUTCOMES = {'matches', 'no_confident_match'}
SUPPORT_STATES = {'supported', 'contradicted', 'absent', 'unknown'}


class WorkflowError(RuntimeError):
    pass


def _connect(path: str | Path) -> sqlite3.Connection:
    uri = f"file:{Path(path).resolve()}?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys=ON')
    return con


def _jsonl(path: str | Path) -> list[dict]:
    rows = []
    for line_number, line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise WorkflowError(f'{path}:{line_number}: invalid JSON: {exc}') from exc
        if not isinstance(row, dict):
            raise WorkflowError(f'{path}:{line_number}: row must be an object')
        rows.append(row)
    return rows


def _write_jsonl(path: str | Path, rows: Iterable[dict]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(''.join(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n' for row in rows), encoding='utf-8')


def sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _tokens(text: str) -> list[str]:
    stop = {'a','an','and','are','as','at','be','for','from','in','is','it','of','on','or','that','the','to','which','where','who','with','show','find','locate'}
    return [x for x in re.findall(r'[a-z0-9]+', text.lower()) if len(x) > 1 and x not in stop]


def _overlap(query_tokens: set[str], text: str) -> int:
    candidate = set(_tokens(text))
    return len(query_tokens & candidate)


def _normalized_doi(text: str) -> str | None:
    match = re.search(r'10\.\d{4,9}/[^\s]+', text, re.I)
    return match.group(0).rstrip('.,;)]}').lower() if match else None


def _route(row: sqlite3.Row, *, quote_key: str = 'text', section_path=None) -> dict:
    result = {key: row[key] for key in ROUTE_FIELDS if key in row.keys()}
    result['pdf_page'] = int(row['pdf_page'])
    result['char_start'] = int(row['char_start'])
    result['char_end'] = int(row['char_end'])
    if 'quote' not in result:
        result['quote'] = row[quote_key]
    if 'section_path' not in result:
        result['section_path'] = section_path
    return result


def _question_rows(path: str | Path) -> list[dict]:
    rows = _jsonl(path)
    seen = set()
    for row in rows:
        forbidden = [key for key in row if key.startswith(FORBIDDEN_QUESTION_PREFIXES)]
        if forbidden:
            raise WorkflowError(f'question-only input contains hidden gold fields: {forbidden}')
        if not isinstance(row.get('query_id'), str) or not row['query_id'] or not isinstance(row.get('query'), str) or not row['query'].strip():
            raise WorkflowError('each question requires nonempty query_id and query')
        if row['query_id'] in seen:
            raise WorkflowError(f"duplicate query_id: {row['query_id']}")
        seen.add(row['query_id'])
    return rows


def generate_packets(question_path: str | Path, db_path: str | Path, out_path: str | Path) -> dict:
    questions = _question_rows(question_path)
    packets = []
    with _connect(db_path) as con:
        papers = list(con.execute('SELECT * FROM papers ORDER BY paper_id'))
        identifiers_by_paper = defaultdict(list)
        for row in con.execute('SELECT * FROM identifiers ORDER BY paper_id,is_canonical DESC,identifier_type,normalized_value'):
            identifiers_by_paper[row['paper_id']].append(dict(row))
        versions_by_paper = defaultdict(list)
        for row in con.execute('SELECT * FROM paper_versions ORDER BY paper_id,source_pilot_id'):
            versions_by_paper[row['paper_id']].append(dict(row))
        issues_by_paper = defaultdict(list)
        for row in con.execute('SELECT pilot_id,paper_id,severity,issue_type,message,source FROM validation_issues ORDER BY paper_id,issue_id'):
            issues_by_paper[row['paper_id']].append(dict(row))
        documents_by_paper = defaultdict(list)
        for row in con.execute('SELECT pilot_id,paper_id,version_id,status,extraction_method,page_count,source_path,file_sha256 FROM extraction_documents ORDER BY paper_id,pilot_id'):
            documents_by_paper[row['paper_id']].append(dict(row))
        evidence_by_paper = defaultdict(list)
        for row in con.execute('SELECT paper_id,pilot_id,version_id,file_sha256,pdf_page,printed_page_label,block_id,char_start,char_end,page_artifact_path,source_pdf_path,section_path,quote,verification_status FROM search_evidence_fts ORDER BY paper_id,pilot_id,CAST(pdf_page AS INTEGER),CAST(char_start AS INTEGER)'):
            item = _route(row, quote_key='quote')
            item['verification_status'] = row['verification_status']
            evidence_by_paper[row['paper_id']].append(item)
        claims_by_paper = defaultdict(list)
        for row in con.execute('SELECT * FROM search_claim_records ORDER BY paper_id,claim_id'):
            claim = dict(row)
            if row['paper_id'] and row['evidence_block_id']:
                evidence = con.execute(
                    'SELECT b.paper_id,b.pilot_id,b.version_id,b.file_sha256,b.pdf_page,p.printed_page_label,b.block_id,b.char_start,b.char_end,'
                    'p.page_artifact_path,d.source_path AS source_pdf_path,b.text '
                    'FROM extraction_blocks b JOIN fulltext_pages p ON p.run_id=b.run_id AND p.pilot_id=b.pilot_id AND p.pdf_page=b.pdf_page '
                    'JOIN extraction_documents d ON d.run_id=b.run_id AND d.pilot_id=b.pilot_id '
                    'WHERE b.paper_id=? AND b.block_id=? ORDER BY b.pilot_id LIMIT 1',
                    (row['paper_id'], row['evidence_block_id']),
                ).fetchone()
                claim['evidence_route'] = _route(evidence, section_path=None) if evidence else None
            else:
                claim['evidence_route'] = None
            claims_by_paper[row['paper_id']].append(claim)

        for question in questions:
            text = question['query']
            qtokens = set(_tokens(text))
            doi = _normalized_doi(text)
            exact_paper_ids = set()
            if doi:
                exact_paper_ids = {r[0] for r in con.execute('SELECT paper_id FROM identifiers WHERE identifier_type=? AND normalized_value=?', ('doi', doi))}
            lexical_by_paper = defaultdict(list)
            if qtokens:
                expression = ' OR '.join(f'"{token}"' for token in sorted(qtokens))
                sql = ('SELECT paper_id,pilot_id,version_id,file_sha256,pdf_page,printed_page_label,block_id,char_start,char_end,'
                       'page_artifact_path,source_pdf_path,text FROM search_block_fts WHERE search_block_fts MATCH ? LIMIT 2000')
                for row in con.execute(sql, (expression,)):
                    score = _overlap(qtokens, row['text'])
                    if score:
                        item = _route(row)
                        item['matched_query_terms'] = score
                        lexical_by_paper[row['paper_id']].append(item)
                for routes in lexical_by_paper.values():
                    routes.sort(key=lambda x: (-x['matched_query_terms'], x['pilot_id'], x['pdf_page'], x['char_start']))
            candidates = []
            for paper in papers:
                paper_id = paper['paper_id']
                title_score = round(100 * SequenceMatcher(None, text.lower(), paper['title'].lower()).ratio(), 3)
                metadata_text = json.dumps({
                    'paper': dict(paper), 'versions': versions_by_paper[paper_id],
                    'issues': issues_by_paper[paper_id], 'documents': documents_by_paper[paper_id],
                }, ensure_ascii=False)
                channels = ['broad_catalog']
                if paper_id in exact_paper_ids:
                    channels.append('exact_identifier')
                if title_score > 0:
                    channels.append('title_similarity')
                if _overlap(qtokens, metadata_text):
                    channels.append('metadata_curation_state')
                if lexical_by_paper[paper_id]:
                    channels.append('fulltext_lexical')
                reviewed = sorted(
                    evidence_by_paper[paper_id],
                    key=lambda r: (-_overlap(qtokens, f"{r['section_path']} {r['quote']}"), r['pilot_id'], r['pdf_page'], r['char_start'])
                )
                if reviewed and _overlap(qtokens, ' '.join(r['quote'] for r in reviewed)):
                    channels.append('reviewed_evidence')
                claims = claims_by_paper[paper_id]
                if claims and _overlap(qtokens, json.dumps(claims)):
                    channels.append('structured_claim')
                candidates.append({
                    'paper_id': paper_id, 'title': paper['title'], 'journal': paper['journal'],
                    'year': paper['year'], 'publication_type': paper['publication_type'],
                    'paper_status': paper['status'], 'source_pilot_ids': [x['source_pilot_id'] for x in versions_by_paper[paper_id]],
                    'identifiers': identifiers_by_paper[paper_id], 'versions': versions_by_paper[paper_id],
                    'validation_issues': issues_by_paper[paper_id], 'extraction_documents': documents_by_paper[paper_id],
                    'candidate_channels': channels, 'title_similarity_score': title_score,
                    'fulltext_lexical_routes': lexical_by_paper[paper_id][:3],
                    'reviewed_evidence_routes': reviewed[:3], 'structured_claims': claims,
                })
            candidates.sort(key=lambda c: (
                -('exact_identifier' in c['candidate_channels']),
                -('structured_claim' in c['candidate_channels']),
                -('reviewed_evidence' in c['candidate_channels']),
                -max([r['matched_query_terms'] for r in c['fulltext_lexical_routes']] or [0]),
                -c['title_similarity_score'], c['paper_id'],
            ))
            packets.append({
                'schema_version': 1, 'label': LABEL, 'query_id': question['query_id'],
                'query': text, 'mode_hint': question.get('mode'),
                'location_required_hint': question.get('location_required'),
                'candidate_policy': 'recall-oriented-all-canonical-papers-with-multi-channel-details',
                'source_database_path': str(Path(db_path).resolve()),
                'source_database_sha256': sha256(db_path), 'candidates': candidates,
            })
    _write_jsonl(out_path, packets)
    return {'ok': True, 'label': LABEL, 'packet_count': len(packets), 'candidate_count': sum(len(x['candidates']) for x in packets), 'out_path': str(Path(out_path).resolve()), 'out_sha256': sha256(out_path)}


def _exact_db_route(con: sqlite3.Connection, route: dict) -> sqlite3.Row | None:
    reviewed = con.execute(
        'SELECT paper_id,pilot_id,version_id,file_sha256,pdf_page,printed_page_label,block_id,char_start,char_end,page_artifact_path,source_pdf_path,section_path,quote '
        'FROM search_evidence_fts WHERE pilot_id=? AND block_id=?',
        (route.get('pilot_id'), route.get('block_id')),
    ).fetchone()
    if reviewed is not None:
        return reviewed
    return con.execute(
        'SELECT b.paper_id,b.pilot_id,b.version_id,b.file_sha256,b.pdf_page,p.printed_page_label,b.block_id,b.char_start,b.char_end,'
        'p.page_artifact_path,d.source_path AS source_pdf_path,? AS section_path,b.text AS quote '
        'FROM extraction_blocks b JOIN fulltext_pages p ON p.run_id=b.run_id AND p.pilot_id=b.pilot_id AND p.pdf_page=b.pdf_page '
        'JOIN extraction_documents d ON d.run_id=b.run_id AND d.pilot_id=b.pilot_id WHERE b.pilot_id=? AND b.block_id=?',
        (route.get('section_path'), route.get('pilot_id'), route.get('block_id')),
    ).fetchone()


def _verify_route(con: sqlite3.Connection, route: dict, query_id: str) -> dict:
    locator_fields = ('pilot_id', 'pdf_page', 'section_path', 'block_id', 'page_artifact_path')
    missing = [key for key in locator_fields if key not in route]
    if missing:
        raise WorkflowError(f'{query_id}: evidence route missing locator fields: {missing}')
    db_row = _exact_db_route(con, route)
    expected = dict(db_row) if db_row is not None else None
    normalized = dict(route)
    for key in ('pdf_page', 'char_start', 'char_end'):
        if key not in normalized:
            continue
        try:
            normalized[key] = int(normalized[key])
        except (TypeError, ValueError):
            raise WorkflowError(f'{query_id}: route {key} must be an integer')
    if expected is None or any(normalized[key] != expected[key] for key in normalized if key in ROUTE_FIELDS):
        raise WorkflowError(f'{query_id}: evidence route does not exactly match reviewed database route')
    path = Path(expected['page_artifact_path'])
    if not path.is_file():
        raise WorkflowError(f'{query_id}: evidence page artifact does not exist: {path}')
    artifact = json.loads(path.read_text(encoding='utf-8'))
    block = next((x for x in artifact.get('blocks', []) if x.get('block_id') == expected['block_id']), None)
    if not block or artifact.get('pdf_page') != int(expected['pdf_page']) or block.get('text') != expected['quote'] or block.get('char_start') != int(expected['char_start']) or block.get('char_end') != int(expected['char_end']):
        raise WorkflowError(f'{query_id}: evidence route does not exactly reopen in page artifact')
    return expected


def validate_verdicts(verdict_path: str | Path, db_path: str | Path, out_path: str | Path, question_path: str | Path | None = None) -> dict:
    rows = _jsonl(verdict_path)
    if not rows:
        raise WorkflowError('verdict file is empty')
    expected_queries = {x['query_id'] for x in _question_rows(question_path)} if question_path else None
    seen = set()
    validated = []
    with _connect(db_path) as con:
        valid_ids = {x[0] for x in con.execute('SELECT source_pilot_id FROM paper_versions')}
        for row in rows:
            if set(row) != VERDICT_FIELDS:
                raise WorkflowError(f"{row.get('query_id', '?')}: verdict fields must be exactly {sorted(VERDICT_FIELDS)}")
            query_id = row['query_id']
            if not isinstance(query_id, str) or not query_id or query_id in seen:
                raise WorkflowError(f'invalid or duplicate query_id: {query_id}')
            seen.add(query_id)
            if row['assisted_outcome'] not in OUTCOMES or row['support_state'] not in SUPPORT_STATES:
                raise WorkflowError(f'{query_id}: invalid outcome or support_state')
            ids = row['selected_pilot_ids']
            routes = row['evidence_routes']
            if not isinstance(ids, list) or len(ids) != len(set(ids)) or any(x not in valid_ids for x in ids):
                raise WorkflowError(f'{query_id}: selected_pilot_ids must be unique known source IDs')
            if row['assisted_outcome'] == 'no_confident_match' and ids:
                raise WorkflowError(f'{query_id}: no_confident_match requires empty selected_pilot_ids')
            if row['assisted_outcome'] == 'no_confident_match' and routes:
                raise WorkflowError(f'{query_id}: no_confident_match requires empty evidence_routes')
            if row['assisted_outcome'] == 'matches' and not ids:
                raise WorkflowError(f'{query_id}: matches requires selected_pilot_ids')
            if not isinstance(routes, list):
                raise WorkflowError(f'{query_id}: evidence_routes must be a list')
            enriched_routes = []
            for route in routes:
                if not isinstance(route, dict) or route.get('pilot_id') not in ids:
                    raise WorkflowError(f'{query_id}: each evidence route must belong to a selected pilot ID')
                enriched_routes.append(_verify_route(con, route, query_id))
            if not isinstance(row['rationale'], str) or not row['rationale'].strip():
                raise WorkflowError(f'{query_id}: rationale must be nonempty')
            paths = row['provenance_paths']
            if not isinstance(paths, list) or not paths or any(not isinstance(x, str) or not Path(x).exists() for x in paths):
                raise WorkflowError(f'{query_id}: provenance_paths must be nonempty existing paths')
            validated.append({**row, 'evidence_routes': enriched_routes, 'validation_label': LABEL, 'validation_status': 'valid'})
    if expected_queries is not None and seen != expected_queries:
        raise WorkflowError(f'verdict query IDs do not exactly match questions; missing={sorted(expected_queries-seen)} extra={sorted(seen-expected_queries)}')
    _write_jsonl(out_path, validated)
    return {'ok': True, 'label': LABEL, 'validated_count': len(validated), 'out_path': str(Path(out_path).resolve()), 'out_sha256': sha256(out_path)}


def _ratio(numerator: int, denominator: int):
    return numerator / denominator if denominator else None


def evaluate_assisted(verdicts: list[dict], gold: list[dict], db_path: str | Path) -> dict:
    if not verdicts or any(x.get('validation_label') != LABEL or x.get('validation_status') not in (None, 'valid') for x in verdicts):
        raise WorkflowError('evaluator accepts only validated assisted verdicts')
    verdict_by_id = {x['query_id']: x for x in verdicts}
    if len(verdict_by_id) != len(verdicts):
        raise WorkflowError('duplicate verdict query_id')
    gold_by_id = {x['query_id']: x for x in gold}
    if set(verdict_by_id) != set(gold_by_id):
        raise WorkflowError('validated verdict IDs must exactly match hidden gold IDs')
    rows = []
    with _connect(db_path) as con:
        for item in gold:
            verdict = verdict_by_id[item['query_id']]
            expected_outcome = item['expected_outcome']
            expected_ids = set(item['expected_pilot_ids'])
            selected = set(verdict['selected_pilot_ids'])
            all_ids = expected_ids <= selected if expected_outcome == 'matches' else selected == set()
            outcome_correct = verdict['assisted_outcome'] == expected_outcome
            route_required = bool(item.get('location_required'))
            route_exact = None
            if route_required:
                route_exact = False
                for route in verdict['evidence_routes']:
                    if (route['pilot_id'] in expected_ids and int(route['pdf_page']) == int(item['expected_pdf_page'])
                            and route['section_path'] == item['expected_section'] and route['block_id'] == item['expected_block_id']):
                        _verify_route(con, route, item['query_id'])
                        route_exact = True
                        break
            correct = outcome_correct and all_ids and (route_exact is not False)
            rows.append({
                'query_id': item['query_id'], 'mode': item.get('mode', 'unknown'),
                'expected_outcome': expected_outcome, 'observed_outcome': verdict['assisted_outcome'],
                'all_expected_source_ids_present': all_ids, 'outcome_correct': outcome_correct,
                'location_required': route_required, 'exact_required_evidence_route': route_exact,
                'correct': correct,
            })
    answerable = [x for x in rows if x['expected_outcome'] == 'matches']
    negatives = [x for x in rows if x['expected_outcome'] == 'no_confident_match']
    modes = {}
    for mode in sorted({x['mode'] for x in rows}):
        group = [x for x in rows if x['mode'] == mode]
        route_group = [x for x in group if x['location_required']]
        modes[mode] = {
            'queries': len(group), 'correct': sum(x['correct'] for x in group),
            'accuracy': _ratio(sum(x['correct'] for x in group), len(group)),
            'all_source_ids_accuracy': _ratio(sum(x['all_expected_source_ids_present'] for x in group), len(group)),
            'required_routes': len(route_group),
            'exact_route_accuracy': _ratio(sum(x['exact_required_evidence_route'] is True for x in route_group), len(route_group)),
        }
    return {
        'schema_version': 1, 'label': LABEL,
        'policy': 'development assisted regression only; never blind acceptance',
        'answerable': {'queries': len(answerable), 'correct': sum(x['correct'] for x in answerable), 'accuracy': _ratio(sum(x['correct'] for x in answerable), len(answerable)), 'all_source_ids_accuracy': _ratio(sum(x['all_expected_source_ids_present'] for x in answerable), len(answerable))},
        'no_match': {'queries': len(negatives), 'correct': sum(x['correct'] for x in negatives), 'accuracy': _ratio(sum(x['correct'] for x in negatives), len(negatives))},
        'modes': modes, 'queries': rows,
    }


def evaluate_files(validated_verdict_path: str | Path, gold_path: str | Path, db_path: str | Path, out_path: str | Path) -> dict:
    verdicts = _jsonl(validated_verdict_path)
    gold = _jsonl(gold_path)
    report = evaluate_assisted(verdicts, gold, db_path)
    report.update({'validated_verdict_path': str(Path(validated_verdict_path).resolve()), 'validated_verdict_sha256': sha256(validated_verdict_path), 'hidden_gold_path': str(Path(gold_path).resolve()), 'hidden_gold_sha256': sha256(gold_path), 'database_path': str(Path(db_path).resolve()), 'database_sha256': sha256(db_path)})
    target = Path(out_path); target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return report


def _db_audit(path: str | Path) -> dict:
    with _connect(path) as con:
        integrity = con.execute('PRAGMA integrity_check').fetchone()[0]
        fk = con.execute('PRAGMA foreign_key_check').fetchall()
        counts = {name: con.execute(f'SELECT count(*) FROM {name}').fetchone()[0] for name in ('papers','paper_versions','extraction_documents','fulltext_pages','extraction_blocks')}
        tables = {x[0] for x in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for name in ('search_paper_fts','search_block_fts','search_evidence_fts','search_claim_records'):
            if name in tables:
                counts[name] = con.execute(f'SELECT count(*) FROM {name}').fetchone()[0]
    return {'path': str(Path(path).resolve()), 'sha256': sha256(path), 'integrity_check': integrity, 'foreign_key_failures': len(fk), 'counts': counts, 'ok': integrity == 'ok' and not fk}


def _contains_forbidden_gold_key(value) -> bool:
    if isinstance(value, dict):
        return any(key.startswith(FORBIDDEN_QUESTION_PREFIXES) or _contains_forbidden_gold_key(item) for key, item in value.items())
    if isinstance(value, list):
        return any(_contains_forbidden_gold_key(item) for item in value)
    return False


def audit_workflow(search_db: str | Path, extraction_db: str | Path, packet_path: str | Path | None = None, verdict_path: str | Path | None = None) -> dict:
    search = _db_audit(search_db); extraction = _db_audit(extraction_db)
    failures = []
    routes_checked = 0
    with _connect(search_db) as con:
        for row in con.execute('SELECT paper_id,pilot_id,version_id,file_sha256,pdf_page,printed_page_label,block_id,char_start,char_end,page_artifact_path,source_pdf_path,section_path,quote FROM search_evidence_fts'):
            try:
                _verify_route(con, dict(row), f'audit:{row["pilot_id"]}')
                routes_checked += 1
            except WorkflowError as exc:
                failures.append(str(exc))
    packet_summary = None
    if packet_path:
        packets = _jsonl(packet_path)
        if any(x.get('label') != LABEL for x in packets) or any(_contains_forbidden_gold_key(x) for x in packets):
            failures.append('candidate packet label or nested gold-field boundary failed')
        packet_summary = {'path': str(Path(packet_path).resolve()), 'sha256': sha256(packet_path), 'packets': len(packets), 'candidates': sum(len(x.get('candidates', [])) for x in packets)}
    verdict_summary = None
    if verdict_path:
        verdicts = _jsonl(verdict_path)
        if any(x.get('validation_label') != LABEL for x in verdicts):
            failures.append('verdict file is not validated assisted-regression-only output')
        verdict_summary = {'path': str(Path(verdict_path).resolve()), 'sha256': sha256(verdict_path), 'verdicts': len(verdicts)}
    return {'ok': search['ok'] and extraction['ok'] and not failures, 'label': LABEL, 'databases': {'search': search, 'extraction': extraction}, 'reviewed_routes_reopened': routes_checked, 'candidate_packets': packet_summary, 'validated_verdicts': verdict_summary, 'boundaries': {'read_only_inputs': True, 'hidden_gold_excluded_from_packets': True, 'evaluator_requires_validated_verdicts': True, 'blind_acceptance_eligible': False}, 'failures': failures}
