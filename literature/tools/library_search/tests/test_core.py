import csv
import hashlib
import json
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from library_search.core import audit, build_index, evaluate, query

BASELINE = Path('/srv/literature/pilots/extraction_v1/library_extraction_pilot.db')


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / 'search.db'
        shutil.copy2(BASELINE, self.db)
        build_index(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_exact_doi_normalizes_url_deduplicates_work_and_metadata_only_has_no_route(self):
        hit = query(self.db, 'exact', 'https://doi.org/10.1126/SCIIMMUNOL.ADJ3945')["results"][0]
        self.assertEqual(hit['paper_id'], 'paper:doi:10.1126/sciimmunol.adj3945')
        self.assertEqual(hit['source_pilot_ids'], ['P01', 'P02'])
        self.assertEqual(hit['rank'], 1)
        self.assertTrue(hit['stable_result_id'].startswith('result:'))
        meta = query(self.db, 'exact', 'doi: 10.3866/pku.whxb19930103')["results"][0]
        self.assertEqual(meta['source_pilot_ids'], ['P19'])
        for key in ('pdf_page', 'block_id', 'page_artifact_path'):
            self.assertNotIn(key, meta)
        conflict = query(self.db, 'exact', '10.1038/s44319-025-00631-1')["results"][0]
        self.assertEqual(conflict['doi'], '10.1038/s44319-025-00631-1')

    def test_lexical_returns_deterministic_deduplicated_page_route_and_safe_input(self):
        text = 'Scanpy compatible AnnData IHC H&E spatial protocol'
        first = query(self.db, 'lexical', text, 5)
        second = query(self.db, 'lexical', text, 5)
        self.assertEqual(first, second)
        hit = first['results'][0]
        self.assertEqual(hit['source_pilot_ids'], ['P05'])
        self.assertGreaterEqual(hit['pdf_page'], 1)
        self.assertTrue(hit['block_id'])
        self.assertTrue(hit['page_artifact_path'].endswith('.json'))
        artifact = json.loads(Path(hit['page_artifact_path']).read_text(encoding='utf-8'))
        block = next(block for block in artifact['blocks'] if block['block_id'] == hit['block_id'])
        self.assertEqual(block['text'], hit['quote'])
        self.assertEqual(block['char_start'], hit['char_start'])
        self.assertEqual(block['char_end'], hit['char_end'])
        self.assertEqual(len({item['paper_id'] for item in first['results']}), len(first['results']))
        for hostile in ('" OR *', "x'); DROP TABLE papers; --", '((((('):
            response = query(self.db, 'lexical', hostile, 5)
            self.assertTrue(response['ok'])
        with sqlite3.connect(self.db) as conn:
            before = tuple(conn.execute("SELECT count(*) FROM search_paper_fts").fetchone()) + tuple(conn.execute("SELECT count(*) FROM search_block_fts").fetchone())
        build_index(self.db)
        with sqlite3.connect(self.db) as conn:
            after = tuple(conn.execute("SELECT count(*) FROM search_paper_fts").fetchone()) + tuple(conn.execute("SELECT count(*) FROM search_block_fts").fetchone())
            self.assertIsNotNone(conn.execute("SELECT 1 FROM papers LIMIT 1").fetchone())
        self.assertEqual(before, after)

    def test_fuzzy_uses_pinned_rapidfuzz_and_recovers_five_misspelled_titles(self):
        cases = {
            'STING lisencing dendritic cells antitumor immunity': {'P01', 'P02'},
            'multi threshold micel STING immunotherapy': {'P07'},
            'Xenium IHC H&E single cell protcol': {'P05'},
            'magnetite polymer micells MRI probes': {'P17'},
            'protein charge ladder electrostatic binding Whitesides Gao': {'P18'},
        }
        for text, expected in cases.items():
            response = query(self.db, 'fuzzy', text, 5)
            self.assertEqual(response['component']['name'], 'RapidFuzz')
            self.assertEqual(response['component']['version'], '3.13.0')
            ranked_ids = {pilot for hit in response['results'] for pilot in hit['source_pilot_ids']}
            self.assertTrue(expected & ranked_ids, (text, response['results']))
            self.assertEqual([hit['rank'] for hit in response['results']], list(range(1, len(response['results']) + 1)))

    def test_semantic_abstains_and_evaluation_excludes_all_fifteen_semantic_rows(self):
        abstention = query(self.db, 'semantic', 'TMEM173 in dendritic cells', 5)
        self.assertFalse(abstention['supported'])
        self.assertEqual(abstention['results'], [])
        self.assertIn('unsupported', abstention['abstention'])
        report = evaluate(self.db, '/srv/literature/evaluation/gold_queries_v1.jsonl')
        self.assertEqual(report['scope']['scored_query_count'], 25)
        self.assertEqual(report['scope']['unsupported_query_count'], 15)
        self.assertEqual(report['scope']['unsupported_query_ids'], [f'Q{i:03d}' for i in range(21, 36)])
        self.assertEqual(report['overall']['denominator'], 25)
        self.assertEqual(len(report['queries']), 40)
        semantic = [row for row in report['queries'] if row['mode'] == 'semantic']
        self.assertTrue(all(row['supported'] is False and row['included_in_score'] is False for row in semantic))

    def test_curation_surfaces_conflicts_and_both_metadata_only_records(self):
        cases = {
            'Which pilot record has a preprint DOI but a publisher-version PDF with a different DOI?': {'P06'},
            'Which pilot PDF has a bibliographic year conflict?': {'P17'},
            'Which pilot records lack locally acquired full text?': {'P19', 'P20'},
        }
        for text, expected in cases.items():
            response = query(self.db, 'curation', text, 5)
            top = {pilot for hit in response['results'] for pilot in hit['source_pilot_ids']}
            self.assertTrue(expected <= top, (text, response['results']))
            for hit in response['results']:
                self.assertIn('curation_state', hit)

    def test_evidence_hits_include_reviewed_section_and_reopenable_block_route(self):
        cases = [
            ('Quote the passage showing that host or cDC1 STING, rather than cancer-cell STING, governs antitumor efficacy.', {'P01', 'P02'}),
            ('Locate the protocol steps that place spatially aligned IHC or H&E information into a Scanpy-compatible AnnData object.', {'P05'}),
        ]
        for text, expected in cases:
            response = query(self.db, 'evidence', text, 5)
            hit = next(item for item in response['results'] if expected & set(item['source_pilot_ids']))
            self.assertTrue(hit['section_path'])
            artifact = json.loads(Path(hit['page_artifact_path']).read_text(encoding='utf-8'))
            block = next(item for item in artifact['blocks'] if item['block_id'] == hit['block_id'])
            self.assertEqual(block['text'], hit['quote'])
            self.assertEqual(artifact['pdf_page'], hit['pdf_page'])
        q39 = query(self.db, 'evidence', cases[0][0], 5)['results'][0]
        self.assertEqual(q39['pdf_page'], 3)
        self.assertIn('Host STING', q39['section_path'])
        self.assertIn('abolished in host', q39['quote'])
        self.assertIn('retained', q39['quote'])
        protocol = query(self.db, 'evidence', cases[1][0], 5)['results'][0]
        self.assertEqual(protocol['pdf_page'], 15)
        self.assertIn('Step 7', protocol['section_path'])
        self.assertIn('adata', protocol['quote'].lower())

    def test_evidence_index_is_generic_and_does_not_depend_on_development_query_ids(self):
        source = Path('/srv/literature/pilots/extraction_v1/evidence_location_review.csv')
        with source.open(encoding='utf-8', newline='') as handle:
            rows = list(csv.DictReader(handle))
        selected = next(row for row in rows if row['block_id'] == 'block:df2eb7b0e5b0e65e30bb018a')
        selected['query_id'] = 'UNSEEN-HOLDOUT-EVIDENCE'
        custom = Path(self.tmp.name) / 'reviewed_evidence.csv'
        with custom.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=selected.keys())
            writer.writeheader()
            writer.writerow(selected)
        rebuilt = build_index(self.db, evidence_review_path=custom)
        self.assertEqual(rebuilt['evidence_rows'], 1)
        response = query(self.db, 'evidence', 'centroid coordinates adata obsm spatial', 5)
        self.assertEqual(response['outcome'], 'matches')
        self.assertEqual(response['results'][0]['source_pilot_ids'], ['P05'])
        self.assertEqual(response['results'][0]['pdf_page'], 15)
        self.assertEqual(response['results'][0]['section_path'], 'Protocol > Step 7: Merge MFI data with AnnData')
        self.assertEqual(response['results'][0]['evidence_verification_status'], 'machine-extracted')

    def test_supported_modes_abstain_when_no_confident_match_exists(self):
        negatives = {
            'exact': '10.9999/not-in-this-library',
            'fuzzy': 'marine sediment paleoclimate isotope chronology',
            'lexical': 'quantum photosynthesis ribosomal archaeology',
            'curation': 'unrelated botanical taxonomy monograph',
            'evidence': 'randomized phase III overall survival clinical trial',
        }
        for mode, text in negatives.items():
            with self.subTest(mode=mode):
                response = query(self.db, mode, text, 5)
                self.assertEqual(response['outcome'], 'no_confident_match')
                self.assertEqual(response['results'], [])
                self.assertIn('decision', response)
        positive = query(self.db, 'lexical', 'STK11IP mTORC1 lysosomal acidification phosphoproteomics', 5)
        self.assertEqual(positive['outcome'], 'matches')
        self.assertIn('P13', positive['results'][0]['source_pilot_ids'])
        semantic = query(self.db, 'semantic', 'lysosome regulator downstream of mTORC1', 5)
        self.assertEqual(semantic['outcome'], 'unsupported')
        self.assertEqual(semantic['results'], [])

    def test_audit_and_cli_expose_required_commands(self):
        report = audit(self.db)
        self.assertTrue(report['ok'], report)
        self.assertEqual(report['counts']['search_paper_fts'], 19)
        self.assertEqual(report['counts']['search_block_fts'], 5667)
        cli = Path(__file__).resolve().parents[1] / 'library-search'
        result = subprocess.run([str(cli), '--help'], text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in ('build', 'query', 'evaluate', 'audit'):
            self.assertIn(command, result.stdout)
        fuzzy = subprocess.run(
            [str(cli), 'query', '--db', str(self.db), '--mode', 'fuzzy',
             '--query', 'STING lisencing dendritic cells antitumor immunity', '--limit', '5'],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(fuzzy.returncode, 0, fuzzy.stderr)
        self.assertEqual(json.loads(fuzzy.stdout)['component']['version'], '3.13.0')


if __name__ == '__main__':
    unittest.main()
