import unittest
from pathlib import Path

from tests.run_blind_holdout import evaluate_records

DB = Path('/srv/literature/pilots/search_v2/library_search_v2.db')


class HoldoutEvaluatorTests(unittest.TestCase):
    def test_metrics_separate_answerable_retrieval_from_no_match_abstention(self):
        records = [
            {
                'query_id': 'T001', 'mode': 'exact', 'query': '10.1126/sciimmunol.adj3945',
                'expected_outcome': 'matches', 'expected_pilot_ids': ['P01', 'P02'],
                'location_required': False, 'expected_pdf_page': None,
                'expected_section': None, 'expected_block_id': None, 'notes': '',
            },
            {
                'query_id': 'T002', 'mode': 'exact', 'query': '10.9999/absent',
                'expected_outcome': 'no_confident_match', 'expected_pilot_ids': [],
                'location_required': False, 'expected_pdf_page': None,
                'expected_section': None, 'expected_block_id': None, 'notes': '',
            },
        ]
        report = evaluate_records(DB, records)
        self.assertEqual(report['answerable']['queries'], 1)
        self.assertEqual(report['answerable']['recall_at_1'], 1.0)
        self.assertEqual(report['unanswerable']['queries'], 1)
        self.assertEqual(report['unanswerable']['correct_abstentions'], 1)
        self.assertEqual(report['unanswerable']['abstention_accuracy'], 1.0)
        self.assertEqual(report['false_positive_queries'], [])

    def test_multi_source_expectation_requires_all_expected_ids_in_one_canonical_result(self):
        records = [{
            'query_id': 'T-MULTI', 'mode': 'exact', 'query': '10.1126/sciimmunol.adj3945',
            'expected_outcome': 'matches', 'expected_pilot_ids': ['P01', 'P99'],
            'location_required': False, 'expected_pdf_page': None,
            'expected_section': None, 'expected_block_id': None, 'notes': '',
        }]
        report = evaluate_records(DB, records)
        self.assertFalse(report['queries'][0]['hit'])
        self.assertEqual(report['answerable']['recall_at_5'], 0.0)

    def test_multi_record_expectation_accepts_all_expected_ids_across_top_five(self):
        records = [{
            'query_id': 'T-MULTI-RECORD', 'mode': 'curation',
            'query': 'Which local-PDF records are blocked pending OCR rather than successfully text-extracted?',
            'expected_outcome': 'matches', 'expected_pilot_ids': ['P15', 'P16', 'P18'],
            'location_required': False, 'expected_pdf_page': None,
            'expected_section': None, 'expected_block_id': None, 'notes': '',
        }]
        report = evaluate_records(DB, records)
        self.assertTrue(report['queries'][0]['hit'])
        self.assertEqual(report['answerable']['recall_at_5'], 1.0)

    def test_evidence_route_requires_expected_page_section_block_and_artifact_match(self):
        records = [{
            'query_id': 'T003', 'mode': 'evidence',
            'query': 'Quote the passage showing that host or cDC1 STING, rather than cancer-cell STING, governs antitumor efficacy.',
            'expected_outcome': 'matches', 'expected_pilot_ids': ['P01', 'P02'],
            'location_required': True, 'expected_pdf_page': 3,
            'expected_section': 'Results > Host STING–IFN-\u00adI signaling is important for',
            'expected_block_id': 'block:0257928305d4d5eb413b4acb', 'notes': '',
        }]
        report = evaluate_records(DB, records)
        row = report['queries'][0]
        self.assertTrue(row['hit'])
        self.assertTrue(row['valid_expected_route'])
        self.assertEqual(report['answerable']['valid_required_routes'], 1)


if __name__ == '__main__':
    unittest.main()
