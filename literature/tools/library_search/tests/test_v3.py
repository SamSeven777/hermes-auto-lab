import csv
import json
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from library_search.core import audit, build_index, normalize_doi, query

BASELINE = Path('/srv/literature/pilots/extraction_v1/library_extraction_pilot.db')
V3_EVIDENCE = Path('/srv/literature/pilots/search_v3/evidence_review_v3.csv')
V3_CLAIMS = Path('/srv/literature/pilots/search_v3/curator_claims_v1.csv')


class SearchV3Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / 'search_v3.db'
        shutil.copy2(BASELINE, self.db)
        build_index(self.db, evidence_review_path=V3_EVIDENCE, claims_path=V3_CLAIMS)

    def tearDown(self):
        self.tmp.cleanup()

    def test_bare_doi_resolver_hosts_normalize_generically(self):
        self.assertEqual(normalize_doi('doi.org/10.1136/JITC-2021-003960'), '10.1136/jitc-2021-003960')
        self.assertEqual(normalize_doi('dx.doi.org/10.1093/JNCI/DJAD151'), '10.1093/jnci/djad151')
        hit = query(self.db, 'exact', 'doi.org/10.1136/jitc-2021-003960')['results'][0]
        self.assertEqual(hit['source_pilot_ids'], ['P14'])

    def test_biomedical_aliases_recover_mtor_complex_and_lumenal_wording_without_lowering_gate(self):
        response = query(
            self.db,
            'lexical',
            'Ser404 phosphorylation connects mTOR complex 1 to V-ATPase control of the lysosomal lumen',
        )
        self.assertEqual(response['outcome'], 'matches')
        self.assertIn('P13', response['results'][0]['source_pilot_ids'])
        absent = query(self.db, 'lexical', 'mTOR complex 1 lumenal marine pottery rainfall')
        self.assertEqual(absent['outcome'], 'no_confident_match')
        self.assertEqual(absent['decision']['threshold'], 3)

    def test_fuzzy_title_coherence_rejects_compositional_decoys(self):
        decoys = (
            'Protonation cooperativity of a tumor activatable interleukin two polymer',
            'Multi threshold magnetite micelle for STING magnetic resonance immunotherapy',
            'Lactate activatable STK11IP nanovaccine for lysosomal immunotherapy',
        )
        for text in decoys:
            with self.subTest(text=text):
                response = query(self.db, 'fuzzy', text)
                self.assertEqual(response['outcome'], 'no_confident_match')
                self.assertEqual(response['results'], [])
        positive = query(self.db, 'fuzzy', 'Targting seveer acidty for tumor activatble interlukin two therpy')
        self.assertEqual(positive['outcome'], 'matches')
        self.assertIn('P04', {source for hit in positive['results'] for source in hit['source_pilot_ids']})

    def test_evidence_prefers_the_curator_route_with_more_distinct_query_terms(self):
        response = query(
            self.db,
            'evidence',
            'Locate where the authors state that directional proton-and-lactate export produces a sub-pH-5.3 extracellular pocket.',
        )
        self.assertEqual(response['results'][0]['source_pilot_ids'], ['P09'])
        self.assertEqual(response['results'][0]['block_id'], 'block:4174520ce26731f07774bdde')
        self.assertEqual(response['results'][0]['pdf_page'], 1)

    def test_reviewed_contradictions_and_absences_force_truthful_abstention_in_supported_modes(self):
        cases = (
            ('lexical', 'lactate lowers TCF-1 and depletes stem-like CD8 cells while improving tumor control', 'contradicted'),
            ('curation', 'Which metadata-only pilot record has a curator-confirmed PMID?', 'absent'),
            ('evidence', 'Locate the Xenium protocol line that stores centroid coordinates in adata.varm["spatial"].', 'contradicted'),
        )
        for mode, text, state in cases:
            with self.subTest(mode=mode, text=text):
                response = query(self.db, mode, text)
                self.assertEqual(response['outcome'], 'no_confident_match')
                self.assertEqual(response['results'], [])
                self.assertEqual(response['assertion_state'], state)
        positive = query(
            self.db,
            'lexical',
            'sodium lactate raises TCF-1-positive stem-like cytotoxic T cells and improves tumor control',
        )
        self.assertEqual(positive['outcome'], 'matches')
        self.assertNotEqual(positive.get('assertion_state'), 'contradicted')

    def test_claim_guard_ignores_incidental_two_term_overlap(self):
        cases = (
            ('Which pilot record has a preprint DOI but a publisher-version PDF with a different DOI?', {'P06'}),
            ('Which pilot records lack locally acquired full text?', {'P19', 'P20'}),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                response = query(self.db, 'curation', text)
                observed = {source for hit in response['results'] for source in hit['source_pilot_ids']}
                self.assertTrue(expected <= observed, response)

    def test_collection_level_absence_claim_requires_no_paper_identity(self):
        claims = Path(self.tmp.name) / 'collection_claims.csv'
        with claims.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=(
                'claim_id', 'paper_id', 'subject', 'relation', 'object', 'polarity',
                'assertion_status', 'processing_state', 'evidence_block_id', 'verification_status',
            ))
            writer.writeheader()
            writer.writerow({
                'claim_id': 'collection-retraction-absence', 'paper_id': '',
                'subject': 'pilot collection', 'relation': 'contains',
                'object': 'retraction or expression-of-concern flag', 'polarity': 'negative',
                'assertion_status': 'absent', 'processing_state': 'not_applicable',
                'evidence_block_id': '', 'verification_status': 'curator-reviewed',
            })
        built = build_index(self.db, evidence_review_path=V3_EVIDENCE, claims_path=claims)
        self.assertEqual(built['claim_rows'], 1)
        response = query(self.db, 'curation', 'Which pilot article carries a retraction or expression-of-concern flag?')
        self.assertEqual(response['outcome'], 'no_confident_match')
        self.assertEqual(response['assertion_state'], 'absent')

    def test_curator_claim_schema_import_distinguishes_assertion_and_processing_states(self):
        claims = Path(self.tmp.name) / 'claims.csv'
        with claims.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=(
                'claim_id', 'paper_id', 'subject', 'relation', 'object', 'polarity',
                'assertion_status', 'processing_state', 'evidence_block_id', 'verification_status',
            ))
            writer.writeheader()
            writer.writerows((
                {
                    'claim_id': 'neutral-supported', 'paper_id': 'paper:doi:10.1126/sciimmunol.adj3945',
                    'subject': 'fixture alpha', 'relation': 'relates to', 'object': 'fixture beta',
                    'polarity': 'positive', 'assertion_status': 'supported', 'processing_state': 'successful',
                    'evidence_block_id': '', 'verification_status': 'curator-reviewed',
                },
                {
                    'claim_id': 'neutral-contradicted', 'paper_id': 'paper:doi:10.1126/sciimmunol.adj3945',
                    'subject': 'fixture gamma', 'relation': 'relates to', 'object': 'fixture delta',
                    'polarity': 'negative', 'assertion_status': 'contradicted', 'processing_state': 'blocked',
                    'evidence_block_id': '', 'verification_status': 'curator-reviewed',
                },
            ))
        built = build_index(self.db, claims_path=claims)
        self.assertEqual(built['claim_rows'], 2)
        audited = audit(self.db)
        self.assertTrue(audited['ok'], audited)
        self.assertEqual(audited['counts']['search_claim_records'], 2)
        self.assertEqual(audited['counts']['search_claim_fts'], 2)
        supported = query(self.db, 'claim', 'fixture alpha beta')
        self.assertEqual(supported['assertion_state'], 'supported')
        self.assertEqual(supported['results'][0]['processing_state'], 'successful')
        contradicted = query(self.db, 'claim', 'fixture gamma delta')
        self.assertEqual(contradicted['assertion_state'], 'contradicted')
        self.assertEqual(contradicted['results'][0]['processing_state'], 'blocked')
        unknown = query(self.db, 'claim', 'fixture epsilon zeta')
        self.assertEqual(unknown['assertion_state'], 'unknown')
        self.assertEqual(unknown['outcome'], 'no_confident_match')

    def test_public_cli_imports_claims_and_returns_truthful_unknown(self):
        import subprocess
        cli = Path(__file__).resolve().parents[1] / 'library-search'
        built = subprocess.run(
            [str(cli), 'build', '--db', str(self.db), '--claims', str(Path(self.tmp.name) / 'missing.csv')],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertFalse(json.loads(built.stdout)['claims_input_present'])
        searched = subprocess.run(
            [str(cli), 'query', '--db', str(self.db), '--mode', 'claim', '--query', 'unsupported neutral assertion'],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(searched.returncode, 0, searched.stderr)
        response = json.loads(searched.stdout)
        self.assertEqual(response['assertion_state'], 'unknown')
        self.assertEqual(response['outcome'], 'no_confident_match')


if __name__ == '__main__':
    unittest.main()
