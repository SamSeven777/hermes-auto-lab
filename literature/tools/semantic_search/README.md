# semantic_search

Read-only semantic retrieval and route-validation primitives for the Runyu Lab central literature corpus.

The package does **not** modify the authoritative catalog, accepted search database, or canonical PDF bytes. Extraction databases, page artifacts, semantic chunks, records, and indexes are derived candidates.

## Current state

The current full-corpus candidate is:

`/srv/literature/pilots/semantic_full_v1/`

Its release state is `BASIC_SUCCESS_CANDIDATE`, not production or blind acceptance. Always inspect:

- `REPORT.md`
- `full_corpus_acceptance_v1.json`
- `final_validation_v1.json`

rather than relying on remembered counts.

At the validated snapshot the candidate represents the complete known identity corpus, all canonical PDFs, explicit metadata-only states, and exact chunk-to-page-to-PDF routes.

## Architecture

```text
Lily/subagent canonical-English query planning
  -> paper-first exact dense retrieval
  -> within-paper non-reference chunk retrieval
  -> chunk/source-span/PDF-hash reopening
  -> support and skeptical readers
  -> Lily adjudication or abstention
```

- Local models are **embedding encoders only**.
- Chinese and alias-heavy questions receive scientific translation/alias expansion before the compact English full-corpus encoder.
- Retrieval scores are navigation signals, not evidence.
- Metadata-only papers remain discoverable but cannot emit fabricated content routes.

## Models

### Full-corpus baseline

- `sentence-transformers/all-MiniLM-L6-v2`
- revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`
- 384 dimensions; Apache-2.0
- no named query prompt; agent supplies canonical English

### Multilingual development reference

- `Qwen/Qwen3-Embedding-0.6B`
- revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`
- 1,024 dimensions; Apache-2.0

Qwen remains useful for multilingual/model comparison. The compact MiniLM index is the operational CPU-efficient full-corpus baseline.

## Implemented behavior

- project paper metadata and exact source routes into immutable `SemanticRecord` values;
- exact normalized-cosine search without ANN confounding;
- paper-level result collapse;
- query-routed reciprocal-rank fusion primitives;
- deterministic page-aware chunking with original block spans;
- reference-namespace exclusion from the default semantic lane;
- preferred-manifestation selection to suppress same-work duplicate rankings;
- chunk artifact -> source page -> source block/offset/text -> canonical PDF hash validation;
- SHA-256–verified index persistence and reopen;
- safe JSONL reopen when records contain Unicode line separators;
- embedding adapters with and without named query prompts.

## Tests

Base suite:

```bash
cd /srv/literature/tools/semantic_search
PYTHONPATH=src python3.12 -m unittest discover -s tests -v
```

Including both live embedding backends:

```bash
cd /srv/literature/tools/semantic_search
RUN_MODEL_INTEGRATION=1 PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

The final full-corpus acceptance run recorded **12/12 passing tests**.

## Full-corpus artifacts

- report: `/srv/literature/pilots/semantic_full_v1/REPORT.md`
- acceptance: `/srv/literature/pilots/semantic_full_v1/full_corpus_acceptance_v1.json`
- final validation: `/srv/literature/pilots/semantic_full_v1/final_validation_v1.json`
- extraction candidate DB: `/srv/literature/pilots/semantic_full_v1/full_corpus_extraction_candidate_v1.db`
- chunks: `/srv/literature/pilots/semantic_full_v1/full_corpus_chunks_v1.jsonl`
- semantic records: `/srv/literature/pilots/semantic_full_v1/full_corpus_semantic_records_v1.jsonl`
- dense index: `/srv/literature/pilots/semantic_full_v1/index_minilm_l6_v2_full496/`
- retrieval evaluation: `/srv/literature/pilots/semantic_full_v1/full_corpus_retrieval_evaluation_v1.json`
- curator route verdict: `/srv/literature/pilots/semantic_full_v1/full_corpus_route_curator_verdict_v1.json`

## Query usage

Lily should first create a canonical-English query plan. For paper discovery, load the exact index and restrict to `record_type == "paper"`. After choosing papers, restrict the same index to each `paper_id` and `record_type == "passage"`, then validate selected results with `validate_chunk_route` from `semantic_search.full_corpus`.

Do not query all passage records as a substitute for paper-first retrieval: passage density and noisy bibliography/methods text can displace the correct paper.

## Known limits

- Four physical PDFs are explicitly OCR/layout blocked.
- Accepted metadata-only papers have no local content evidence.
- Section/reference typing is heuristic and still has visible short/long/duplicate chunk exceptions.
- Agent planning quality matters for Chinese, gene aliases, causal contrasts, and uncommon acronyms.
- Exact route validity does not establish scientific entailment.
- Existing development and smoke evaluations are exposed; production still requires a new independent holdout with abstention and contradiction gates.
