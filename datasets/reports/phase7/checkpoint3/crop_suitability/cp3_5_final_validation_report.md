# KrishiWise — Checkpoint 3.5 Final Validation & Targeted Enrichment Report

- **CP3.4 Baseline Verified:** All `11` tables (`53` evidence, `7` rules, `5` advisories, `37` reference-only, `1` quarantined, `210` gap cells, `16` tests) verified identical across CSV, Parquet, and DuckDB (`cp3_final_knowledge_integrity_validation.csv`).
- **Constraint Scope & Shared Advisory:** `RULE-0005` scoped strictly to `CULTIVATION_METHOD_CONSTRAINT` (`IRRIGATION_METHOD_AWD_ONLY`); `RULE-0001` scoped to `AGRICULTURAL_OPERATION_CONSTRAINT` across its 5 documented crops.
- **Bounded Telugu Enrichment:** Inspected `10` Jan–Oct 2026 TOC pages (`p.3`) + `6` targeted article pages (`Jul p.26–27`, `Sep p.16, 35`, `Oct p.30–31`); extracted `10` verified `E1` records (`KNW-0054..KNW-0063`) -> `6` new `E1` rules (`RULE-0008..RULE-0013`) + `3` advisories (`ADV-0006..ADV-0008`) in `structured_kb_v2/`.
- **Extended Validation:** `29/29` deterministic tests passed (`cp3_extended_rule_test_results.csv`); `0` immutable hash mismatches across `92` raw, `95` Phase 6, `109` params, `59,472` splits, `282` CP2F, `5` CP3.1A, `3` CP3.2, `8` CP3.3, and `23` CP3.4 files.
