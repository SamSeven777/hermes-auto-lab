from __future__ import annotations
import unittest
from pathlib import Path
from library_batch import acceptance


class AcceptanceTests(unittest.TestCase):
    def test_libraryctl_audit_must_pass_without_stale_path_exceptions(self):
        command = {
            'command':['/srv/literature/tools/libraryctl/libraryctl','audit'],
            'exit_code':1,
            'stdout':'missing file: /archive/home.old/home/s441857/project/rag_corpus/full_text/010.pdf',
            'stderr':'',
        }
        self.assertFalse(acceptance.command_result_acceptable(command))
        command['exit_code'] = 0
        command['stdout'] = '{"ok": true, "failures": []}'
        self.assertTrue(acceptance.command_result_acceptable(command))

    def test_query_acceptance_requires_expected_source_within_cutoff(self):
        command = {'exit_code': 0, 'stdout': '{"outcome":"matches","results":[{"rank":1,"source_pilot_ids":["G151"]}]}' }
        self.assertTrue(acceptance.query_contains_source(command, 'G151', cutoff=5))
        self.assertFalse(acceptance.query_contains_source(command, 'G153', cutoff=5))

    def test_search_routes_must_expose_canonical_regular_objects(self):
        good = {'exit_code': 0, 'stdout': '{"outcome":"matches","results":[{"source_pdf_path":"/srv/literature/library/objects/sha256/aa/' + 'a' * 64 + '.pdf"}]}' }
        bad = {'exit_code': 0, 'stdout': '{"outcome":"matches","results":[{"source_pdf_path":"/archive/home.old/x.pdf"}]}' }
        self.assertTrue(acceptance.result_routes_are_canonical(good))
        self.assertFalse(acceptance.result_routes_are_canonical(bad))

    def test_candidate_requires_all_catalog_file_paths_to_reopen(self):
        checks = acceptance.check_candidate(Path('/srv/literature/library'))
        self.assertTrue(checks['catalog_files_reopen'])
        self.assertEqual(checks['repaired_baseline_file_observations'], 18)

    def test_exact_candidate_passes_core_invariants(self):
        checks = acceptance.check_candidate(Path('/srv/literature/library'))
        self.assertEqual(checks['collection_works'], 25)
        self.assertEqual(checks['valid_regular_file_observations'], 43)
        self.assertEqual(checks['canonical_storage']['regular_object_count'], 152)
        self.assertEqual(checks['canonical_storage']['unique_hashes'], 152)
        self.assertEqual(checks['canonical_storage']['total_bytes'], 313732539)
        self.assertTrue(checks['canonical_storage']['all_objects_valid'])
        self.assertEqual(checks['current_archive_path_references'], 0)
        self.assertTrue(checks['doi_corrections'])
        self.assertTrue(checks['db_integrity'])
        self.assertTrue(checks['exports_parse'])

    def test_storage_migration_is_completed_and_historical_sources_are_absent(self):
        report = acceptance.storage_migration_completion(Path('/srv/literature/library'))
        self.assertTrue(report['completed'])
        self.assertEqual(report['record_count'], 151)
        self.assertEqual(report['historical_sources_remaining'], 0)


if __name__ == '__main__': unittest.main()
