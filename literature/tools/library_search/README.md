# library-search pilot

Bounded exact, SQLite FTS5 lexical/evidence, and RapidFuzz title retrieval over the accepted Runyu Lab literature pilot. Search indexes are derived and rebuildable; accepted catalog/extraction databases and source PDFs remain read-only baselines. This is lab-wide infrastructure under `/srv/literature/` and has no dependency on any scientific project, project state, or project artifact.

## Environment

Python 3.12 with pinned `RapidFuzz==3.13.0`. The existing `.venv` is local to this implementation.

## CLI

```bash
./library-search build --db /srv/literature/pilots/search_v1/library_search_pilot.db
./library-search query --db /srv/literature/pilots/search_v1/library_search_pilot.db --mode lexical --query 'STING cDC1 antitumor immunity' --limit 5
./library-search evaluate --db /srv/literature/pilots/search_v1/library_search_pilot.db --gold /srv/literature/evaluation/gold_queries_v1.jsonl --out /srv/literature/pilots/search_v1/search_evaluation_report.json
./library-search audit --db /srv/literature/pilots/search_v1/library_search_pilot.db
```

Semantic mode deliberately abstains. OCR, embeddings, Qdrant, LLM answer generation, UI, Dify, and production DB promotion are outside this pilot.

## Blind robustness status

Search v2 preserved the 25/25 development top-5 result and added generic reviewed-evidence FTS plus explicit `no_confident_match` outcomes. Its frozen one-shot 45-query holdout **failed**: answerable top-5 recall was 25/30 (83.33%), evidence recall was 1/4, evidence routes were valid for 1/4 required queries, and only 4/15 unanswerable queries correctly abstained. Do not promote v2 or use it as the front end for a local-LLM worker. See `/srv/literature/pilots/search_v2/search_v2_test_report.json` and `/srv/literature/handoffs/lily_20260730_search_v2_blind_holdout.md`.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```
