# KrishiWise — Phase 6 Final Handover Synchronization Report

## 1. Script Ownership & Unchanged Authoritative Hashes (Before vs. After `09b`)
- **Authoritative Writer (`09d_rebuild_registries_and_plans.py`):** Owns all 7 parameter, feature, and Phase 7 plan deliverables.
- **Read-Only Consumer (`09b_handover_deliverables.py` v2.0):** Reads `09d` outputs without overwriting them.

| Authoritative File | SHA-256 Before `09b` | SHA-256 After `09b` | Match |
|---|---|---|---|
| `parameter_availability_final.csv` | `32dd821a1ef7f562...` | `32dd821a1ef7f562...` | IDENTICAL |
| `phase_7_parameter_gap_registry.csv` | `29829b501dab744f...` | `29829b501dab744f...` | IDENTICAL |
| `phase_7_input_requirements.md` | `6efeb4b773fcce49...` | `6efeb4b773fcce49...` | IDENTICAL |
| `phase_7_agronomic_knowledge_plan.md` | `d2db4942e9ff3a12...` | `d2db4942e9ff3a12...` | IDENTICAL |
| `phase_7_scenario_eligibility_plan.md` | `586625a8cb91d704...` | `586625a8cb91d704...` | IDENTICAL |
| `analytical_feature_registry_final.csv` | `18e9781d4a8cae1a...` | `18e9781d4a8cae1a...` | IDENTICAL |
| `parameter_feature_crosswalk.csv` | `9ad987b6033ae4d7...` | `9ad987b6033ae4d7...` | IDENTICAL |

## 2. Final 109-Parameter Availability Classification Counts
- **Conditional observed values:** `33`
- **Regional context:** `21`
- **Available observed values:** `14`
- **Farmer-provided inputs:** `13`
- **Knowledge-base requirements:** `10`
- **Future model outputs:** `9`
- **Scenario-only information:** `3`
- **Derived information:** `2`
- **Missing information:** `2`
- **Scientifically unsupported information:** `2`

## 3. Validation Coverage & Remaining Scientific Blockers (`phase_6_validation_summary.csv`)
- `CHK-001` [PASS] Immutable Phase 5 raw SHA-256 integrity: 92/92 verified, 0 mismatches, 0 missing
- `CHK-002` [PASS] Full-schema Parquet inventory & lifecycle classification: 90 Parquets inventoried with full schemas
- `CHK-003` [PASS] Computed source disposition reconciliation: 41 sources checked, 0 discrepancies
- `CHK-004` [PASS] Full 49,010-row NSS lineage composite-key integrity: 49010 links audited, 0 orphans, 0 dup logical links
- `CHK-005` [PASS] Computed 12-dataset partition manifest vs Parquet integrity + HH/FV overlap: 12/12 PASS (59472 rows), HH_overlap=0, FV_overlap=0
- `CHK-006` [PASS] Computed allowlist & target-leakage audit across 12 datasets: 12/12 datasets PASS
- `CHK-007` [PASS] DuckDB read-only analytical database validation: 12 views, non-null human_error=0
- `CHK-008` [BLOCKED] Market price forecasting readiness: 405,171 rows structurally cleaned; semantics/units/location unresolved
- `CHK-009` [WARNING] Post-2012 historical yield scale consistency: 3,916 rows excluded as INCONSISTENT_MEASUREMENT_SCALE (~100x jump)
- `CHK-010` [BLOCKED] Confirmed human-error ground truth: 0/2,098 non-null (confirmed_human_error retained all-NULL)

## 4. Source Reconciliation Results (`source_reconciliation_validation_final.csv`)
- Checked `41` sources using full-source denominators where applicable (`indian_agriculture_realistic_dataset.csv`: `15,000`; `S-7-3-48-992.pdf`: `10`) — **`0` discrepancies**.
