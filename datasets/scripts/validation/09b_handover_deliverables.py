"""
KrishiWise Phase 6 — Checkpoint 9: Phase 7 Handover Summary & Completion Report
Script: 09b_handover_deliverables.py
Version: 2.0 (Ownership Fixed: Reads but NEVER overwrites 09d authoritative files;
does NOT write phase_6_final_manifest.csv which is generated last by 09e_final_manifest.py)
"""
import os
import pandas as pd

import sys as _sys
_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _SCRIPTS_ROOT not in _sys.path:
    _sys.path.insert(0, _SCRIPTS_ROOT)
from config import DATASETS_ROOT as BASE
REPORTS = os.path.join(BASE, "reports", "phase6")

# Read authoritative files (NEVER overwrite!)
df_gap = pd.read_csv(os.path.join(REPORTS, "phase_7_parameter_gap_registry.csv"))
df_avail = pd.read_csv(os.path.join(REPORTS, "parameter_availability_final.csv"))
df_reg = pd.read_csv(os.path.join(REPORTS, "analytical_feature_registry_final.csv"))
df_val = pd.read_csv(os.path.join(REPORTS, "phase_6_validation_summary.csv"))

# 1. Step 9.11: modelling_readiness_matrix_final.csv (15 tasks)
readiness_rows = [
    ["1. Crop suitability assessment", "Soil, climate, topography, crop requirements", "Regional 33-dist soil, 1997-2015 climate", "Farmer farm NPK & location", "Suitability class", "0 (no farm ground truth)", "MISSING", "Telangana", "Static/Inference", "N/A", "Requires Phase 7 Agronomic KB & farmer soil test", "BLOCKED_PENDING_KB_AND_FARM_INPUT", "NOT_READY"],
    ["2. Succeeding crop recommendation", "Previous crop, soil, climate, profit", "NSS / Test.csv CNext (unverified)", "Farmer previous crop", "Optimal next crop", "0 (CNext != optimal)", "UNVERIFIED", "Telangana", "Inference", "N/A", "No verified optimal crop ground truth", "BLOCKED_PENDING_KB_AND_OPTIMAL_TARGET", "NOT_READY"],
    ["3. Regional historical crop prevalence baseline", "District-Year-Season area share", "453 TG rows (1997-2014)", "Lagged prev_dominant_crop", "Dominant area-share crop", "453", "VERIFIED_DESCRIPTIVE", "10 hist districts", "1997-2014", "Chronological/Context", "Historical area share != optimal crop", "CONTEXT_BASELINE_ONLY", "NOT_FOR_DIRECT_REC"],
    ["4. Historical yield estimation (B1)", "Prior valid yields, area, crop, season, geo", "yield_b1_analytical (4,734 rows)", "Annual-lag availability", "yield_t_ha (t/ha)", "4,734 (1997-2011)", "MASS_YIELD_UNIT_CONDITIONAL", "10 hist districts", "1997-2011", "Chronological (97-06/07-08/09-11)", "2013-19 excluded (~100x jump); annual lag unverified", "ELIGIBLE_WITH_ASSUMPTIONS", "RESEARCH_ONLY"],
    ["5. Conditional climate-enhanced yield research (B2)", "B1 + pre-sowing rain & temp lags", "4,734 matched rows", "Boundary equivalence", "yield_t_ha (t/ha)", "4,734 (1997-2011)", "MASS_YIELD_UNIT_CONDITIONAL", "10 hist keys", "1997-2011", "Chronological matched to B1", "Historical boundary equivalence unverified", "CONDITIONAL_RESEARCH_ONLY", "NOT_READY"],
    ["6. Market price forecasting", "Lagged model_raw, arrivals, calendar", "405,171 structurally cleaned", "None (blocked)", "Verified INR/quintal", "0 verified", "UNVERIFIED_PRICE_UNITS", "UNRESOLVED_LOCATION (169 yards)", "2021-2024", "Chronological (blocked)", "Model semantics, units & yard locations unverified", "BLOCKED", "NOT_READY"],
    ["7. Cultivation cost estimation", "Farm area, crop, input costs", "2,116 partial NSS groups; 59 hist ref", "Partial paid-out/imputed", "Comprehensive Cost C2/C3", "0 comprehensive", "PARTIAL_SURVEY_ONLY", "Telangana NSS / Hist", "2018-19 / 2000-21", "Inherited HH split", "184 paid-out & 1,827 imputed NaNs; partial != C2/C3", "PARTIAL_DESCRIPTIVE_ONLY", "NOT_READY"],
    ["8. Profit-oriented crop ranking", "Predicted yield, price, cost, farm area", "profitability_calculation_schema.csv", "Yield B1 only", "Expected profit INR", "0", "BLOCKED", "Telangana", "Inference", "N/A", "Blocked pending verified prices, Cost C2/C3 & yield", "BLOCKED", "NOT_READY"],
    ["9. Reported crop loss classification", "b16q2, State_District, conditional advice/cost", "2,098 NSS rows (958 HHs)", "advice & partial cost", "reported_loss_binary / cause / group", "2,098", "VERIFIED_RETROSPECTIVE_PROXY", "Telangana NSS", "2018-19", "HH-grouped 70/15/15 (seed=42)", "Retrospective only; not prospective prediction", "RETROSPECTIVE_RESEARCH_ONLY", "NOT_READY"],
    ["10. Reported loss association analysis", "crop_code_raw, reported_loss_group", "2,098 transactions", "advice_accessed/adopted", "Itemset co-occurrence", "2,098", "VERIFIED_RETROSPECTIVE_PROXY", "Telangana NSS", "2018-19", "Inherited HH split", "Apriori/FP-Growth deferred to Phase 8", "RETROSPECTIVE_RESEARCH_ONLY", "NOT_READY"],
    ["11. Confirmed human-factor loss prediction", "Causal management error evidence", "0", "None", "confirmed_human_error", "0 (all-NULL)", "MISSING_GROUND_TRUTH", "Telangana NSS", "2018-19", "N/A", "Biological/non-natural loss != confirmed human error", "BLOCKED_UNSUPPORTED", "NOT_READY"],
    ["12. Residual nutrient estimation", "Initial soil NPK, uptake, fertilizer", "33-dist total N, SHC %", "Farmer soil test", "Post-harvest residual NPK", "0", "MISSING_PARAMETER", "Farm level", "Inference", "N/A", "Requires Phase 7 mass-balance scenarios & KB", "BLOCKED_PENDING_SCENARIO_AND_KB", "NOT_READY"],
    ["13. Fertilizer recommendation", "Farm soil NPK, target yield, crop uptake", "data_core.csv (exp only)", "Farmer soil test", "Approved NPK dosage (kg/ha)", "0 real TG", "EXPERIMENTAL_ONLY", "Telangana", "Inference", "N/A", "Generic labels != Telangana dosage guidance", "BLOCKED_PENDING_KB_AND_FARM_INPUT", "NOT_READY"],
    ["14. Pesticide recommendation", "Pest/disease ID, crop, IPM rules", "State pesticide kg/ha only", "None", "Approved pesticide & IPM", "0", "MISSING_KB", "Telangana", "Inference", "N/A", "Requires authoritative CIBRC/ICAR IPM KB", "BLOCKED_PENDING_KB", "NOT_READY"],
    ["15. Explainable recommendation outputs", "Feature attributions, KB rules, uncertainty", "Lineage & schemas ready", "N/A", "Structured explanation", "N/A", "ARCHITECTURE_READY", "Telangana", "Inference", "N/A", "Depends on upstream modules & KB", "DEFERRED_TO_PHASE_8_9", "NOT_READY"],
]
pd.DataFrame(readiness_rows, columns=[
    "Task", "Intended_Inputs", "Available_Inputs", "Conditional_Inputs", "Target_Definition",
    "Available_Target_Records", "Target_Verification", "Geographic_Scope", "Temporal_Scope",
    "Partition_Strategy", "Scientific_Limitations", "Modelling_Eligibility", "Deployment_Eligibility"
]).to_csv(os.path.join(REPORTS, "modelling_readiness_matrix_final.csv"), index=False)

# 2. Reproducibility Guide (updated with exact 09c/09d/09/09b/09e execution order)
with open(os.path.join(REPORTS, "phase_6_reproducibility_guide.md"), "w", encoding="utf-8") as f:
    f.write("""# KrishiWise — Phase 6 Reproducibility Guide

## Execution Order
1. `scripts/preprocessing/01_crop_production.py` (v1.1)
2. `scripts/preprocessing/02_weather_climate.py` (v1.1)
3. `scripts/preprocessing/03_soil_nutrients.py` (v1.1)
4. `scripts/preprocessing/04_market_prices.py` (v1.0)
5. `scripts/preprocessing/05_nss_survey.py` (v1.1)
6. `scripts/preprocessing/06_supplementary_experimental.py` (v1.1)
7. `scripts/integration/07_data_integration_features.py` (v1.1)
8. `scripts/integration/07b_yield_consistency_and_propagation.py`
9. `scripts/integration/07_reports_and_validation.py` (v1.1)
10. `scripts/splitting/08_analytical_datasets_and_splits.py` (v1.2)
11. `scripts/splitting/08_reports_and_validation.py` (v1.1)
12. `scripts/validation/09a_apply_part_a_reports.py`
13. `scripts/validation/09c_build_duckdb.py` (`--project-root <ROOT>`)
14. `scripts/validation/09d_rebuild_registries_and_plans.py` (authoritative writer of parameter/feature/Phase 7 plans)
15. `scripts/validation/09_final_validation.py` (v2.1 computed read-only validation)
16. `scripts/validation/09b_handover_deliverables.py` (v2.0 summary only; never overwrites 09d outputs)
17. `scripts/validation/09e_final_manifest.py` (generates `phase_6_final_manifest.csv` last, excluding itself)

## Environment
- Python 3.11.5 | `pandas 2.2.3` | `pyarrow 20.0.0` | `scikit-learn` | `duckdb 2.0.1` | `pypdf`
- Immutable raw manifest: `reports/phase5/raw_data_manifest.csv` (`92` raw files).
""")

# 3. Completion Report (summarizing authoritative 09d & 09_final_validation results without overwriting them)
impl_cnt = int((df_reg["Implementation_Status"] == "IMPLEMENTED_FEATURE").sum())
pres_cnt = int((df_reg["Implementation_Status"] == "PRESERVED_PHASE3_REQUIREMENT").sum())
pass_cnt = int((df_val["Status"] == "PASS").sum())
fail_cnt = int((df_val["Status"] == "FAIL").sum())
warn_cnt = int((df_val["Status"] == "WARNING").sum())
blk_cnt = int((df_val["Status"] == "BLOCKED").sum())

with open(os.path.join(REPORTS, "phase_6_completion_report.md"), "w", encoding="utf-8") as f:
    f.write(f"""# KrishiWise — Phase 6 Final Completion & Phase 7 Handover Report

1. **Original Raw Sources:** `92` files in `reports/phase5/raw_data_manifest.csv` (`92/92` verified, `0` mismatches).
2. **Active Processed & Analytical Parquets:** `90` Parquet artifacts inventoried with full schemas and lifecycle statuses (`phase6_dataset_inventory_final.csv`).
3. **Restricted Historical Yield Cohort (`B1`):** `4,734` `MASS_YIELD_UNIT_CONDITIONAL` observations (`1997–2011`: Train `3,341`, Val `466`, Test `927`); `4,236` excluded (`3,916` `INCONSISTENT_MEASUREMENT_SCALE`, `268` Cotton(lint), `52` Coconut). Matched conservative `>=2`-year lag candidate (`19` common predictors) preserved.
4. **Conditional `B2` Status:** `4,734` rows matched 1:1 with `B1`, strictly isolated as `CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED`.
5. **NSS Research Availability:** `2,098` loss observations (`958` HHs: `670` train / `144` val / `144` test, `0` HH overlap), inherited by `1,273` non-natural subset, `2,098` association transactions, and `2,116` partial cost groups (`0` unpartitioned, `184` paid-out & `1,827` imputed NaNs). `confirmed_human_error` retained all-`NULL`.
6. **Feature Registry & Parameter Availability (`09d` authoritative):** `{len(df_reg)}` feature entries (`{impl_cnt}` `IMPLEMENTED_FEATURE`, `{pres_cnt}` `PRESERVED_PHASE3_REQUIREMENT`) covering **109/109** original `Parameter_ID`s (`parameter_availability_final.csv`, `phase_7_parameter_gap_registry.csv`).
7. **DuckDB Analytical Database:** `krishiwise_analytical.duckdb` (`DuckDB v2.0.1`) validated read-only with `12` isolated views across `4` schemas.
8. **Validation Summary (`phase_6_validation_summary.csv`):** `{pass_cnt}` `PASS`, `{fail_cnt}` `FAIL`, `{warn_cnt}` `WARNING`, `{blk_cnt}` `BLOCKED`.
""")

print(f"09b v2.0 COMPLETE! (Authoritative 09d files untouched | Reg={len(df_reg)} | Val={pass_cnt} PASS/{fail_cnt} FAIL/{warn_cnt} WARN/{blk_cnt} BLOCKED)")
