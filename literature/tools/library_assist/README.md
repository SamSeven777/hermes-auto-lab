# Lily-assisted literature retrieval

This reusable workflow is **assisted-regression-only** and is never evidence of blind acceptance.

Public commands:

- `library-assist-candidates`: generate recall-oriented, hidden-gold-free candidate packets.
- `library-assist-validate`: validate curator-authored verdict JSONL and exactly reopen evidence routes.
- `library-assist-evaluate`: compare validated verdicts with hidden gold only after curation.
- `library-assist-audit`: run read-only database, route, packet, and boundary checks.

Verdict rows must contain exactly: `query_id`, `assisted_outcome`, `selected_pilot_ids`, `support_state`, `evidence_routes`, `rationale`, and `provenance_paths`. Do not create verdicts from candidate rankings; a real curator authors them.
