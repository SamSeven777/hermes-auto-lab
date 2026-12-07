from __future__ import annotations

import json
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from library_assist.core import (
    WorkflowError,
    audit_workflow,
    evaluate_assisted,
    generate_packets,
    validate_verdicts,
)

DB = Path('/srv/literature/pilots/search_v3/library_search_v3.db')
QUESTIONS = Path('/srv/literature/evaluation/assist_questions_v2.jsonl')
VERDICT_FIELDS_FOR_TEST = {'query_id','assisted_outcome','selected_pilot_ids','support_state','evidence_routes','rationale','provenance_paths'}


class CandidatePacketTests(unittest.TestCase):
    def test_packets_are_broad_gold_free_and_preserve_exact_and_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            question_path = Path(tmp) / 'questions.jsonl'
            rows = [json.loads(x) for x in QUESTIONS.read_text().splitlines() if x.strip()]
            chosen = [next(x for x in rows if x['query_id'] == qid) for qid in ('N001', 'N039')]
            question_path.write_text('\n'.join(json.dumps(x) for x in chosen) + '\n')
            out = Path(tmp) / 'packets.jsonl'
            report = generate_packets(question_path, DB, out)
            packets = [json.loads(x) for x in out.read_text().splitlines()]
            self.assertEqual(report['packet_count'], 2)
            self.assertEqual({x['query_id'] for x in packets}, {'N001', 'N039'})
            self.assertTrue(all(x['label'] == 'assisted-regression-only' for x in packets))
            self.assertTrue(all(len(x['candidates']) == 19 for x in packets))
            self.assertFalse(any('expected_' in json.dumps(x) or 'hidden_gold' in json.dumps(x) for x in packets))
            exact = next(x for x in packets if x['query_id'] == 'N001')
            p03 = next(c for c in exact['candidates'] if 'P03' in c['source_pilot_ids'])
            self.assertIn('exact_identifier', p03['candidate_channels'])
            evidence = next(x for x in packets if x['query_id'] == 'N039')
            routes = [r for c in evidence['candidates'] for r in c['reviewed_evidence_routes']]
            self.assertTrue(routes)
            route = routes[0]
            artifact = json.loads(Path(route['page_artifact_path']).read_text())
            self.assertTrue(any(b['block_id'] == route['block_id'] and b['text'] == route['quote'] for b in artifact['blocks']))
            p12 = next(c for c in evidence['candidates'] if 'P12' in c['source_pilot_ids'])
            claim_routes = [x['evidence_route'] for x in p12['structured_claims'] if x.get('evidence_route')]
            self.assertTrue(claim_routes)
            claim_artifact = json.loads(Path(claim_routes[0]['page_artifact_path']).read_text())
            self.assertTrue(any(b['block_id'] == claim_routes[0]['block_id'] and b['text'] == claim_routes[0]['quote'] for b in claim_artifact['blocks']))

    def test_question_input_rejects_hidden_gold_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp) / 'q.jsonl'
            q.write_text(json.dumps({'query_id':'X','query':'x','expected_pilot_ids':['P01']}) + '\n')
            with self.assertRaisesRegex(WorkflowError, 'hidden gold'):
                generate_packets(q, DB, Path(tmp) / 'out.jsonl')


class VerdictValidationTests(unittest.TestCase):
    def test_public_verdict_schema_declares_exact_contract(self):
        schema = json.loads(Path('/srv/literature/tools/library_assist/verdict_schema_v1.json').read_text())
        self.assertEqual(set(schema['required']), VERDICT_FIELDS_FOR_TEST)
        self.assertEqual(schema['properties']['assisted_outcome']['enum'], ['matches', 'no_confident_match'])
        self.assertFalse(schema['additionalProperties'])

    @staticmethod
    def route_for(pilot_id='P12', block_id=None):
        con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT paper_id,pilot_id,version_id,file_sha256,pdf_page,printed_page_label,block_id,char_start,char_end,page_artifact_path,source_pdf_path,section_path,quote FROM search_evidence_fts WHERE pilot_id=? AND (? IS NULL OR block_id=?) ORDER BY CAST(pdf_page AS INTEGER),CAST(char_start AS INTEGER) LIMIT 1", (pilot_id, block_id, block_id)).fetchone()
        con.close()
        return dict(row)

    def valid_verdict(self):
        return {'query_id':'N041','assisted_outcome':'matches','selected_pilot_ids':['P12'],
                'support_state':'supported','evidence_routes':[self.route_for()],
                'rationale':'Curator reopened the reviewed abstract block.',
                'provenance_paths':[str(DB), '/srv/literature/pilots/assist_v1/candidate_packets_v2.jsonl']}

    def test_validator_reopens_exact_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            packet = Path('/srv/literature/pilots/assist_v1/candidate_packets_v2.jsonl')
            packet.parent.mkdir(parents=True, exist_ok=True)
            packet.touch(exist_ok=True)
            src, out = Path(tmp)/'v.jsonl', Path(tmp)/'validated.jsonl'
            src.write_text(json.dumps(self.valid_verdict()) + '\n')
            report = validate_verdicts(src, DB, out)
            self.assertEqual(report['validated_count'], 1)
            self.assertEqual(json.loads(out.read_text())['validation_label'], 'assisted-regression-only')

    def test_validator_accepts_minimal_curator_route_and_enriches_it_from_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            verdict = self.valid_verdict()
            full = verdict['evidence_routes'][0]
            verdict['evidence_routes'] = [{key: full[key] for key in ('pilot_id','pdf_page','section_path','block_id','page_artifact_path')}]
            src, out = Path(tmp)/'v.jsonl', Path(tmp)/'validated.jsonl'
            src.write_text(json.dumps(verdict) + '\n')
            self.assertEqual(validate_verdicts(src, DB, out)['validated_count'], 1)
            enriched = json.loads(out.read_text())['evidence_routes'][0]
            self.assertEqual(set(enriched), set(full))
            self.assertEqual(enriched['quote'], full['quote'])

    def test_validator_accepts_exact_fulltext_block_route_with_curator_section_annotation(self):
        con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True); con.row_factory = sqlite3.Row
        row = con.execute("SELECT b.paper_id,b.pilot_id,b.version_id,b.file_sha256,b.pdf_page,p.printed_page_label,b.block_id,b.char_start,b.char_end,p.page_artifact_path,d.source_path AS source_pdf_path,b.text AS quote FROM extraction_blocks b JOIN fulltext_pages p ON p.run_id=b.run_id AND p.pilot_id=b.pilot_id AND p.pdf_page=b.pdf_page JOIN extraction_documents d ON d.run_id=b.run_id AND d.pilot_id=b.pilot_id WHERE b.pilot_id='P03' AND b.block_id='block:a81f2000bef024b20be5803a'").fetchone(); con.close()
        route = dict(row); route['section_path'] = 'Abstract'
        verdict = {'query_id':'N039','assisted_outcome':'matches','selected_pilot_ids':['P03'],'support_state':'supported','evidence_routes':[route],'rationale':'Exact full-text block reopened; curator annotated its section.','provenance_paths':[str(DB)]}
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'v.jsonl'; out=Path(tmp)/'validated.jsonl'; src.write_text(json.dumps(verdict)+'\n')
            self.assertEqual(validate_verdicts(src, DB, out)['validated_count'], 1)

    def test_no_match_requires_empty_ids_and_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            verdict = self.valid_verdict() | {'assisted_outcome':'no_confident_match','selected_pilot_ids':['P03']}
            src = Path(tmp)/'v.jsonl'; src.write_text(json.dumps(verdict)+'\n')
            with self.assertRaisesRegex(WorkflowError, 'empty selected_pilot_ids'):
                validate_verdicts(src, DB, Path(tmp)/'out.jsonl')

    def test_validator_rejects_nonexact_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            verdict = self.valid_verdict(); verdict['evidence_routes'][0]['pdf_page'] = 99
            src = Path(tmp)/'v.jsonl'; src.write_text(json.dumps(verdict)+'\n')
            with self.assertRaisesRegex(WorkflowError, 'does not exactly match'):
                validate_verdicts(src, DB, Path(tmp)/'out.jsonl')


class EvaluatorTests(unittest.TestCase):
    def test_evaluator_requires_all_ids_scores_no_match_and_exact_route(self):
        route = VerdictValidationTests.route_for()
        verdicts = [
            {'query_id':'A','assisted_outcome':'matches','selected_pilot_ids':['P01','P02'],'support_state':'supported','evidence_routes':[],'rationale':'x','provenance_paths':[str(DB)],'validation_label':'assisted-regression-only'},
            {'query_id':'B','assisted_outcome':'no_confident_match','selected_pilot_ids':[],'support_state':'absent','evidence_routes':[],'rationale':'x','provenance_paths':[str(DB)],'validation_label':'assisted-regression-only'},
            {'query_id':'C','assisted_outcome':'matches','selected_pilot_ids':['P12'],'support_state':'supported','evidence_routes':[route],'rationale':'x','provenance_paths':[str(DB)],'validation_label':'assisted-regression-only'},
        ]
        gold = [
            {'query_id':'A','mode':'curation','expected_outcome':'matches','expected_pilot_ids':['P01','P02'],'location_required':False},
            {'query_id':'B','mode':'exact','expected_outcome':'no_confident_match','expected_pilot_ids':[],'location_required':False},
            {'query_id':'C','mode':'evidence','expected_outcome':'matches','expected_pilot_ids':['P12'],'location_required':True,'expected_pdf_page':route['pdf_page'],'expected_section':route['section_path'],'expected_block_id':route['block_id']},
        ]
        report = evaluate_assisted(verdicts, gold, DB)
        self.assertEqual(report['label'], 'assisted-regression-only')
        self.assertEqual(report['answerable']['all_source_ids_accuracy'], 1.0)
        self.assertEqual(report['no_match']['accuracy'], 1.0)
        self.assertEqual(report['modes']['evidence']['exact_route_accuracy'], 1.0)

    def test_evaluator_rejects_unvalidated_verdicts(self):
        with self.assertRaisesRegex(WorkflowError, 'validated'):
            evaluate_assisted([{'query_id':'A'}], [{'query_id':'A'}], DB)


class PublicWrapperTests(unittest.TestCase):
    def test_candidate_and_audit_wrappers_execute_real_work(self):
        root = Path('/srv/literature/tools/library_assist')
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp)/'q.jsonl'; out = Path(tmp)/'packets.jsonl'
            q.write_text(QUESTIONS.read_text().splitlines()[0] + '\n')
            candidate = subprocess.run([str(root/'library-assist-candidates'), '--questions', str(q), '--out', str(out)], text=True, capture_output=True)
            self.assertEqual(candidate.returncode, 0, candidate.stderr)
            self.assertEqual(len(out.read_text().splitlines()), 1)
            audit = subprocess.run([str(root/'library-assist-audit'), '--packets', str(out)], text=True, capture_output=True)
            self.assertEqual(audit.returncode, 0, audit.stderr)
            self.assertTrue(json.loads(audit.stdout)['ok'])
            all_questions = [json.loads(x) for x in QUESTIONS.read_text().splitlines() if x.strip()]
            q.write_text(json.dumps(next(x for x in all_questions if x['query_id'] == 'N041')) + '\n')
            verdict = VerdictValidationTests().valid_verdict()
            verdict['provenance_paths'] = [str(DB), str(out)]
            raw = Path(tmp)/'verdict.jsonl'; validated = Path(tmp)/'validated.jsonl'
            raw.write_text(json.dumps(verdict) + '\n')
            validation = subprocess.run([str(root/'library-assist-validate'), '--questions', str(q), '--verdicts', str(raw), '--out', str(validated)], text=True, capture_output=True)
            self.assertEqual(validation.returncode, 0, validation.stderr)
            self.assertEqual(json.loads(validated.read_text())['validation_status'], 'valid')


class AuditTests(unittest.TestCase):
    def test_audit_rejects_nested_hidden_gold_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            packet=Path(tmp)/'packets.jsonl'
            packet.write_text(json.dumps({'label':'assisted-regression-only','candidates':[{'expected_pilot_ids':['P01']}]})+'\n')
            report=audit_workflow(DB, Path('/srv/literature/pilots/extraction_v1/library_extraction_pilot.db'), packet)
            self.assertFalse(report['ok'])
            self.assertTrue(any('gold-field' in x for x in report['failures']))

    def test_audit_checks_databases_and_boundaries(self):
        report = audit_workflow(DB, Path('/srv/literature/pilots/extraction_v1/library_extraction_pilot.db'))
        self.assertTrue(report['ok'])
        self.assertEqual(report['databases']['search']['integrity_check'], 'ok')
        self.assertEqual(report['databases']['search']['foreign_key_failures'], 0)
        self.assertEqual(report['label'], 'assisted-regression-only')


if __name__ == '__main__':
    unittest.main()
