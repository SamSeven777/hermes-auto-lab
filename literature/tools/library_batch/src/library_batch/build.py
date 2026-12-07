from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path('/srv/literature/library')
BASELINE = Path('/srv/literature/pilots/extraction_v1/library_extraction_pilot.db')
INVENTORY = Path('/srv/literature/collections/gao_lab/full_corpus_inventory_v2.jsonl')
COLLECTION_ID = 'gao_lab_batch_001'
VERIFIED_AT = '2026-07-31T00:00:00+00:00'
CORRECTIONS = {
    151: {'doi': '10.1016/j.xpro.2025.104107'},
    150: {'doi': '10.1038/s44319-025-00631-1'},
}
PUBLICATION_TYPE_OVERRIDES = {
    130: 'review',
    131: 'review',
    135: 'review',
    142: 'review',
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def object_path(root: Path, digest: str) -> Path:
    return root / 'objects' / 'sha256' / digest[:2] / f'{digest}.pdf'


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def load_source_rows() -> list[dict]:
    inventory = {r['legacy_index']: r for r in _jsonl(INVENTORY) if 129 <= r['legacy_index'] <= 153}
    rows = []
    for idx in range(129, 154):
        inv = inventory[idx]
        raw = {
            'index': idx, 'section': inv.get('section'), 'title': inv.get('title'),
            'year': inv.get('year'), 'citation': inv.get('citation'), 'doi': inv.get('doi'),
            'doi_url': inv.get('doi_url'), 'doi_source': inv.get('doi_source'),
            'source_page': inv.get('source_page'), 'legacy_downloaded_flag': inv.get('legacy_downloaded_flag'),
            'legacy_file_path': inv.get('legacy_file_path'), 'legacy_recorded_sha256': inv.get('legacy_recorded_sha256'),
        }
        doi = (CORRECTIONS.get(idx, {}).get('doi') or inv.get('doi') or '').lower() or None
        relations = []
        if idx == 150:
            relations.append({'identifier_type': 'doi', 'identifier': '10.1101/2025.04.01.646727', 'relation': 'legacy-preprint-conflict', 'canonical': False})
        rows.append({
            'legacy_index': idx, 'source_id': f'G{idx}', 'version_id': f'version:gao:g{idx}',
            'title': inv['title'], 'year': inv['year'], 'citation': inv['citation'],
            'doi': doi, 'relations': relations, 'source_page': inv['source_page'],
            'source_pdf_path': inv['canonical_pdf_path'],
            'historical_archive_path': inv['historical_archive_path'],
            'sha256': inv['actual_pdf_sha256'],
            'bytes': inv['actual_pdf_bytes'], 'legacy_raw': raw,
            'inventory_raw': inv, 'metadata_discrepancy': inv.get('legacy_metadata_discrepancy'),
        })
    return rows


def fetch_crossref(rows: list[dict], cache_path: Path) -> dict:
    if cache_path.is_file():
        return json.loads(cache_path.read_text(encoding='utf-8'))
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    result = {}
    for row in rows:
        doi = row.get('doi')
        if not doi:
            continue
        url = f'https://api.crossref.org/works/{urllib.parse.quote(doi, safe="")}'
        req = urllib.request.Request(url, headers={'User-Agent': 'RunyuLabLibrary/1.0 (mailto:library@example.invalid)'})
        entry = {'source_url': url, 'verified_at': datetime.now(UTC).isoformat(), 'ok': False}
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                payload = json.load(response)['message']
            entry.update({'ok': True, 'message': payload})
        except (OSError, urllib.error.URLError, KeyError, json.JSONDecodeError) as exc:
            entry['error'] = str(exc)
        result[doi] = entry
    cache_path.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return result


def _crossref_year(message: dict, fallback: int) -> int:
    for key in ('published-print', 'published-online', 'published', 'issued', 'created'):
        parts = message.get(key, {}).get('date-parts', [])
        if parts and parts[0]:
            return int(parts[0][0])
    return fallback


def _ptype(message: dict, title: str) -> str:
    if 'protocol' in title.lower():
        return 'protocol'
    typ = message.get('subtype') or message.get('type') or ''
    return 'review' if 'review' in typ.lower() else 'primary-research'


def prepare_manifest_records(rows: list[dict], metadata: dict) -> list[dict]:
    records = []
    for row in rows:
        verification = metadata.get(row.get('doi') or '', {})
        msg = verification.get('message', {}) if verification.get('ok') else {}
        title = (msg.get('title') or [row['title']])[0]
        journal = (msg.get('container-title') or [''])[0]
        year = _crossref_year(msg, row['year']) if msg else row['year']
        publication_type = PUBLICATION_TYPE_OVERRIDES.get(row['legacy_index'], _ptype(msg, title))
        type_provenance = 'Lily curator classification; Europe PMC Review where available' if row['legacy_index'] in PUBLICATION_TYPE_OVERRIDES else 'Crossref/article-title heuristic'
        records.append({**row, 'canonical_title_candidate': title, 'journal_candidate': journal,
                        'year_candidate': year, 'publication_type_candidate': publication_type,
                        'publication_type_provenance': type_provenance,
                        'metadata_verification': verification,
                        'paper_id_candidate': f"paper:doi:{row['doi']}" if row.get('doi') else f"paper:legacy-gao:{row['legacy_index']:03d}"})
    return records


def ensure_schema(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute('PRAGMA foreign_keys=ON')
        # Existing baseline already has the core schema. Minimal core is provided for unit fixtures.
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS papers(paper_id TEXT PRIMARY KEY,title TEXT NOT NULL,journal TEXT,year INTEGER,publication_type TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS paper_versions(version_id TEXT PRIMARY KEY,paper_id TEXT NOT NULL REFERENCES papers(paper_id),version_type TEXT NOT NULL,source_pilot_id TEXT NOT NULL UNIQUE,source_kind TEXT NOT NULL,source_index INTEGER,state TEXT NOT NULL,extraction_state TEXT NOT NULL,verified_at TEXT NOT NULL,verification_sources TEXT NOT NULL,reason TEXT,duplicate_hint TEXT);
        CREATE TABLE IF NOT EXISTS files(file_id TEXT PRIMARY KEY,version_id TEXT NOT NULL REFERENCES paper_versions(version_id),sha256 TEXT NOT NULL UNIQUE,bytes INTEGER NOT NULL,mime_type TEXT NOT NULL,path TEXT NOT NULL,pdf_magic_ok INTEGER NOT NULL,verified_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS authors(author_id INTEGER PRIMARY KEY,display_name TEXT NOT NULL,family TEXT,given_name TEXT,orcid TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS paper_authors(paper_id TEXT NOT NULL REFERENCES papers(paper_id),author_id INTEGER NOT NULL REFERENCES authors(author_id),position INTEGER NOT NULL,PRIMARY KEY(paper_id,author_id),UNIQUE(paper_id,position));
        CREATE TABLE IF NOT EXISTS projects(project_id TEXT PRIMARY KEY,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS paper_projects(project_id TEXT NOT NULL REFERENCES projects(project_id),paper_id TEXT NOT NULL REFERENCES papers(paper_id),role TEXT NOT NULL,status TEXT NOT NULL,notes TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,PRIMARY KEY(project_id,paper_id,role));
        CREATE TABLE IF NOT EXISTS identifiers(identifier_type TEXT NOT NULL,normalized_value TEXT NOT NULL,paper_id TEXT NOT NULL REFERENCES papers(paper_id),is_canonical INTEGER NOT NULL,provenance TEXT NOT NULL,relation TEXT,PRIMARY KEY(identifier_type,normalized_value));
        CREATE TABLE IF NOT EXISTS ingestion_runs(run_id TEXT PRIMARY KEY,manifest_path TEXT NOT NULL,manifest_sha256 TEXT NOT NULL,started_at TEXT NOT NULL,completed_at TEXT,status TEXT NOT NULL,source_rows INTEGER NOT NULL,error TEXT);
        CREATE TABLE IF NOT EXISTS source_records(pilot_id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES ingestion_runs(run_id),paper_id TEXT NOT NULL REFERENCES papers(paper_id),version_id TEXT NOT NULL REFERENCES paper_versions(version_id),raw_json TEXT NOT NULL,source_kind TEXT NOT NULL,source_path TEXT,source_sha256 TEXT,source_bytes INTEGER,ingested_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS validation_issues(issue_id INTEGER PRIMARY KEY,run_id TEXT NOT NULL REFERENCES ingestion_runs(run_id),pilot_id TEXT,paper_id TEXT REFERENCES papers(paper_id),severity TEXT NOT NULL,issue_type TEXT NOT NULL,message TEXT NOT NULL,source TEXT NOT NULL,created_at TEXT NOT NULL,UNIQUE(run_id,pilot_id,issue_type,message));
        CREATE TABLE IF NOT EXISTS file_observations(
          observation_id TEXT PRIMARY KEY, file_id TEXT NOT NULL REFERENCES files(file_id),
          version_id TEXT NOT NULL REFERENCES paper_versions(version_id), canonical_path TEXT NOT NULL,
          source_path TEXT NOT NULL, sha256 TEXT NOT NULL, bytes INTEGER NOT NULL,
          pdf_magic_ok INTEGER NOT NULL, pdf_eof_ok INTEGER NOT NULL, verified_at TEXT NOT NULL,
          UNIQUE(version_id,sha256));
        CREATE TABLE IF NOT EXISTS metadata_verifications(
          verification_id TEXT PRIMARY KEY,paper_id TEXT NOT NULL REFERENCES papers(paper_id),
          source_id TEXT NOT NULL,source_name TEXT NOT NULL,source_url TEXT,verified_at TEXT NOT NULL,
          verification_status TEXT NOT NULL,raw_json TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS work_relations(
          relation_id TEXT PRIMARY KEY, paper_id TEXT NOT NULL REFERENCES papers(paper_id),
          related_identifier_type TEXT NOT NULL,related_identifier TEXT NOT NULL,
          relation_type TEXT NOT NULL,provenance TEXT NOT NULL);
        ''')
        cols = {r[1] for r in conn.execute('PRAGMA table_info(paper_authors)')}
        for name, typ in [('provenance','TEXT'),('source_url','TEXT'),('verified_at','TEXT'),('verification_status','TEXT')]:
            if name not in cols:
                conn.execute(f'ALTER TABLE paper_authors ADD COLUMN {name} {typ}')


def _verify_pdf(source: Path, expected_hash: str, expected_bytes: int) -> None:
    if not source.is_file() or source.stat().st_size != expected_bytes:
        raise RuntimeError(f'invalid source size: {source}')
    with source.open('rb') as f:
        if f.read(5) != b'%PDF-':
            raise RuntimeError(f'invalid PDF magic: {source}')
        f.seek(max(0, expected_bytes - 2048))
        if b'%%EOF' not in f.read():
            raise RuntimeError(f'missing PDF EOF: {source}')
    if sha256(source) != expected_hash:
        raise RuntimeError(f'hash mismatch: {source}')


def resolve_legacy_archive_path(path: Path) -> Path:
    prefix = '/archive/home.old/home/'
    value = str(path)
    if value.startswith(prefix):
        return Path('/archive/home.old/' + value[len(prefix):])
    return path


def repair_baseline_file_paths(db_path: Path, root: Path = ROOT) -> dict:
    repaired = []
    inventory_by_hash = {
        row['actual_pdf_sha256']: row for row in _jsonl(INVENTORY)
        if row.get('actual_pdf_exists')
    }
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = list(conn.execute(
            "SELECT f.file_id,f.version_id,f.sha256,f.bytes,f.path,pv.source_pilot_id "
            "FROM files f JOIN paper_versions pv ON pv.version_id=f.version_id ORDER BY f.path"
        ))
        for row in rows:
            stale = Path(row['path'])
            inv = inventory_by_hash.get(row['sha256'])
            canonical = object_path(root, row['sha256'])
            if not canonical.is_file():
                continue
            historical = Path(inv['historical_archive_path']) if inv else stale
            _verify_pdf(canonical, row['sha256'], int(row['bytes']))
            if canonical.is_symlink():
                raise RuntimeError(f'canonical object is not a regular file: {canonical}')
            conn.execute(
                'UPDATE files SET path=?,pdf_magic_ok=1,verified_at=? WHERE file_id=?',
                (str(canonical), VERIFIED_AT, row['file_id']),
            )
            conn.execute(
                'UPDATE extraction_documents SET source_path=? WHERE file_sha256=?',
                (str(canonical), row['sha256']),
            )
            conn.execute(
                'UPDATE file_observations SET canonical_path=?,source_path=? WHERE sha256=?',
                (str(canonical), str(canonical), row['sha256']),
            )
            observation_id = f"observation:baseline:{row['source_pilot_id']}"
            conn.execute(
                'INSERT OR IGNORE INTO file_observations VALUES(?,?,?,?,?,?,?,?,?,?)',
                (observation_id, row['file_id'], row['version_id'], str(canonical), str(canonical),
                 row['sha256'], int(row['bytes']), 1, 1, VERIFIED_AT),
            )
            if stale == canonical:
                continue
            repaired.append({
                'file_id': row['file_id'], 'source_pilot_id': row['source_pilot_id'],
                'stale_path': str(stale), 'historical_archive_path': str(historical),
                'canonical_path': str(canonical), 'sha256': row['sha256'],
            })
    return {'repaired': len(repaired), 'records': repaired}


def _pilot_metadata(conn: sqlite3.Connection, doi: str | None) -> sqlite3.Row | None:
    if not doi:
        return None
    return conn.execute("SELECT p.* FROM papers p JOIN identifiers i ON i.paper_id=p.paper_id WHERE i.identifier_type='doi' AND i.normalized_value=?", (doi,)).fetchone()


def _author_id(conn: sqlite3.Connection, display: str, family: str | None, given: str | None, orcid: str | None) -> int:
    if orcid:
        row = conn.execute('SELECT author_id FROM authors WHERE orcid=?', (orcid,)).fetchone()
    else:
        row = conn.execute('SELECT author_id FROM authors WHERE lower(display_name)=lower(?) AND orcid IS NULL', (display,)).fetchone()
    if row:
        return int(row[0])
    cur = conn.execute('INSERT INTO authors(display_name,family,given_name,orcid) VALUES(?,?,?,?)', (display,family,given,orcid))
    return int(cur.lastrowid)


def insert_canonical_paper(conn: sqlite3.Connection, paper_id: str, title: str, journal: str, year: int, publication_type: str, now: str) -> None:
    conn.execute(
        'INSERT INTO papers(paper_id,title,journal,year,publication_type,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)',
        (paper_id,title,journal,year,publication_type,'file-verified',now,now),
    )


def ingest(db_path: Path, records: list[dict], manifest_path: Path, root: Path = ROOT) -> dict:
    ensure_schema(db_path)
    run_id = 'run:gao-lab-batch-001'
    manifest_hash = sha256(manifest_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row; conn.execute('PRAGMA foreign_keys=ON')
        if conn.execute("SELECT 1 FROM ingestion_runs WHERE run_id=? AND status='completed'", (run_id,)).fetchone():
            return {'idempotent_noop': True, 'run_id': run_id}
        now = datetime.now(UTC).isoformat()
        conn.execute('INSERT OR REPLACE INTO ingestion_runs VALUES(?,?,?,?,?,?,?,?)', (run_id,str(manifest_path),manifest_hash,now,None,'running',len(records),None))
        conn.execute("INSERT OR IGNORE INTO projects VALUES(?,?,?)", (COLLECTION_ID,now,now))
        for r in records:
            canonical = Path(r['source_pdf_path']); _verify_pdf(canonical,r['sha256'],r['bytes'])
            if canonical.is_symlink(): raise RuntimeError(f'canonical object is not a regular file: {canonical}')
            pilot = _pilot_metadata(conn,r.get('doi'))
            paper_id = pilot['paper_id'] if pilot else r['paper_id_candidate']
            if not pilot:
                insert_canonical_paper(conn,paper_id,r['canonical_title_candidate'],r['journal_candidate'],r['year_candidate'],r['publication_type_candidate'],now)
            if r.get('doi'):
                conn.execute("INSERT OR IGNORE INTO identifiers VALUES('doi',?,?,1,?,NULL)", (r['doi'],paper_id,'gao_batch_001:Crossref/curator correction'))
            for rel in r['relations']:
                conn.execute("INSERT OR IGNORE INTO identifiers VALUES(?,?,?,?,?,?)", (rel['identifier_type'],rel['identifier'],paper_id,0,'gao legacy row',rel['relation']))
                conn.execute('INSERT OR IGNORE INTO work_relations VALUES(?,?,?,?,?,?)', (f"relation:{r['source_id']}:{rel['identifier']}",paper_id,rel['identifier_type'],rel['identifier'],'preprint-of-published-version','gao legacy row + curator correction'))
            vsrc = r['metadata_verification'].get('source_url') or r['source_page']
            conn.execute('INSERT INTO paper_versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)', (r['version_id'],paper_id,'source-observation',r['source_id'],'gao-lab-legacy-index',r['legacy_index'],'file-verified','unprocessed',r['metadata_verification'].get('verified_at') or VERIFIED_AT,vsrc,'PDF acquired; extraction not run for this batch',None))
            existing = conn.execute('SELECT file_id FROM files WHERE sha256=?',(r['sha256'],)).fetchone()
            file_id = existing[0] if existing else f"file:sha256:{r['sha256']}"
            if existing:
                conn.execute('UPDATE files SET path=?,bytes=?,pdf_magic_ok=1,verified_at=? WHERE file_id=?',(str(canonical),r['bytes'],VERIFIED_AT,file_id))
            else:
                conn.execute('INSERT INTO files VALUES(?,?,?,?,?,?,?,?)',(file_id,r['version_id'],r['sha256'],r['bytes'],'application/pdf',str(canonical),1,VERIFIED_AT))
            conn.execute('INSERT INTO file_observations VALUES(?,?,?,?,?,?,?,?,?,?)',(f"observation:{r['source_id']}",file_id,r['version_id'],str(canonical),str(canonical),r['sha256'],r['bytes'],1,1,VERIFIED_AT))
            raw = {'legacy_row':r['legacy_raw'],'inventory_row':r['inventory_raw'],'corrections':CORRECTIONS.get(r['legacy_index'],{}),'canonical_path':str(canonical),'historical_archive_path':r['historical_archive_path']}
            conn.execute('INSERT INTO source_records VALUES(?,?,?,?,?,?,?,?,?,?)',(r['source_id'],run_id,paper_id,r['version_id'],json.dumps(raw,ensure_ascii=False,sort_keys=True),'gao-lab-legacy-index',str(canonical),r['sha256'],r['bytes'],now))
            discrepancies=[]
            if pilot:
                for key,cand in [('title',r['title']),('year',r['year'])]:
                    if str(pilot[key]) != str(cand): discrepancies.append(f"legacy {key}={cand!r}; curator canonical={pilot[key]!r}")
            if r.get('metadata_discrepancy'): discrepancies.append(r['metadata_discrepancy'])
            if r['legacy_index'] in CORRECTIONS: discrepancies.append(f"curator DOI correction applied: {CORRECTIONS[r['legacy_index']]['doi']}")
            for message in discrepancies:
                conn.execute("INSERT OR IGNORE INTO validation_issues(run_id,pilot_id,paper_id,severity,issue_type,message,source,created_at) VALUES(?,?,?,?,?,?,?,?)",(run_id,r['source_id'],paper_id,'warning','legacy-metadata-discrepancy',message,'gao_batch_001',now))
            ver=r['metadata_verification']; status='verified' if ver.get('ok') else 'citation-unverified'
            conn.execute('INSERT INTO metadata_verifications VALUES(?,?,?,?,?,?,?,?)',(f"metadata:{r['source_id']}",paper_id,r['source_id'],'Crossref' if ver.get('ok') else 'legacy-citation',ver.get('source_url') or r['source_page'],ver.get('verified_at') or VERIFIED_AT,status,json.dumps(ver if ver else {'citation':r['citation']},ensure_ascii=False,sort_keys=True)))
            authors=(ver.get('message') or {}).get('author',[]) if ver.get('ok') else []
            if authors:
                for pos,a in enumerate(authors,1):
                    given=a.get('given') or ''; family=a.get('family') or ''; display=' '.join(x for x in (given,family) if x).strip() or a.get('name') or 'Unknown'
                    aid=_author_id(conn,display,family or None,given or None,(a.get('ORCID') or '').removeprefix('https://orcid.org/') or None)
                    conn.execute('INSERT OR IGNORE INTO paper_authors(paper_id,author_id,position,provenance,source_url,verified_at,verification_status) VALUES(?,?,?,?,?,?,?)',(paper_id,aid,pos,'Crossref',ver.get('source_url'),ver.get('verified_at'),'verified'))
            elif not conn.execute('SELECT 1 FROM paper_authors WHERE paper_id=?',(paper_id,)).fetchone():
                text=r['citation'].split(r['title'],1)[0].strip(' .')
                aid=_author_id(conn,text,None,None,None)
                conn.execute('INSERT INTO paper_authors(paper_id,author_id,position,provenance,source_url,verified_at,verification_status) VALUES(?,?,?,?,?,?,?)',(paper_id,aid,1,'legacy citation author text',r['source_page'],VERIFIED_AT,'unverified-unstructured'))
            conn.execute("INSERT INTO paper_projects VALUES(?,?,?,'included',?,?,?)",(COLLECTION_ID,paper_id,'collection-member',f"source {r['source_id']}",now,now))
        conn.execute("UPDATE ingestion_runs SET status='completed',completed_at=? WHERE run_id=?",(datetime.now(UTC).isoformat(),run_id))
        return {'idempotent_noop':False,'run_id':run_id,'collection_works':conn.execute('SELECT count(DISTINCT paper_id) FROM paper_projects WHERE project_id=?',(COLLECTION_ID,)).fetchone()[0]}


def write_manifest(records: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8') as f:
        for r in records:
            clean={k:v for k,v in r.items() if k != 'metadata_verification'}
            clean['canonical_pdf_path']=str(object_path(ROOT,r['sha256']))
            f.write(json.dumps(clean,ensure_ascii=False,sort_keys=True)+'\n')


def export_collection(db_path: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory=sqlite3.Row
        rows=conn.execute('''SELECT p.*,group_concat(DISTINCT pp.role) roles FROM papers p JOIN paper_projects pp ON pp.paper_id=p.paper_id WHERE pp.project_id=? GROUP BY p.paper_id ORDER BY p.year DESC,p.title''',(COLLECTION_ID,)).fetchall()
        records=[]
        for p in rows:
            authors=[dict(x) for x in conn.execute('''SELECT a.display_name,a.family,a.given_name,a.orcid,pa.position,pa.provenance,pa.verification_status FROM paper_authors pa JOIN authors a USING(author_id) WHERE pa.paper_id=? ORDER BY pa.position''',(p['paper_id'],))]
            ids=[dict(x) for x in conn.execute('SELECT identifier_type,normalized_value,is_canonical,relation FROM identifiers WHERE paper_id=? ORDER BY is_canonical DESC,normalized_value',(p['paper_id'],))]
            memberships=[dict(x) for x in conn.execute('SELECT project_id,role,status,notes FROM paper_projects WHERE paper_id=? ORDER BY project_id,role',(p['paper_id'],))]
            records.append({**dict(p),'authors':authors,'identifiers':ids,'roles':sorted(p['roles'].split(',')),'memberships':memberships})
    jsonl=out_dir/'gao_lab_batch_001.jsonl'; csvp=out_dir/'gao_lab_batch_001.csv'; bib=out_dir/'gao_lab_batch_001.bib'
    jsonl.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in records),encoding='utf-8')
    fields=['paper_id','title','journal','year','publication_type','status','authors_json','identifiers_json','roles_json','memberships_json']
    with csvp.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for r in records:
            w.writerow({
                'paper_id':r['paper_id'],'title':r['title'],'journal':r['journal'],
                'year':r['year'],'publication_type':r['publication_type'],'status':r['status'],
                'authors_json':json.dumps(r['authors'],ensure_ascii=False,sort_keys=True),
                'identifiers_json':json.dumps(r['identifiers'],ensure_ascii=False,sort_keys=True),
                'roles_json':json.dumps(r['roles']),
                'memberships_json':json.dumps(r['memberships'],ensure_ascii=False,sort_keys=True),
            })
    entries=[]
    for r in records:
        doi=next((x['normalized_value'] for x in r['identifiers'] if x['identifier_type']=='doi' and x['is_canonical']),'')
        key=re.sub(r'[^A-Za-z0-9]','',r['paper_id'])[-24:]
        vals={'title':r['title'],'author':' and '.join(a['display_name'] for a in r['authors']),'journal':r['journal'] or '','year':r['year'],'doi':doi,'paper_id':r['paper_id'],'collection':COLLECTION_ID,'roles':';'.join(r['roles'])}
        body=[]
        for field,value in vals.items():
            escaped=str(value).replace('\\','\\\\').replace('{','\\{').replace('}','\\}')
            body.append(f'  {field} = {{{escaped}}}')
        entries.append('@article{'+key+',\n'+',\n'.join(body)+'\n}')
    bib.write_text('\n\n'.join(entries)+'\n',encoding='utf-8')
    manifest={'collection_id':COLLECTION_ID,'status':'accepted-starting-baseline','works':len(records),'exports':{p.name:{'path':str(p),'sha256':sha256(p),'bytes':p.stat().st_size} for p in (jsonl,csvp,bib)}}
    mp=out_dir/'collection_manifest.json'; mp.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return manifest


def build_search(catalog: Path, search_db: Path) -> dict:
    search_db.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(catalog,search_db)
    sys.path.insert(0,'/srv/literature/tools/library_search/.vendor'); sys.path.insert(0,'/srv/literature/tools/library_search/src')
    from library_search.core import build_index
    return build_index(search_db,evidence_review_path='/srv/literature/pilots/search_v3/evidence_review_v3.csv',claims_path='/srv/literature/pilots/search_v3/curator_claims_v1.csv')


def build_all(root: Path = ROOT, rebuild: bool = True) -> dict:
    catalog=root/'catalog/library_v1.db'
    metadata_cache = root/'manifests/crossref_metadata_batch_001.json'
    if rebuild and root.exists():
        reset_derived_paths(root)
    for p in ('manifests','catalog','collections/gao_lab/batch_001','search','reports'): (root/p).mkdir(parents=True,exist_ok=True)
    shutil.copy2(BASELINE,catalog)
    rows=load_source_rows(); metadata=fetch_crossref(rows,metadata_cache)
    records=prepare_manifest_records(rows,metadata); manifest=root/'manifests/gao_lab_batch_001.jsonl'; write_manifest(records,manifest)
    first=ingest(catalog,records,manifest,root)
    baseline_path_repairs=repair_baseline_file_paths(catalog,root)
    second=ingest(catalog,records,manifest,root)
    exports=export_collection(catalog,root/'collections/gao_lab/batch_001')
    search=build_search(catalog,root/'search/library_search_v1.db')
    return {'catalog':str(catalog),'manifest':str(manifest),'first_ingest':first,'baseline_path_repairs':baseline_path_repairs,'second_ingest':second,'exports':exports,'search':search}


def reset_derived_paths(root: Path = ROOT) -> None:
    """Remove only reproducible build outputs; immutable storage and provenance survive."""
    preserved = {}
    for path in (
        root / 'manifests' / 'crossref_metadata_batch_001.json',
        root / 'manifests' / 'pdf_storage_migration_v1.json',
        root / 'manifests' / 'additional_file_objects_v1.json',
        root / 'manifests' / 'gao_lab_legacy_publications_snapshot_v1.json',
    ):
        if path.is_file():
            preserved[path.relative_to(root)] = path.read_bytes()
    for path in (
        root / 'catalog',
        root / 'search',
        root / 'collections' / 'gao_lab' / 'batch_001',
        root / 'reports',
        root / 'manifests',
    ):
        if path.exists():
            shutil.rmtree(path)
    for relative, content in preserved.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
