# Operational reform — science-first revision

**Status:** active  
**Effective:** 2026-08-18  
**Owner:** Ram  
**Scope:** all active/planning lab projects

## Primary rule

The unit of work is one scientific decision or manuscript claim. Optimize for important, defensible science and high-level papers. Use only the process needed to protect scientific validity, irreplaceable data, active compute and credible manuscript review.

## Mandatory controls

1. Use project-qualified IDs `<project_id>::WP-N`; amend an existing WP unless the scientific question, owner or canonical deliverable materially changes.
2. Ram assigns one mutating owner per overlapping output scope. Independent evidence, engineering and scientific scopes may run in parallel.
3. Use `/srv/shared/standards/SCIENCE_FIRST_WORK_PACKET.md`; technical/transfer fields are conditional on relevance.
4. Register one decision-bearing candidate bundle rather than separate current rows for workflow, run, result, figures, report and validation.
5. Use `/srv/shared/standards/SCIENCE_FIRST_VALIDATION_TIERS.md`; intermediate renders never receive release-scale validation.
6. Use one semantic preflight, one final visual review and at most two targeted correction cycles. After the second failure, simplify, narrow, redesign or drop the component.
7. Handoffs are required when ownership changes, not for same-owner render or wording corrections.
8. Every active/planning project keeps `CURRENT_FILES.md` at no more than 20 lines and STATUS near 12 lines: current question, accepted parent, no more than three live candidates, blocker, next decision/owner and release state.
9. Failed/superseded history stays in ARTIFACTS/DECISIONS/audit records and is excluded from current views.
10. Durable transfers use one kernel `flock` held by the worker for its lifetime; never duplicate a healthy worker to retrofit controls.
11. Raw data, accepted science, release pointers and closed projects remain protected. Physical cleanup requires an exact manifest and dependency check.
12. Custom Agent System v2/v2.1 JSON/SQLite runtimes remain rejected and are not authority.

## Success metrics

- Time from PI question to valid decision candidate.
- Time from accepted analysis to manuscript placement.
- Zero current claims above design/replication/measurement strength.
- Zero promoted diagnostic clustering fallback as biological structure.
- No more than two correction cycles per component.
- At most one current bundle row and two ownership transfers per scientific decision.
- At least 50% less control/validation overhead per accepted candidate across the next five decisions.
