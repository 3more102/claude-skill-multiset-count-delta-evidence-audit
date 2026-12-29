---
name: multiset-count-delta-evidence-audit
description: Audit literal item multiplicities and signed count changes between explicit before and after arrays against reported per-token counts. Use for reconciliation of repeated labels, test-event inventories, or export counts; not for set deduplication, record matching, or sequence ordering.
---

Treat repeated tokens as evidence, not duplicates to remove. A missing observation is not a measured zero.

1. Establish which supplied arrays represent before and after, and what the reported counts actually measure. Do not invent missing observations, normalize spelling, change case, trim whitespace, or combine visually similar Unicode tokens.
2. Read [the input/report contract](references/schema.md). Transcribe only the explicit literal tokens and independently reported values. Do not generate observations from the expected counts.
3. Run `python3 <skill-directory>/scripts/audit.py <evidence.json>`. The helper reads one bounded local file and writes a report to stdout. Exit 0 means PASS, 1 means FAIL, 2 means invalid/unreadable input, 3 means REVIEW.
4. Explain all failing or missing fields and any unexpected token. Preserve the expected and observed evidence separately. A PASS validates multiplicity arithmetic only, not provenance, record identity, sequence equality, or the correctness of the original extraction.
5. Where source tokens or measurements are absent, ask for the original arrays or reports rather than manufacturing a clean result. Do not edit the source or publish the data as part of this audit.

For a concrete example see [synthetic evidence](examples/reconciliation.json).
