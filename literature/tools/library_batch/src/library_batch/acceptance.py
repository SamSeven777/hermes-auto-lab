from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sqlite3
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from .build import BASELINE, ROOT, build_all, sha256
from .storage_migration import DEFAULT_INVENTORY_V1, validate_objects


def immutable_paths() -> list[Path]:
    paths = [
        Path('/archive/home.old/s441857/project/rag_corpus/publications.json'),
        Path('/archive/home.old/s441857/project/rag_corpus/publications.csv'),
        BASELINE,
        Path('/srv/literature/pilots/pilot_v1/library_pilot.db'),
        Path('/srv/literature/pilots/search_v3/pre_blind_freeze.json'),
    ]
    paths += [Path(f'/archive/home.old/s441857/project/rag_corpus/full_text/{i:03d}.pdf') for i in range(3,154)]
    paths += [
        DEFAULT_INVENTORY_V1,
        Path('/srv/literature/collections/gao_lab/full_corpus_inventory_v2.jsonl'),
        Path('/srv/literature/collections/gao_lab/full_corpus_provenance_v2.json'),
    ]
    freeze=json.loads(Path('/srv/literature/pilots/search_v3/pre_blind_freeze.json').read_text())
    paths += [Path(p) for p in freeze['files']]
    paths += [p for p in Path('/srv/literature/releases').rglob('*') if p.is_file()]
    return sorted(set(p for p in paths if p.is_file()),key=str)


def snapshot(paths: list[Path]) -> dict:
    return {str(p):{'sha256':sha256(p),'bytes':p.stat().st_size,'mtime_ns':p.stat().st_mtime_ns,'inode':p.stat().st_ino} for p in paths}


def _table_counts(conn: sqlite3.Connection) -> dict:
    names=[r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'search_%_config' AND name NOT LIKE 'search_%_content' AND name NOT LIKE 'search_%_data' AND name NOT LIKE 'search_%_docsize' AND name NOT LIKE 'search_%_idx' ORDER BY name")]
    result={}
    for n in names:
        try: result[n]=conn.execute(f'SELECT count(*) FROM "{n}"').fetchone()[0]
        except sqlite3.DatabaseError: pass
    return result


def check_candidate(root: Path=ROOT) -> dict:
    catalog=root/'catalog/library_v1.db'; search=root/'search/library_search_v1.db'; manifest=root/'manifests/gao_lab_batch_001.jsonl'
    records=[json.loads(x) for x in manifest.read_text(encoding='utf-8').splitlines() if x.strip()]
    manifest_ok=(len(records)==25 and [r['legacy_index'] for r in records]==list(range(129,154)) and len({r['source_id'] for r in records})==25 and all(r['canonical_pdf_path'].startswith(str(root/'objects/sha256/')) for r in records))
    with sqlite3.connect(catalog) as c:
        c.row_factory=sqlite3.Row
        integrity=c.execute('PRAGMA integrity_check').fetchone()[0]
        fk=list(c.execute('PRAGMA foreign_key_check'))
        counts=_table_counts(c)
        members=c.execute("SELECT count(DISTINCT paper_id) FROM paper_projects WHERE project_id='gao_lab_batch_001'").fetchone()[0]
        obs=list(c.execute("SELECT * FROM file_observations ORDER BY observation_id"))
        corrections=(c.execute("SELECT count(*) FROM identifiers WHERE normalized_value='10.1016/j.xpro.2025.104107' AND is_canonical=1").fetchone()[0]==1 and c.execute("SELECT count(*) FROM identifiers WHERE normalized_value='10.1038/s44319-025-00631-1' AND is_canonical=1").fetchone()[0]==1 and c.execute("SELECT count(*) FROM identifiers WHERE normalized_value='10.1101/2025.04.01.646727' AND is_canonical=0").fetchone()[0]==1 and c.execute("SELECT count(*) FROM work_relations WHERE related_identifier='10.1101/2025.04.01.646727' AND relation_type='preprint-of-published-version'").fetchone()[0]==1)
        authors={'distinct_authors':c.execute('SELECT count(*) FROM authors').fetchone()[0],'paper_author_links':c.execute('SELECT count(*) FROM paper_authors').fetchone()[0],'collection_works_with_authors':c.execute("SELECT count(DISTINCT pp.paper_id) FROM paper_projects pp JOIN paper_authors pa ON pa.paper_id=pp.paper_id WHERE pp.project_id='gao_lab_batch_001'").fetchone()[0],'verified_metadata':c.execute("SELECT count(*) FROM metadata_verifications WHERE source_id glob 'G*' AND verification_status='verified'").fetchone()[0]}
        preserved={'extraction_blocks':c.execute('SELECT count(*) FROM extraction_blocks').fetchone()[0],'fulltext_pages':c.execute('SELECT count(*) FROM fulltext_pages').fetchone()[0],'extraction_documents':c.execute('SELECT count(*) FROM extraction_documents').fetchone()[0],'overlap_collection_works_with_prior_extraction':c.execute("SELECT count(DISTINCT pp.paper_id) FROM paper_projects pp JOIN extraction_documents d ON d.paper_id=pp.paper_id WHERE pp.project_id='gao_lab_batch_001'").fetchone()[0],'batch_versions_unprocessed':c.execute("SELECT count(*) FROM paper_versions WHERE source_pilot_id glob 'G*' AND extraction_state='unprocessed'").fetchone()[0]}
        catalog_files = [dict(r) for r in c.execute('SELECT path,sha256,bytes FROM files ORDER BY file_id')]
        repaired_baseline_file_observations = c.execute("SELECT count(*) FROM file_observations WHERE observation_id LIKE 'observation:baseline:%'").fetchone()[0]
        archive_current = sum([
            c.execute("SELECT count(*) FROM files WHERE path LIKE '/archive/home.old/%' OR path LIKE '/srv/literature/pdfs/%'").fetchone()[0],
            c.execute("SELECT count(*) FROM file_observations WHERE canonical_path LIKE '/archive/home.old/%' OR source_path LIKE '/archive/home.old/%' OR canonical_path LIKE '/srv/literature/pdfs/%' OR source_path LIKE '/srv/literature/pdfs/%'").fetchone()[0],
            c.execute("SELECT count(*) FROM extraction_documents WHERE source_path LIKE '/archive/home.old/%' OR source_path LIKE '/srv/literature/pdfs/%'").fetchone()[0],
        ])
    catalog_files_reopen = all(
        Path(r['path']).is_file() and Path(r['path']).stat().st_size == r['bytes'] and sha256(Path(r['path'])) == r['sha256']
        for r in catalog_files
    )
    valid_obs=0; obs_details=[]
    for r in obs:
        p=Path(r['canonical_path']); source=Path(r['source_path']); ok=(p == source and p.is_file() and not p.is_symlink() and p.stat().st_size==r['bytes'] and sha256(p)==r['sha256'])
        if ok:
            with p.open('rb') as f:
                magic=f.read(5)==b'%PDF-'; f.seek(max(0,r['bytes']-2048)); eof=b'%%EOF' in f.read()
            ok=magic and eof
        valid_obs += int(ok); obs_details.append({'observation_id':r['observation_id'],'canonical_path':str(p),'current_source_path':str(source),'valid':ok})
    with sqlite3.connect(search) as c:
        search_integrity=c.execute('PRAGMA integrity_check').fetchone()[0]
        search_fk=list(c.execute('PRAGMA foreign_key_check'))
        search_counts={n:c.execute(f'SELECT count(*) FROM {n}').fetchone()[0] for n in ('papers','extraction_blocks','search_paper_fts','search_block_fts','search_evidence_fts','search_claim_records')}
        archive_current += c.execute("SELECT count(*) FROM search_block_fts WHERE source_pdf_path LIKE '/archive/home.old/%' OR source_pdf_path LIKE '/srv/literature/pdfs/%'").fetchone()[0]
        archive_current += c.execute("SELECT count(*) FROM search_evidence_fts WHERE source_pdf_path LIKE '/archive/home.old/%' OR source_pdf_path LIKE '/srv/literature/pdfs/%'").fetchone()[0]
    out=root/'collections/gao_lab/batch_001'
    json_rows=[json.loads(x) for x in (out/'gao_lab_batch_001.jsonl').read_text().splitlines() if x.strip()]
    with (out/'gao_lab_batch_001.csv').open(encoding='utf-8',newline='') as f: csv_rows=list(csv.DictReader(f))
    bib=(out/'gao_lab_batch_001.bib').read_text(encoding='utf-8'); bib_count=len(re.findall(r'^@article\{',bib,re.M))
    export_ok=len(json_rows)==len(csv_rows)==bib_count==25 and len({r['paper_id'] for r in json_rows})==25 and all(len(r['authors'])>0 and r['memberships'] for r in json_rows)
    inventory_rows=[json.loads(x) for x in DEFAULT_INVENTORY_V1.read_text(encoding='utf-8').splitlines() if x.strip()]
    additional_path=root/'manifests/additional_file_objects_v1.json'
    additional_records=[]
    if additional_path.is_file():
        additional_records=[{'sha256':row['sha256'],'bytes':int(row['bytes'])} for row in json.loads(additional_path.read_text(encoding='utf-8')).get('records',[])]
    canonical_storage=validate_objects(inventory_rows,root,additional_records=additional_records)
    canonical_storage['all_objects_valid'] = bool(canonical_storage['all_objects_valid'] and canonical_storage['exact_object_set'] and canonical_storage['regular_object_count']==152 and canonical_storage['unique_hashes']==152 and canonical_storage['total_bytes']==313732539)
    artifacts=[catalog,search,manifest,root/'manifests/crossref_metadata_batch_001.json',root/'manifests/pdf_storage_migration_v1.json',additional_path,out/'gao_lab_batch_001.jsonl',out/'gao_lab_batch_001.csv',out/'gao_lab_batch_001.bib',out/'collection_manifest.json',Path('/srv/literature/collections/gao_lab/full_corpus_inventory_v2.jsonl'),Path('/srv/literature/collections/gao_lab/full_corpus_provenance_v2.json')]
    artifact_hashes={str(p):{'sha256':sha256(p),'bytes':p.stat().st_size} for p in artifacts}
    return {'db_integrity':integrity=='ok' and not fk,'integrity_check':integrity,'foreign_key_failures':len(fk),'table_counts':counts,'collection_works':members,'catalog_files_reopen':catalog_files_reopen,'repaired_baseline_file_observations':repaired_baseline_file_observations,'valid_regular_file_observations':valid_obs,'file_observations':obs_details,'canonical_storage':canonical_storage,'current_archive_path_references':archive_current,'doi_corrections':corrections,'authors':authors,'preserved_baseline_extraction':preserved,'manifest_validation':manifest_ok,'manifest_records':len(records),'search_integrity':search_integrity=='ok' and not search_fk,'search_counts':search_counts,'exports_parse':export_ok,'export_counts':{'jsonl':len(json_rows),'csv':len(csv_rows),'bibtex':bib_count},'artifact_hashes':artifact_hashes}


def run_command(command: list[str], env: dict|None=None) -> dict:
    started=datetime.now(UTC).isoformat(); p=subprocess.run(command,text=True,capture_output=True,env=env); ended=datetime.now(UTC).isoformat()
    return {'command':command,'started_at':started,'ended_at':ended,'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}


def command_result_acceptable(result: dict) -> bool:
    return result['exit_code'] == 0


def query_contains_source(result: dict, source_id: str, cutoff: int = 5) -> bool:
    if result.get('exit_code') != 0:
        return False
    try:
        payload = json.loads(result.get('stdout', ''))
    except json.JSONDecodeError:
        return False
    if payload.get('outcome') != 'matches':
        return False
    return any(
        int(row.get('rank', cutoff + 1)) <= cutoff and source_id in (row.get('source_pilot_ids') or [])
        for row in payload.get('results', [])
    )


def result_routes_are_canonical(result: dict) -> bool:
    if result.get('exit_code') != 0:
        return False
    try:
        payload = json.loads(result.get('stdout', ''))
    except json.JSONDecodeError:
        return False
    routes = [row.get('source_pdf_path') for row in payload.get('results', []) if row.get('source_pdf_path')]
    prefix = '/srv/literature/library/objects/sha256/'
    return bool(routes) and all(path.startswith(prefix) and not path.startswith('/archive/') for path in routes)


def build_predelete_report(root: Path=ROOT, checks: dict|None=None, query_expectations: dict|None=None, object_snapshot_unchanged: bool=True) -> dict:
    migration_path = root/'manifests/pdf_storage_migration_v1.json'
    migration = json.loads(migration_path.read_text(encoding='utf-8'))
    rows = sorted(migration['records'], key=lambda row: row['legacy_index'])
    source_destination_checks=[]
    for row in rows:
        source=Path(row['historical_source_path']); destination=Path(row['canonical_object_path'])
        source_hash=sha256(source) if source.is_file() else None
        destination_hash=sha256(destination) if destination.is_file() and not destination.is_symlink() else None
        source_destination_checks.append({
            'legacy_index':row['legacy_index'], 'source_path':str(source),
            'destination_path':str(destination), 'expected_sha256':row['sha256'],
            'source_sha256':source_hash, 'destination_sha256':destination_hash,
            'bytes':row['bytes'], 'source_exists':source.is_file(),
            'destination_regular_file':destination.is_file() and not destination.is_symlink(),
            'hashes_match':source_hash == destination_hash == row['sha256'],
            'source_removal_status':'pending-parent-deletion',
        })
    checks = checks or check_candidate(root)
    query_expectations = query_expectations or {}
    storage=checks['canonical_storage']
    readiness_checks={
        'exact_151_authorized_sources':len(rows)==151 and len({row['source_path'] for row in source_destination_checks})==151,
        'source_destination_hashes_match':all(row['hashes_match'] for row in source_destination_checks),
        'canonical_objects_valid':storage['all_objects_valid'] and storage['regular_object_count']==152 and storage['total_bytes']==313732539,
        'catalog_integrity_and_paths':checks['db_integrity'] and checks['catalog_files_reopen'],
        'search_integrity':checks['search_integrity'],
        'observations_current':checks['valid_regular_file_observations']==43,
        'no_current_archive_paths':checks['current_archive_path_references']==0,
        'object_snapshot_unchanged_across_rebuild':object_snapshot_unchanged,
        'query_samples':all(query_expectations.values()) if query_expectations else True,
    }
    return {
        'report_version':1, 'generated_at':datetime.now(UTC).isoformat(),
        'status':'accepted-starting-baseline',
        'scope':'gao-lab-full-corpus-pre-parent-deletion',
        'destructive_cleanup_performed':False,
        'authorized_source_paths':[row['source_path'] for row in source_destination_checks],
        'source_count':len(rows), 'source_total_bytes':sum(row['bytes'] for row in source_destination_checks),
        'canonical_object_count':storage['regular_object_count'],
        'canonical_object_total_bytes':storage['total_bytes'],
        'source_destination_checks':source_destination_checks,
        'database_search_checks':{
            'catalog_integrity':checks['db_integrity'], 'search_integrity':checks['search_integrity'],
            'catalog_files_reopen':checks['catalog_files_reopen'],
            'current_archive_path_references':checks['current_archive_path_references'],
            'query_expectations':query_expectations,
        },
        'readiness_checks':readiness_checks,
        'ready_for_parent_deletion':all(readiness_checks.values()),
        'source_removal_status':'pending-parent-deletion',
    }


def storage_migration_completion(root: Path=ROOT) -> dict:
    path=root/'manifests/pdf_storage_migration_v1.json'
    manifest=json.loads(path.read_text(encoding='utf-8'))
    records=manifest.get('records',[])
    remaining=sum(Path(row['historical_source_path']).exists() for row in records)
    completed=bool(
        manifest.get('destructive_cleanup_performed') is True
        and manifest.get('source_removal_status')=='removed-after-verified-migration'
        and len(records)==151
        and remaining==0
        and all(row.get('source_removal_status')=='removed-after-verified-migration' for row in records)
    )
    return {'completed':completed,'record_count':len(records),'historical_sources_remaining':remaining,'manifest_path':str(path)}


def run_acceptance(root: Path=ROOT) -> dict:
    immutable=immutable_paths(); before=snapshot(immutable)
    object_paths=sorted((root/'objects/sha256').glob('*/*.pdf'),key=str)
    objects_before=snapshot(object_paths)
    build=build_all(root,rebuild=True)
    env=dict(os.environ); env['PYTHONPATH']='/srv/literature/tools/library_batch/src'
    search=str(root/'search/library_search_v1.db'); catalog=str(root/'catalog/library_v1.db')
    commands=[
        run_command(['python3','-m','unittest','discover','-s','/srv/literature/tools/library_batch/tests','-v'],env),
        run_command(['/srv/literature/tools/libraryctl/libraryctl','audit','--db',catalog]),
        run_command(['/srv/literature/tools/library_search/library-search','audit','--db',search]),
        run_command(['/srv/literature/tools/library_search/library-search','query','--db',search,'--mode','exact','--query','https://doi.org/10.1016/j.xpro.2025.104107']),
        run_command(['/srv/literature/tools/library_search/library-search','query','--db',search,'--mode','fuzzy','--query','AND logic nanopartcle precision immuntherpy metastatic cancer']),
        run_command(['/srv/literature/tools/library_search/library-search','query','--db',search,'--mode','lexical','--query','severely polarized extracellular acidity tumor cells']),
        run_command(['/srv/literature/tools/library_search/library-search','query','--db',search,'--mode','curation','--query','unprocessed source observation']),
    ]
    checks=check_candidate(root)
    query_expectations = {
        'exact_G151_top5': query_contains_source(commands[3], 'G151', 5),
        'fuzzy_G153_top5': query_contains_source(commands[4], 'G153', 5),
        'lexical_G146_top5': query_contains_source(commands[5], 'G146', 5),
        'lexical_routes_canonical': result_routes_are_canonical(commands[5]),
        'curation_G140_top5': query_contains_source(commands[6], 'G140', 5),
    }
    checks['query_expectations'] = query_expectations
    after=snapshot(immutable)
    immutable_unchanged=before==after
    objects_after=snapshot(sorted((root/'objects/sha256').glob('*/*.pdf'),key=str))
    objects_unchanged=objects_before==objects_after
    command_acceptance=[{**x,'acceptable':command_result_acceptable(x)} for x in commands]
    migration_completion=storage_migration_completion(root)
    checks['storage_migration_completion']=migration_completion
    hard=[migration_completion['completed'],checks['db_integrity'],checks['catalog_files_reopen'],checks['repaired_baseline_file_observations']==18,checks['search_integrity'],checks['manifest_validation'],checks['collection_works']==25,checks['valid_regular_file_observations']==43,checks['canonical_storage']['all_objects_valid'],checks['current_archive_path_references']==0,checks['doi_corrections'],checks['authors']['collection_works_with_authors']==25,checks['authors']['verified_metadata']==25,checks['preserved_baseline_extraction']['extraction_blocks']==5667,checks['preserved_baseline_extraction']['batch_versions_unprocessed']==25,checks['search_counts']['search_paper_fts']==checks['search_counts']['papers'],checks['search_counts']['search_block_fts']==checks['search_counts']['extraction_blocks'],checks['exports_parse'],all(query_expectations.values()),build['baseline_path_repairs']['repaired']==4,build['second_ingest']['idempotent_noop'],immutable_unchanged,objects_unchanged,all(x['acceptable'] for x in command_acceptance)]
    report={'report_version':5,'generated_at':datetime.now(UTC).isoformat(),'status':'accepted-starting-baseline','scope':'gao_lab_batch_001','build':build,'commands':command_acceptance,'checks':checks,'immutable_sources':{'before':before,'after':after,'unchanged':immutable_unchanged},'immutable_objects':{'before':objects_before,'after':objects_after,'unchanged':objects_unchanged},'overall_success':all(hard),'unresolved_ambiguities':[]}
    path=root/'reports/gao_lab_batch_001_acceptance.json'; path.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    # Independent reopen after report write.
    with sqlite3.connect(root/'catalog/library_v1.db') as c:
        if c.execute('PRAGMA integrity_check').fetchone()[0] != 'ok': raise RuntimeError('final catalog reopen failed')
    json.loads(path.read_text(encoding='utf-8'))
    predelete_path=root/'reports/pdf_storage_migration_predelete_v1.json'
    predelete_path.unlink(missing_ok=True)
    return {'report':str(path),'report_sha256':sha256(path),'storage_migration_complete':migration_completion['completed'],'overall_success':report['overall_success'],'checks':checks}
