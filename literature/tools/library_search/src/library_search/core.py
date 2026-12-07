from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from pathlib import Path


class SearchError(RuntimeError):
    pass


def _connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


def normalize_doi(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r'^(?:https?://)?(?:dx\.)?doi\.org/', '', value)
    value = re.sub(r'^doi\s*:\s*', '', value)
    return value.strip()


DEFAULT_EVIDENCE_REVIEW = Path('/srv/literature/pilots/extraction_v1/evidence_location_review.csv')
DEFAULT_CLAIMS_INPUT = Path('/srv/literature/pilots/search_v3/curator_claims_default.csv')
CLAIM_FIELDS = (
    'claim_id', 'paper_id', 'subject', 'relation', 'object', 'polarity',
    'assertion_status', 'processing_state', 'evidence_block_id', 'verification_status',
)
ASSERTION_STATUSES = {'supported', 'contradicted', 'absent'}
PROCESSING_STATES = {'successful', 'blocked', 'not_applicable'}
MIN_FUZZY_SCORE = 50.0
MIN_TITLE_SEQUENCE_SCORE = 45.0
MIN_TITLE_TOKEN_COVERAGE = 0.55
MAX_FOREIGN_TITLE_TOKENS = 1
MIN_LEXICAL_TERMS = 3
MIN_CURATION_TERMS = 2
MIN_EVIDENCE_TERMS = 2
MIN_CLAIM_GUARD_TERMS = 4


def build_index(
    db_path: str | Path,
    *,
    evidence_review_path: str | Path = DEFAULT_EVIDENCE_REVIEW,
    claims_path: str | Path = DEFAULT_CLAIMS_INPUT,
) -> dict:
    review_path = Path(evidence_review_path)
    curator_claims_path = Path(claims_path)
    with _connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS search_build(search_schema_version INTEGER PRIMARY KEY, component TEXT NOT NULL)')
        conn.execute("DELETE FROM search_build")
        conn.execute("INSERT INTO search_build VALUES(3,'sqlite-fts5+rapidfuzz+reviewed-evidence+structured-claims')")
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS search_paper_fts USING fts5(paper_id UNINDEXED, title, metadata, tokenize='porter unicode61')")
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS search_block_fts USING fts5(paper_id UNINDEXED, pilot_id UNINDEXED, version_id UNINDEXED, file_sha256 UNINDEXED, pdf_page UNINDEXED, block_id UNINDEXED, char_start UNINDEXED, char_end UNINDEXED, page_artifact_path UNINDEXED, source_pdf_path UNINDEXED, printed_page_label UNINDEXED, text, tokenize='porter unicode61')")
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS search_evidence_fts USING fts5(paper_id UNINDEXED, pilot_id UNINDEXED, version_id UNINDEXED, file_sha256 UNINDEXED, pdf_page UNINDEXED, block_id UNINDEXED, char_start UNINDEXED, char_end UNINDEXED, page_artifact_path UNINDEXED, source_pdf_path UNINDEXED, printed_page_label UNINDEXED, verification_status UNINDEXED, section_path, quote, tokenize='porter unicode61')")
        conn.execute('DROP TABLE IF EXISTS search_claim_fts')
        conn.execute('DROP TABLE IF EXISTS search_claim_records')
        conn.execute(
            "CREATE TABLE search_claim_records("
            "claim_id TEXT PRIMARY KEY,paper_id TEXT REFERENCES papers(paper_id),"
            "subject TEXT NOT NULL,relation TEXT NOT NULL,object TEXT NOT NULL,polarity TEXT NOT NULL,"
            "assertion_status TEXT NOT NULL,processing_state TEXT NOT NULL,evidence_block_id TEXT,"
            "verification_status TEXT NOT NULL)"
        )
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS search_claim_fts USING fts5(claim_id UNINDEXED,paper_id UNINDEXED,assertion_status UNINDEXED,processing_state UNINDEXED,polarity UNINDEXED,subject,relation,object,tokenize='porter unicode61')")
        conn.execute('DELETE FROM search_paper_fts')
        conn.execute('DELETE FROM search_block_fts')
        conn.execute('DELETE FROM search_evidence_fts')
        conn.execute('DELETE FROM search_claim_fts')
        conn.execute('DELETE FROM search_claim_records')
        paper_rows = conn.execute(
            "SELECT p.paper_id,p.title,"
            "coalesce(p.journal,'')||' '||p.publication_type||' '||p.status||' '||"
            "coalesce((SELECT group_concat(vi.message,' ') FROM validation_issues vi WHERE vi.paper_id=p.paper_id),'')||' '||"
            "coalesce((SELECT group_concat(pt.tag,' ') FROM paper_tags pt WHERE pt.paper_id=p.paper_id),'') "
            "FROM papers p ORDER BY p.paper_id"
        ).fetchall()
        conn.executemany('INSERT INTO search_paper_fts(paper_id,title,metadata) VALUES(?,?,?)', paper_rows)
        block_rows = conn.execute("SELECT b.paper_id,b.pilot_id,b.version_id,b.file_sha256,b.pdf_page,b.block_id,b.char_start,b.char_end,p.page_artifact_path,d.source_path,p.printed_page_label,b.text FROM extraction_blocks b JOIN fulltext_pages p ON p.run_id=b.run_id AND p.pilot_id=b.pilot_id AND p.pdf_page=b.pdf_page JOIN extraction_documents d ON d.run_id=b.run_id AND d.pilot_id=b.pilot_id ORDER BY b.paper_id,b.pilot_id,b.pdf_page,b.char_start").fetchall()
        conn.executemany('INSERT INTO search_block_fts VALUES(?,?,?,?,?,?,?,?,?,?,?,?)', block_rows)
        evidence_rows = []
        if review_path.is_file():
            with review_path.open(encoding='utf-8', newline='') as handle:
                reviewed = list(csv.DictReader(handle))
            seen = set()
            for item in reviewed:
                key = (item.get('pilot_id'), item.get('block_id'))
                if not all(key) or key in seen or not item.get('section_path'):
                    continue
                seen.add(key)
                route = conn.execute(
                    "SELECT b.paper_id,b.pilot_id,b.version_id,b.file_sha256,b.pdf_page,b.block_id,b.char_start,b.char_end,p.page_artifact_path,d.source_path,p.printed_page_label,b.text "
                    "FROM extraction_blocks b JOIN fulltext_pages p ON p.run_id=b.run_id AND p.pilot_id=b.pilot_id AND p.pdf_page=b.pdf_page "
                    "JOIN extraction_documents d ON d.run_id=b.run_id AND d.pilot_id=b.pilot_id WHERE b.pilot_id=? AND b.block_id=?",
                    key,
                ).fetchone()
                if route is None:
                    raise SearchError(f"reviewed evidence route not found: {key[0]}:{key[1]}")
                evidence_rows.append((*tuple(route)[:-1], item.get('verification_status') or 'unreviewed', item['section_path'], route['text']))
            conn.executemany('INSERT INTO search_evidence_fts VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)', evidence_rows)
        claim_rows = []
        if curator_claims_path.is_file():
            with curator_claims_path.open(encoding='utf-8', newline='') as handle:
                reader = csv.DictReader(handle)
                if tuple(reader.fieldnames or ()) != CLAIM_FIELDS:
                    raise SearchError(f'claim input fields must be exactly: {CLAIM_FIELDS}')
                imported = list(reader)
            for item in imported:
                if item['verification_status'] != 'curator-reviewed':
                    raise SearchError(f"claim is not curator-reviewed: {item['claim_id']}")
                if item['assertion_status'] not in ASSERTION_STATUSES:
                    raise SearchError(f"invalid assertion_status for {item['claim_id']}: {item['assertion_status']}")
                if item['processing_state'] not in PROCESSING_STATES:
                    raise SearchError(f"invalid processing_state for {item['claim_id']}: {item['processing_state']}")
                if item['evidence_block_id'] and conn.execute(
                    'SELECT 1 FROM extraction_blocks WHERE paper_id=? AND block_id=?',
                    (item['paper_id'], item['evidence_block_id']),
                ).fetchone() is None:
                    raise SearchError(f"claim evidence route not found: {item['claim_id']}:{item['evidence_block_id']}")
                row = tuple(item[field] or None for field in CLAIM_FIELDS)
                claim_rows.append(row)
            conn.executemany('INSERT INTO search_claim_records VALUES(?,?,?,?,?,?,?,?,?,?)', claim_rows)
            conn.executemany(
                'INSERT INTO search_claim_fts VALUES(?,?,?,?,?,?,?,?)',
                ((row[0], row[1], row[6], row[7], row[5], row[2], row[3], row[4]) for row in claim_rows),
            )
    return {
        'ok': True, 'search_schema_version': 3, 'paper_rows': len(paper_rows),
        'block_rows': len(block_rows), 'evidence_rows': len(evidence_rows),
        'claim_rows': len(claim_rows), 'evidence_review_path': str(review_path.resolve()),
        'claims_path': str(curator_claims_path.resolve()),
        'claims_input_present': curator_claims_path.is_file(),
    }


def _paper_result(conn: sqlite3.Connection, paper_id: str, mode: str, score: float) -> dict:
    paper = conn.execute('SELECT * FROM papers WHERE paper_id=?', (paper_id,)).fetchone()
    identifiers = conn.execute(
        'SELECT identifier_type,normalized_value FROM identifiers WHERE paper_id=? ORDER BY is_canonical DESC,identifier_type,normalized_value',
        (paper_id,),
    ).fetchall()
    source_ids = [row[0] for row in conn.execute('SELECT source_pilot_id FROM paper_versions WHERE paper_id=? ORDER BY source_pilot_id', (paper_id,))]
    version_ids = [row[0] for row in conn.execute('SELECT version_id FROM paper_versions WHERE paper_id=? ORDER BY version_id', (paper_id,))]
    identifier_map = {}
    for row in identifiers:
        identifier_map.setdefault(row['identifier_type'], row['normalized_value'])
    stable = hashlib.sha256(f'{mode}:{paper_id}'.encode()).hexdigest()[:24]
    return {
        'stable_result_id': f'result:{stable}', 'paper_id': paper_id, 'title': paper['title'],
        'doi': identifier_map.get('doi'), 'pmid': identifier_map.get('pmid'),
        'source_pilot_ids': source_ids, 'version_ids': version_ids,
        'retrieval_mode': mode, 'component_score': score,
        'paper_status': paper['status'], 'rank': 1,
    }


def normalize_biomedical_text(text: str) -> str:
    """Apply conservative, documented lexical aliases before tokenization."""
    normalized = text.lower()
    replacements = (
        (r'\bmtor\s+complex\s*1\b', 'mtorc1'),
        (r'\bser(?:ine)?\s*[- ]?404\b', 's404'),
        (r'\blumenal\b|\bluminal\b|\blysosomal\s+lumen\b', 'lysosomal'),
    )
    for pattern, replacement in replacements:
        normalized = re.sub(pattern, replacement, normalized)
    return normalized


def _query_tokens(text: str) -> list[str]:
    stop = {'a','an','and','are','for','in','is','of','on','or','that','the','to','which','with','what','where','who','how','this'}
    return [token for token in re.findall(r"[a-z0-9]+", normalize_biomedical_text(text)) if token not in stop and len(token) > 1]


def _fts_expression(text: str) -> str | None:
    return ' OR '.join(f'"{token}"' for token in dict.fromkeys(_query_tokens(text))) or None


def _matched_term_count(query_text: str, candidate_text: str) -> int:
    candidate_tokens = set(re.findall(r'[a-z0-9]+', candidate_text.lower()))
    matched = 0
    for token in dict.fromkeys(_query_tokens(query_text)):
        variants = {token}
        if token.endswith('ies') and len(token) > 4:
            variants.add(token[:-3] + 'y')
        if token.endswith('ing') and len(token) > 5:
            variants.add(token[:-3])
        if token.endswith('s') and len(token) > 3:
            variants.add(token[:-1])
        if variants & candidate_tokens:
            matched += 1
    return matched


def _lexical_query(conn: sqlite3.Connection, text: str, limit: int) -> list[dict]:
    expression = _fts_expression(text)
    if expression is None:
        return []
    candidates: dict[str, tuple[float, sqlite3.Row | None]] = {}
    for row in conn.execute("SELECT paper_id,bm25(search_paper_fts,0.0,8.0,1.0) AS cost FROM search_paper_fts WHERE search_paper_fts MATCH ? ORDER BY cost,paper_id LIMIT 100", (expression,)):
        candidates[row['paper_id']] = (float(row['cost']), None)
    for row in conn.execute("SELECT *,bm25(search_block_fts,0,0,0,0,0,0,0,0,0,0,0,1.0) AS cost FROM search_block_fts WHERE search_block_fts MATCH ? ORDER BY cost,paper_id,pilot_id,pdf_page,char_start LIMIT 300", (expression,)):
        current = candidates.get(row['paper_id'])
        adjusted = float(row['cost'])
        if current is None or adjusted < current[0]:
            candidates[row['paper_id']] = (adjusted, row)
    ordered = sorted(candidates.items(), key=lambda item: (item[1][0], item[0]))
    results = []
    for paper_id, (cost, route) in ordered:
        result = _paper_result(conn, paper_id, 'lexical', -cost)
        candidate_text = result['title'] + (' ' + route['text'] if route is not None else '')
        matched_terms = _matched_term_count(text, candidate_text)
        if matched_terms < MIN_LEXICAL_TERMS:
            continue
        result['matched_query_terms'] = matched_terms
        result['rank'] = len(results) + 1
        if route is not None:
            result.update({
                'version_id': route['version_id'], 'file_sha256': route['file_sha256'],
                'source_pdf_path': route['source_pdf_path'], 'pdf_page': int(route['pdf_page']),
                'printed_page_label': route['printed_page_label'], 'section_path': None,
                'block_id': route['block_id'], 'char_start': int(route['char_start']),
                'char_end': int(route['char_end']), 'quote': route['text'],
                'page_artifact_path': route['page_artifact_path'],
            })
        results.append(result)
        if len(results) >= limit:
            break
    return results


def _curation_query(conn: sqlite3.Connection, text: str, limit: int) -> list[dict]:
    from rapidfuzz import fuzz
    query_tokens = set(re.findall(r'[a-z0-9]+', text.lower()))
    ranked = []
    for paper in conn.execute('SELECT paper_id,status FROM papers ORDER BY paper_id'):
        versions = [dict(row) for row in conn.execute('SELECT source_pilot_id,state,extraction_state,version_type,coalesce(reason,\'\') AS reason FROM paper_versions WHERE paper_id=? ORDER BY source_pilot_id', (paper['paper_id'],))]
        issues = [row[0] for row in conn.execute('SELECT message FROM validation_issues WHERE paper_id=? ORDER BY issue_id', (paper['paper_id'],))]
        extraction = [row[0] for row in conn.execute('SELECT status FROM extraction_documents WHERE paper_id=? ORDER BY pilot_id', (paper['paper_id'],))]
        identifiers = [dict(row) for row in conn.execute('SELECT identifier_type,normalized_value,is_canonical,relation FROM identifiers WHERE paper_id=? ORDER BY is_canonical DESC,normalized_value', (paper['paper_id'],))]
        state = {'paper_status': paper['status'], 'versions': versions, 'extraction_statuses': extraction, 'validation_issues': issues, 'identifiers': identifiers}
        corpus = json.dumps(state, ensure_ascii=False).lower().replace('metadata-only', 'metadata only no local full text').replace('no-local-file', 'no local file no acquired full text')
        corpus_tokens = set(re.findall(r'[a-z0-9]+', corpus))
        overlap = len(query_tokens & corpus_tokens)
        score = overlap * 100.0 + fuzz.token_set_ratio(text, corpus)
        ranked.append((score, paper['paper_id'], state, overlap))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    results = []
    for score, paper_id, state, overlap in ranked:
        if overlap < MIN_CURATION_TERMS:
            continue
        result = _paper_result(conn, paper_id, 'curation', score)
        result['rank'] = len(results) + 1
        result['matched_query_terms'] = overlap
        result['curation_state'] = state
        results.append(result)
        if len(results) >= limit:
            break
    return results


def _evidence_query(conn: sqlite3.Connection, text: str, limit: int) -> list[dict]:
    expression = _fts_expression(text)
    if expression is None:
        return []
    rows = conn.execute(
        "SELECT *,bm25(search_evidence_fts,0,0,0,0,0,0,0,0,0,0,0,0,8.0,1.0) AS cost "
        "FROM search_evidence_fts WHERE search_evidence_fts MATCH ? "
        "ORDER BY cost,paper_id,pilot_id,CAST(pdf_page AS INTEGER),CAST(char_start AS INTEGER)",
        (expression,),
    ).fetchall()
    eligible = []
    for route in rows:
        matched_terms = _matched_term_count(text, route['section_path'] + ' ' + route['quote'])
        if matched_terms < MIN_EVIDENCE_TERMS:
            continue
        section = route['section_path'].lower()
        section_priority = 2 if section.startswith('results') or 'step ' in section else (0 if section.startswith('abstract') else 1)
        eligible.append((section_priority, matched_terms, float(route['cost']), route))
    best_by_paper = {}
    for item in eligible:
        section_priority, matched_terms, cost, route = item
        route_key = (
            -section_priority, -matched_terms, cost, route['pilot_id'],
            int(route['pdf_page']), int(route['char_start']),
        )
        current = best_by_paper.get(route['paper_id'])
        if current is None or route_key < current[0]:
            best_by_paper[route['paper_id']] = (route_key, item)
    selected = [entry[1] for entry in best_by_paper.values()]
    selected.sort(key=lambda item: (
        -item[1], item[2], -item[0], item[3]['paper_id'], item[3]['pilot_id'],
        int(item[3]['pdf_page']), int(item[3]['char_start']),
    ))
    results = []
    for _, matched_terms, cost, route in selected:
        result = _paper_result(conn, route['paper_id'], 'evidence', -cost)
        result.update({
            'rank': len(results) + 1,
            'version_id': route['version_id'], 'file_sha256': route['file_sha256'],
            'source_pdf_path': route['source_pdf_path'], 'pdf_page': int(route['pdf_page']),
            'printed_page_label': route['printed_page_label'], 'section_path': route['section_path'],
            'block_id': route['block_id'], 'char_start': int(route['char_start']),
            'char_end': int(route['char_end']), 'quote': route['quote'],
            'page_artifact_path': route['page_artifact_path'],
            'evidence_verification_status': route['verification_status'],
            'matched_query_terms': matched_terms,
        })
        results.append(result)
        if len(results) >= limit:
            break
    return results


def _claim_query(conn: sqlite3.Connection, text: str, limit: int) -> list[dict]:
    expression = _fts_expression(text)
    if expression is None:
        return []
    rows = conn.execute(
        "SELECT *,bm25(search_claim_fts,0,0,0,0,0,4.0,2.0,4.0) AS cost "
        "FROM search_claim_fts WHERE search_claim_fts MATCH ? ORDER BY cost,claim_id",
        (expression,),
    ).fetchall()
    results = []
    seen_papers = set()
    for row in rows:
        matched_terms = _matched_term_count(text, f"{row['subject']} {row['relation']} {row['object']}")
        if matched_terms < 2 or row['paper_id'] in seen_papers:
            continue
        seen_papers.add(row['paper_id'])
        if row['paper_id'] is None:
            result = {
                'stable_result_id': f"claim:{row['claim_id']}",
                'paper_id': None, 'title': None, 'doi': None, 'pmid': None,
                'source_pilot_ids': [], 'version_ids': [],
                'retrieval_mode': 'claim', 'component_score': -float(row['cost']),
                'paper_status': None, 'rank': len(results) + 1,
            }
        else:
            result = _paper_result(conn, row['paper_id'], 'claim', -float(row['cost']))
        result.update({
            'rank': len(results) + 1, 'claim_id': row['claim_id'],
            'subject': row['subject'], 'relation': row['relation'], 'object': row['object'],
            'polarity': row['polarity'], 'assertion_status': row['assertion_status'],
            'processing_state': row['processing_state'], 'matched_query_terms': matched_terms,
        })
        results.append(result)
        if len(results) >= limit:
            break
    return results


def query(db_path: str | Path, mode: str, text: str, limit: int = 5) -> dict:
    if mode == 'semantic':
        return {
            'ok': True, 'supported': False, 'mode': 'semantic', 'outcome': 'unsupported',
            'abstention': 'semantic retrieval is unsupported in search_v2', 'results': [],
            'decision': {'rule': 'mode-not-implemented', 'threshold': None},
        }
    if limit < 1 or limit > 100:
        raise SearchError('limit must be between 1 and 100')
    component = None
    assertion_state = None
    with _connect(db_path) as conn:
        claim_table_present = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='search_claim_fts'"
        ).fetchone() is not None
        claim_guard = _claim_query(conn, text, 1) if claim_table_present and mode in {'lexical', 'curation', 'evidence'} else []
        if (
            claim_guard
            and claim_guard[0]['matched_query_terms'] >= MIN_CLAIM_GUARD_TERMS
            and claim_guard[0]['assertion_status'] in {'contradicted', 'absent'}
        ):
            assertion_state = claim_guard[0]['assertion_status']
            results = []
            decision = {
                'rule': 'curator-reviewed-claim-guard',
                'threshold': MIN_CLAIM_GUARD_TERMS,
                'claim_id': claim_guard[0]['claim_id'],
                'assertion_state': assertion_state,
            }
        elif mode == 'exact':
            normalized = normalize_doi(text)
            row = conn.execute('SELECT paper_id FROM identifiers WHERE identifier_type=? AND normalized_value=?', ('doi', normalized)).fetchone()
            results = [] if row is None else [_paper_result(conn, row['paper_id'], mode, 1.0)]
            decision = {'rule': 'normalized-identifier-equality', 'threshold': 'exact'}
        elif mode == 'lexical':
            results = _lexical_query(conn, text, limit)
            decision = {'rule': 'minimum-distinct-query-terms-in-hit', 'threshold': MIN_LEXICAL_TERMS}
        elif mode == 'evidence':
            results = _evidence_query(conn, text, limit)
            decision = {'rule': 'reviewed-evidence-fts-minimum-distinct-query-terms', 'threshold': MIN_EVIDENCE_TERMS}
        elif mode == 'curation':
            results = _curation_query(conn, text, limit)
            decision = {'rule': 'minimum-curation-state-term-overlap', 'threshold': MIN_CURATION_TERMS}
        elif mode == 'claim':
            results = _claim_query(conn, text, limit)
            decision = {'rule': 'curator-reviewed-structured-claim-minimum-distinct-terms', 'threshold': 2}
        elif mode == 'fuzzy':
            from rapidfuzz import __version__ as rapidfuzz_version, fuzz
            title_rows = list(conn.execute('SELECT paper_id,title FROM papers ORDER BY paper_id'))
            title_token_sets = {
                row['paper_id']: set(_query_tokens(row['title'])) for row in title_rows
            }
            query_token_set = set(_query_tokens(text))
            ranked = []
            for row in title_rows:
                score = max(fuzz.WRatio(text, row['title']), fuzz.token_set_ratio(text, row['title']))
                own_tokens = title_token_sets[row['paper_id']]
                coverage = len(query_token_set & own_tokens) / len(query_token_set) if query_token_set else 0.0
                sequence_score = float(fuzz.ratio(text, row['title']))
                other_tokens = set().union(*(
                    tokens for paper_id, tokens in title_token_sets.items() if paper_id != row['paper_id']
                ))
                foreign_tokens = sorted((query_token_set - own_tokens) & other_tokens)
                coherent = (
                    (sequence_score >= MIN_TITLE_SEQUENCE_SCORE or coverage >= MIN_TITLE_TOKEN_COVERAGE)
                    and len(foreign_tokens) <= MAX_FOREIGN_TITLE_TOKENS
                )
                ranked.append((float(score), row['paper_id'], coverage, sequence_score, foreign_tokens, coherent))
            ranked.sort(key=lambda item: (-item[0], item[1]))
            results = []
            for score, paper_id, coverage, sequence_score, foreign_tokens, coherent in ranked:
                if score < MIN_FUZZY_SCORE or not coherent:
                    continue
                result = _paper_result(conn, paper_id, mode, score)
                result.update({
                    'rank': len(results) + 1,
                    'title_token_coverage': coverage,
                    'title_sequence_score': sequence_score,
                    'foreign_title_tokens': foreign_tokens,
                })
                results.append(result)
                if len(results) >= limit:
                    break
            component = {'name': 'RapidFuzz', 'version': rapidfuzz_version, 'scorers': ['WRatio', 'token_set_ratio', 'ratio']}
            decision = {
                'rule': 'minimum-title-fuzzy-score-with-single-title-coherence',
                'threshold': MIN_FUZZY_SCORE,
                'minimum_sequence_score': MIN_TITLE_SEQUENCE_SCORE,
                'minimum_token_coverage': MIN_TITLE_TOKEN_COVERAGE,
                'maximum_foreign_title_tokens': MAX_FOREIGN_TITLE_TOKENS,
                'top_observed_score': ranked[0][0] if ranked else None,
            }
        else:
            raise SearchError(f'unsupported mode: {mode}')
    outcome = 'matches' if results else 'no_confident_match'
    response = {
        'ok': True, 'supported': True, 'mode': mode, 'query': text,
        'outcome': outcome, 'results': results[:limit], 'decision': decision,
    }
    if assertion_state is not None:
        response['assertion_state'] = assertion_state
    elif mode == 'claim':
        response['assertion_state'] = results[0]['assertion_status'] if results else 'unknown'
    if not results:
        response['abstention'] = 'no result met the configured confidence rule'
    if component is not None:
        response['component'] = component
    return response


def evaluate(db_path: str | Path, gold_path: str | Path) -> dict:
    gold = [json.loads(line) for line in Path(gold_path).read_text(encoding='utf-8').splitlines() if line.strip()]
    rows = []
    unsupported_ids = []
    for item in gold:
        mode = item['mode']
        response = query(db_path, mode, item['query'], 5)
        included = mode != 'semantic'
        if not included:
            unsupported_ids.append(item['query_id'])
        expected = set(item['expected_pilot_ids'])
        first_rank = next((hit['rank'] for hit in response['results'] if expected & set(hit['source_pilot_ids'])), None)
        route_valid = None
        if item.get('location_required') and first_rank is not None:
            hit = response['results'][first_rank - 1]
            route_valid = all(hit.get(key) is not None for key in ('pdf_page','block_id','quote','page_artifact_path'))
            if route_valid:
                artifact_path = Path(hit['page_artifact_path'])
                if not artifact_path.is_file():
                    route_valid = False
                else:
                    artifact = json.loads(artifact_path.read_text(encoding='utf-8'))
                    route_valid = any(block['block_id'] == hit['block_id'] and block['text'] == hit['quote'] for block in artifact.get('blocks', []))
        rows.append({
            'query_id': item['query_id'], 'mode': mode, 'query': item['query'],
            'expected_pilot_ids': item['expected_pilot_ids'], 'supported': response['supported'],
            'included_in_score': included, 'ranked_results': response['results'],
            'hit': first_rank is not None, 'rank_of_first_relevant_paper': first_rank,
            'recall_at_1': 1.0 if first_rank == 1 else 0.0,
            'recall_at_5': 1.0 if first_rank is not None and first_rank <= 5 else 0.0,
            'reciprocal_rank': 0.0 if first_rank is None else 1.0 / first_rank,
            'location_required': bool(item.get('location_required')), 'valid_source_route': route_valid,
            'abstention': response.get('abstention'),
        })
    scored = [row for row in rows if row['included_in_score']]
    by_mode = {}
    for mode in ('exact','fuzzy','lexical','curation','evidence'):
        group = [row for row in scored if row['mode'] == mode]
        by_mode[mode] = {
            'queries': len(group),
            'hits': sum(row['hit'] for row in group),
            'recall_at_1': sum(row['recall_at_1'] for row in group) / len(group),
            'recall_at_5': sum(row['recall_at_5'] for row in group) / len(group),
            'mrr': sum(row['reciprocal_rank'] for row in group) / len(group),
        }
    return {
        'schema_version': 1,
        'scope': {'scored_query_count': len(scored), 'unsupported_query_count': len(unsupported_ids), 'unsupported_query_ids': unsupported_ids},
        'modes': by_mode,
        'overall': {
            'denominator': len(scored), 'hits_at_5': sum(row['recall_at_5'] for row in scored),
            'recall_at_1': sum(row['recall_at_1'] for row in scored) / len(scored),
            'recall_at_5': sum(row['recall_at_5'] for row in scored) / len(scored),
            'mrr': sum(row['reciprocal_rank'] for row in scored) / len(scored),
        },
        'queries': rows,
    }


def audit(db_path: str | Path) -> dict:
    failures: list[str] = []
    routes_checked = 0
    with _connect(db_path) as conn:
        integrity = conn.execute('PRAGMA integrity_check').fetchone()[0]
        foreign_keys = conn.execute('PRAGMA foreign_key_check').fetchall()
        if integrity != 'ok':
            failures.append(f'integrity_check: {integrity}')
        if foreign_keys:
            failures.append(f'foreign_key_check: {len(foreign_keys)}')
        required_tables = {
            'search_build', 'search_paper_fts', 'search_block_fts', 'search_evidence_fts',
            'search_claim_records', 'search_claim_fts',
        }
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        missing = sorted(required_tables - tables)
        if missing:
            failures.append(f'missing search tables: {missing}')
        if missing:
            counts = {'papers': 0, 'extraction_blocks': 0, 'search_paper_fts': 0, 'search_block_fts': 0, 'search_evidence_fts': 0, 'search_claim_records': 0, 'search_claim_fts': 0}
        else:
            counts = {
                'papers': conn.execute('SELECT count(*) FROM papers').fetchone()[0],
                'extraction_blocks': conn.execute('SELECT count(*) FROM extraction_blocks').fetchone()[0],
                'search_paper_fts': conn.execute('SELECT count(*) FROM search_paper_fts').fetchone()[0],
                'search_block_fts': conn.execute('SELECT count(*) FROM search_block_fts').fetchone()[0],
                'search_evidence_fts': conn.execute('SELECT count(*) FROM search_evidence_fts').fetchone()[0],
                'search_claim_records': conn.execute('SELECT count(*) FROM search_claim_records').fetchone()[0],
                'search_claim_fts': conn.execute('SELECT count(*) FROM search_claim_fts').fetchone()[0],
            }
            if counts['search_claim_records'] != counts['search_claim_fts']:
                failures.append('claim FTS count differs from imported claim records')
            if counts['search_paper_fts'] != counts['papers']:
                failures.append('paper FTS count differs from canonical papers')
            if counts['search_block_fts'] != counts['extraction_blocks']:
                failures.append('block FTS count differs from extraction blocks')
            duplicate_papers = conn.execute(
                'SELECT paper_id,count(*) FROM search_paper_fts GROUP BY paper_id HAVING count(*)<>1'
            ).fetchall()
            if duplicate_papers:
                failures.append(f'duplicate paper FTS identities: {len(duplicate_papers)}')
            for row in conn.execute(
                'SELECT pilot_id,pdf_page,block_id,page_artifact_path,text FROM search_block_fts '
                'ORDER BY pilot_id,CAST(pdf_page AS INTEGER),CAST(char_start AS INTEGER)'
            ):
                path = Path(row['page_artifact_path'])
                if not path.is_file():
                    failures.append(f"missing page artifact: {row['pilot_id']}:{row['pdf_page']}")
                    continue
                try:
                    artifact = json.loads(path.read_text(encoding='utf-8'))
                except (OSError, json.JSONDecodeError) as exc:
                    failures.append(f"invalid page artifact: {path}: {exc}")
                    continue
                block = next((item for item in artifact.get('blocks', []) if item['block_id'] == row['block_id']), None)
                if block is None or block['text'] != row['text'] or artifact.get('pdf_page') != int(row['pdf_page']):
                    failures.append(f"route mismatch: {row['pilot_id']}:{row['block_id']}")
                else:
                    routes_checked += 1
    return {
        'ok': not failures,
        'integrity_check': integrity,
        'foreign_key_failures': len(foreign_keys),
        'counts': counts,
        'routes_checked': routes_checked,
        'failures': failures,
    }
