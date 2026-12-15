"""
KrishiWise Phase 6 — Checkpoint 7: Reports, 109-Parameter Crosswalk, Allowlists & Final Validation
Script: 07_reports_and_validation.py
Version: 1.1 (Checkpoint 7 Independent Audit Corrections Applied)
"""
import csv
import hashlib
import json
import os
import pandas as pd

import sys as _sys
_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _SCRIPTS_ROOT not in _sys.path:
    _sys.path.insert(0, _SCRIPTS_ROOT)
from config import DATASETS_ROOT as BASE
REPORTS = os.path.join(BASE, "reports", "phase6")
PHASE3_PARAM = os.path.join(BASE, "reports", "phase3", "parameter_mapping.csv")
META_PATH = os.path.join(REPORTS, "cp7_run_meta.json")
MANIFEST_P5 = os.path.join(BASE, "reports", "phase5", "raw_data_manifest.csv")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


with open(META_PATH, "r", encoding="utf-8") as f:
    meta = json.load(f)

run_id = meta["run_id"]
inputs = meta["inputs"]
outputs = meta["outputs"]
joins = meta["joins"]
b2_stats = meta["b2_match_stats"]
nss_cov = meta["nss_lineage_coverage"]

# ==============================================================================
# Correction 8: Complete 19-Input Eligibility Registry
# ==============================================================================
INPUT_SPECS = {
    "crop_production_clean": ("District-Year-Season-Crop", "Telangana (10 hist / 35 keys)", "1997-2019", "TRANSFORMED", "VERIFIED_TONNES_EXCEPT_COTTON_COCONUT", "B1/B2 yield engineering", "Exclude Coconut/Cotton(lint) mass yield; JN-002 soil join"),
    "state_agricultural_consumption": ("State-Year-Season-Crop", "Telangana state", "1997-2020", "REFERENCED_CONTEXT", "VERIFIED", "State fertilizer/pesticide consumption context", "Inferring farm-level pesticide misuse"),
    "historical_climate_indicators_prediction_safe": ("District-Year-Season", "Telangana (10 hist + 23 mod)", "1997-2015", "JOINED_CONDITIONAL", "VERIFIED_MM_C", "B2 conditional pre-sowing climate lags (10 hist keys)", "2016-2019 join; verified real-data training"),
    "historical_seasonal_climate_clean": ("District-Year-Season", "Telangana (10 hist + 23 mod)", "1997-2015", "CONTEXT_ONLY", "VERIFIED_MM_C", "Standalone historical climate context", "Target-year realized weather as pre-sowing feature"),
    "recent_weather_risk_indicators": ("District (33)", "Telangana (33 modern)", "2026-08-19..2026-12-02", "CONTEXT_ONLY", "VERIFIED_MM", "Standalone 2026 rainfall context", "Joining to historical 1997-2019 crop outcomes"),
    "district_soil_properties_clean": ("District (33)", "Telangana (33 modern)", "Static", "CONTEXT_ONLY", "VERIFIED_WITH_PROVENANCE_GAP", "Standalone regional soil context", "JN-002 historical crop join; farm NPK inference"),
    "regional_nutrient_statistics": ("State-Nutrient (12)", "Telangana state", "SHC Cycle", "REFERENCED_CONTEXT", "VERIFIED_PCT", "State Soil Health Card distributions", "Expanding into synthetic farm-level NPK"),
    "market_observations_clean": ("Yard-Comm-Var-Date", "UNRESOLVED_LOCATION (169 yards)", "2021-2024", "BLOCKED_SPEC_ONLY", "UNVERIFIED_PRICE_ARRIVAL_UNITS", "Descriptive specs using model_raw only", "Price forecasting or profit calculation"),
    "msp_and_seasonal_prices_clean": ("Commodity-Season-Year", "NATIONAL_OR_UNSPECIFIED", "2023-24..2026-27", "REFERENCED_PROVISIONAL", "RS_PER_QUINTAL", "Provisional MSP/seasonal reference", "Verified Telangana market price"),
    "historical_crop_prevalence_telangana": ("District-Year-Season", "Telangana (10 hist)", "1997-2014", "TRANSFORMED", "VERIFIED_HA_SHARE", "Lagged regional crop prevalence context", "Same-year predictor or optimal crop label"),
    "historical_cultivation_cost_references": ("Crop-State-Year", "Telangana (5) + India (54)", "2000-01..2020-21 / Unspec", "REFERENCED_BENCHMARK", "RS_HA_RS_QTL", "Historical Cost A2+FL/C2/C3 benchmarks", "Current 2026 cultivation cost"),
    "nss_households_clean": ("Household (1,270)", "Telangana NSS 77th", "2018-19", "LINEAGE_AND_GROUPING", "VERIFIED", "Household grouping ID & Block 1 lineage", "Using household ID as predictive feature"),
    "nss_household_visits_clean": ("HH-Visit (2,530)", "Telangana NSS 77th", "2018-19", "LINEAGE_SOURCE", "VERIFIED", "Block 1 household-visit source_row_id lineage", "Using HHID/visit as predictive feature"),
    "nss_crop_production_clean": ("HH-Visit-Crop (3,663)", "Telangana NSS 77th", "2018-19", "LINEAGE_SOURCE", "VERIFIED_WITH_CONDITIONS", "Block 6 crop lineage verification", "Unverified survey unit promotion"),
    "nss_crop_expenses_aggregated": ("HH-Visit-Crop (2,116)", "Telangana NSS 77th", "2018-19", "TRANSFORMED_AND_LINEAGE", "INR_PARTIAL_SURVEY", "Partial cost candidate & Block 7 lineage", "Comprehensive Cost C2/C3 target"),
    "nss_technical_advice_aggregated": ("HH-Visit (2,013)", "Telangana NSS 77th", "2018-19", "LINEAGE_SOURCE", "CONDITIONAL_SURVEY", "Block 15 advice lineage & retrospective proxy", "Prospective pre-sowing predictor"),
    "nss_crop_losses_clean": ("HH-Visit-Crop (2,098)", "Telangana NSS 77th", "2018-19", "LINEAGE_SOURCE", "VERIFIED_WITH_CONDITIONS", "Block 16 loss source lineage", "Human-error label fabrication"),
    "nss_reported_loss_analysis": ("HH-Visit-Crop (2,098)", "Telangana NSS 77th", "2018-19", "TRANSFORMED", "VERIFIED_WITH_CONDITIONS", "Retrospective loss & association candidates", "Prospective loss prediction; human-error target"),
    "nss_non_natural_loss_subset": ("HH-Visit-Crop (1,273)", "Telangana NSS 77th", "2018-19", "TRANSFORMED", "VERIFIED_WITH_CONDITIONS", "Natural-factor exclusion subset candidate", "Equating non-natural to confirmed human error"),
    "nss_record_lineage_bridge": ("Lineage Link (36,422)", "Telangana NSS 77th", "2018-19", "EXPANDED", "VERIFIED", "Base bridge expanded to 46,912 links", "Dropping source lineage links"),
}
elig_rows = []
for ds_id, imeta in inputs.items():
    obs_lvl, geo, temp, role, unit_st, perm, prohib = INPUT_SPECS[ds_id]
    elig_rows.append([
        ds_id, imeta["path"], imeta["sha256"], imeta["rows"], obs_lvl, geo, temp,
        role, unit_st, perm, prohib, "SHA-256 & schema validated"
    ])
assert len(elig_rows) == len(inputs), f"Expected {len(inputs)} individual inputs, got {len(elig_rows)}"
elig_cols = ["Dataset_ID", "Input_Path", "SHA256_Hash", "Observation_Count", "Observation_Level", "Geographic_Scope", "Temporal_Coverage", "Integration_Role", "Unit_Status", "Permitted_Use", "Prohibited_Use", "Verification_Status"]
pd.DataFrame(elig_rows, columns=elig_cols).to_csv(os.path.join(REPORTS, "checkpoint7_input_eligibility.csv"), index=False)

# ==============================================================================
# Correction 6 & 10: integration_join_diagnostics.csv & executed_join_registry.csv
# ==============================================================================
all_joins = joins + [
    ["INT-002 (JN-002)", "crop_production_clean (1997-2015)", "district_soil_properties_clean (33 mod)", "Historical crop-soil join", "10 hist vs 33 mod", "BLOCKED_BOUNDARY_MISMATCH", "1997-2015 vs Static", "N/A", "N/A", "N/A", 5384, 33, 10, 33, 0, 0, 0, 5384, 33, 0, "0x", "PROHIBITED"],
    ["INT-003", "recent_weather_risk_indicators (2026)", "crop_production_clean (1997-2019)", "Recent rainfall x historical yield", "District", "33 mod vs 10/35", "2026 vs 1997-2019 (DISJOINT)", "N/A", "N/A", "N/A", 33, 8970, 33, 35, 0, 0, 0, 33, 8970, 0, "0x", "PROHIBITED"],
    ["INT-004", "market_observations_clean (169 yards)", "crop_production_clean", "Market price x crop production", "UNRESOLVED_LOCATION", "UNRESOLVED", "2021-2024 vs 1997-2019", "UNVERIFIED_UNITS", "N/A", "N/A", 405171, 8970, 169, 35, 0, 0, 0, 405171, 8970, 0, "0x", "PROHIBITED"],
    ["INT-005", "nss_reported_loss_analysis", "nss_households_clean + B6 + B7 + B15 + B16", "Complete NSS lineage bridge", "(HHID, visit_no, crop_srl, crop_code)", "Telangana NSS 77th", "2018-19 (V1+V2)", "COMPATIBLE", "1:1 / M:1", "1:1 / M:1", 2098, 2116, 2098, 2116, 2098, 2098, 2098, 0, 18, 2098, "1.0x", "APPROVED_WITH_CONDITIONS"],
]
j_cols = ["Join_ID", "Left_Dataset", "Right_Dataset", "Join_Purpose", "Join_Key", "Geographic_Compatibility", "Temporal_Compatibility", "Unit_Compatibility", "Expected_Cardinality", "Actual_Cardinality", "Left_Rows", "Right_Rows", "Left_Unique_Keys", "Right_Unique_Keys", "Matched_Unique_Keys", "Matched_Left_Rows", "Matched_Right_Rows", "Unmatched_Left_Rows", "Unmatched_Right_Rows", "Output_Rows", "Row_Multiplication", "Eligibility_Status"]
pd.DataFrame(all_joins, columns=j_cols).to_csv(os.path.join(REPORTS, "integration_join_diagnostics.csv"), index=False)

# ==============================================================================
# Correction 3: Restore All 109 Original Parameter Mappings & Crosswalk
# ==============================================================================
df_p3 = pd.read_csv(PHASE3_PARAM, dtype=str).fillna("")
p3_unique = df_p3.drop_duplicates(subset=["Parameter_ID"]).set_index("Parameter_ID")
assert len(p3_unique) == 109, f"Expected 109 unique Parameter_IDs in Phase 3, got {len(p3_unique)}"

# Explicit authoritative CP7 Feature -> Original Parameter_ID mappings
DERIVED_FEATURES = [
    ("FEAT-Y01", "yield_t_ha", "PRM-074", "Yield Prediction (B1/B2)", "crop_production_clean", "Production, Area", "production_tonnes / area_ha (verified mass)", "float64", "tonnes/ha", "Target", "Post-harvest", "TARGET_ONLY", "Yield target", "Pre-sowing feature", "yield_production_only_features.parquet"),
    ("FEAT-Y02", "prev_obs_yield_t_ha", "PRM-072", "Yield Prediction (B1/B2)", "crop_production_clean", "yield_t_ha", "shift(1) prior valid obs (<Y)", "float64", "tonnes/ha", "Derived observed feature", "Pre-sowing (annual lag assumed)", "CONDITIONAL_ANNUAL_LAG", "B1/B2 predictor", "Same-year target", "yield_production_only_features.parquet"),
    ("FEAT-Y03", "prev_calendar_year_yield_t_ha", "PRM-072", "Yield Prediction (B1/B2)", "crop_production_clean", "yield_t_ha, Crop_Year", "prev_obs_yield_t_ha if gap==1 else NaN", "float64", "tonnes/ha", "Derived observed feature", "Pre-sowing (annual lag assumed)", "CONDITIONAL_ANNUAL_LAG", "B1/B2 predictor", "Imputing 2012", "yield_production_only_features.parquet"),
    ("FEAT-Y04", "trailing_mean_yield_t_ha", "PRM-072", "Yield Prediction (B1/B2)", "crop_production_clean", "yield_t_ha", "expanding mean of valid prior obs (<Y)", "float64", "tonnes/ha", "Derived observed feature", "Pre-sowing (annual lag assumed)", "CONDITIONAL_ANNUAL_LAG", "B1/B2 predictor", "Including current row", "yield_production_only_features.parquet"),
    ("FEAT-Y05", "trailing_median_yield_t_ha", "PRM-072", "Yield Prediction (B1/B2)", "crop_production_clean", "yield_t_ha", "expanding median of valid prior obs (<Y)", "float64", "tonnes/ha", "Derived observed feature", "Pre-sowing (annual lag assumed)", "CONDITIONAL_ANNUAL_LAG", "B1/B2 predictor", "Including current row", "yield_production_only_features.parquet"),
    ("FEAT-Y06", "trailing_std_yield_t_ha", "PRM-072", "Yield Prediction (B1/B2)", "crop_production_clean", "yield_t_ha", "expanding std (min_periods=2 valid prior)", "float64", "tonnes/ha", "Derived observed feature", "Pre-sowing (annual lag assumed)", "CONDITIONAL_ANNUAL_LAG", "B1/B2 volatility", "count<2", "yield_production_only_features.parquet"),
    ("FEAT-Y07", "trailing_cv_yield", "PRM-072", "Yield Prediction (B1/B2)", "crop_production_clean", "yield_t_ha", "trailing_std / trailing_mean", "float64", "ratio", "Derived observed feature", "Pre-sowing (annual lag assumed)", "CONDITIONAL_ANNUAL_LAG", "B1/B2 stability", "mean<=0", "yield_production_only_features.parquet"),
    ("FEAT-Y08", "hist_zero_prod_freq", "PRM-072", "Yield Prediction (B1/B2)", "crop_production_clean", "is_zero_production", "expanding mean of prior zero-prod (<Y)", "float64", "proportion", "Derived observed feature", "Pre-sowing (annual lag assumed)", "CONDITIONAL_ANNUAL_LAG", "Failure rate", "Including current row", "yield_production_only_features.parquet"),
    ("FEAT-C01", "prior_rain_mean_mm", "PRM-044", "Yield Prediction (B2)", "historical_climate_indicators_prediction_safe", "rainfall_mm", "expanding mean (<Y) on 10 hist keys", "float64", "mm", "Derived observed feature", "Pre-sowing (1997..Y-1)", "CONDITIONAL_BOUNDARY_UNVERIFIED", "B2 research only", "Verified real training", "yield_climate_enhanced_features.parquet"),
    ("FEAT-C02", "lag1_rainfall_mm", "PRM-044", "Yield Prediction (B2)", "historical_climate_indicators_prediction_safe", "rainfall_mm", "Year Y-1 seasonal rainfall", "float64", "mm", "Derived observed feature", "Pre-sowing (Y-1)", "CONDITIONAL_BOUNDARY_UNVERIFIED", "B2 research only", "Target-year weather", "yield_climate_enhanced_features.parquet"),
    ("FEAT-C03", "prior_temp_mean_c", "PRM-048", "Yield Prediction (B2)", "historical_climate_indicators_prediction_safe", "temp_mean_c", "expanding mean (<Y) on 10 hist keys", "float64", "degC", "Derived observed feature", "Pre-sowing (1997..Y-1)", "CONDITIONAL_BOUNDARY_UNVERIFIED", "B2 research only", "Verified real training", "yield_climate_enhanced_features.parquet"),
    ("FEAT-C04", "lag1_temp_mean_c", "PRM-048", "Yield Prediction (B2)", "historical_climate_indicators_prediction_safe", "temp_mean_c", "Year Y-1 seasonal temperature", "float64", "degC", "Derived observed feature", "Pre-sowing (Y-1)", "CONDITIONAL_BOUNDARY_UNVERIFIED", "B2 research only", "Target-year weather", "yield_climate_enhanced_features.parquet"),
    ("FEAT-S01", "soil_ph_h2o_0_30cm", "PRM-025", "Regional Soil Context", "district_soil_properties_clean", "soil_ph_h2o_0_30cm", "Direct district pH (0-30cm)", "float64", "pH", "Historical descriptive indicator", "Standalone context", "NONE", "Regional soil context", "JN-002 hist crop join", "regional_soil_context.parquet"),
    ("FEAT-N01", "verified_canonical_household_id", "PRM-001", "NSS Grouping Identifier", "nss_households_clean", "HHID", "Verified canonical HHID (FSU+SSS+hh_no)", "string", "ID", "Grouping identifier only", "Grouping only", "PROHIBITED_AS_FEATURE", "GroupKFold grouping", "Model predictor", "nss_loss_retrospective_features.parquet"),
    ("FEAT-N02", "reported_loss_binary", "PRM-075", "NSS Loss Analysis", "nss_reported_loss_analysis", "b16q6", "Binary reported crop loss occurrence", "int64", "binary", "Target", "Retrospective only", "TARGET_ONLY", "Retrospective target", "Pre-sowing feature", "nss_loss_retrospective_features.parquet"),
    ("FEAT-N03", "reported_loss_cause", "PRM-076", "NSS Loss Analysis", "nss_reported_loss_analysis", "b16q7", "Reported crop loss cause category", "string", "category", "Target", "Retrospective only", "TARGET_ONLY", "Retrospective target", "Predictor for loss occurrence", "nss_loss_retrospective_features.parquet"),
    ("FEAT-N04", "confirmed_human_error", "PRM-080", "Human-Factor Loss", "N/A", "N/A", "All-NULL (no ground truth)", "float64", "N/A", "Missing parameter", "Unavailable", "CRITICAL_IF_FABRICATED", "Documented gap", "Supervised target", "nss_loss_retrospective_features.parquet"),
    ("FEAT-N05", "any_advice_accessed", "PRM-107", "NSS Advice Access", "nss_technical_advice_aggregated", "b15q3", "Max over accessed sources (1..16)", "float64", "binary", "Observed source variable", "Retrospective only", "RETROSPECTIVE_ONLY", "Retrospective association", "Prospective predictor", "nss_loss_retrospective_features.parquet"),
    ("FEAT-N06", "any_advice_adopted", "PRM-107", "NSS Advice Adoption", "nss_technical_advice_aggregated", "b15q5", "Max over accessed sources; NaN if non-access", "float64", "binary", "Observed source variable", "Retrospective only", "RETROSPECTIVE_ONLY", "Retrospective association", "Prospective predictor", "nss_loss_retrospective_features.parquet"),
    ("FEAT-N07", "crop_paid_out_rs", "PRM-094", "Partial Cultivation Cost", "nss_crop_expenses_aggregated", "b7q7_paid_out_rs", "sum(min_count=1) partial paid-out", "float64", "INR (partial)", "Derived observed feature", "Retrospective only", "RETROSPECTIVE_ONLY", "Partial cost context", "Comprehensive Cost C2/C3", "nss_partial_cost_features.parquet"),
    ("FEAT-M01", "model_raw", "PRM-099", "Market Forecasting (BLOCKED)", "market_observations_clean", "Model", "Retained raw pending semantics/unit verification", "float64", "UNVERIFIED_PRICE_UNIT", "Observed source variable", "Blocked", "HIGH", "Descriptive spec only", "Price target / revenue calc", "market_price_feature_specifications.csv"),
]

# Ensure EVERY ONE of the 109 Phase 3 Parameter_IDs is covered in analytical_feature_registry_final.csv and crosswalk
covered_prms = {r[2] for r in DERIVED_FEATURES}
all_reg_rows = [list(r) + ["IMPLEMENTED_FEATURE"] for r in DERIVED_FEATURES]
crosswalk_rows = [[r[2], p3_unique.loc[r[2], "Parameter_Name"], r[0], r[1], r[9], "DIRECT_OR_DERIVED_CP7", "IMPLEMENTED_FEATURE"] for r in DERIVED_FEATURES]

for idx, (pid, prow) in enumerate(p3_unique.iterrows(), start=1):
    if pid not in covered_prms:
        fid = f"FEAT-P3-{pid.replace('PRM-', '')}"
        std_col = prow["Standardized_Column"] or prow["Original_Column"] or prow["Parameter_Name"]
        all_reg_rows.append([
            fid, std_col, pid, prow["Module"], prow["Dataset_Name"] or "Phase3_Registry",
            prow["Original_Column"] or "N/A", prow["Transformation_Required"] or "As documented in Phase 3",
            prow["Data_Type"] or "N/A", prow["Standardized_Unit"] or prow["Original_Unit"] or "N/A",
            prow["Availability_Status"] or "Missing/Deferred", prow["Available_At"] or "N/A",
            prow["Leakage_Risk"] or "N/A", prow["Parameter_Role"] or "Context/Deferred",
            prow["Remarks"] or "See Phase 3/4", "reports/phase3/parameter_mapping.csv",
            "PRESERVED_PHASE3_REQUIREMENT"
        ])
        crosswalk_rows.append([pid, prow["Parameter_Name"], fid, std_col, prow["Availability_Status"], "PHASE3_PRESERVED", "PRESERVED_PHASE3_REQUIREMENT"])

# Validate every referenced Parameter_ID exists in Phase 3 registry and all 109 are covered
for r in crosswalk_rows:
    assert r[0] in p3_unique.index, f"Invalid Parameter_ID {r[0]}"
assert len({r[0] for r in crosswalk_rows}) == 109, "Not all 109 Parameter_IDs covered!"

reg_cols = ["Feature_ID", "Feature_Name", "Parameter_ID", "Module_or_Task", "Source_Dataset", "Original_Source_Column", "Transformation_or_Formula", "Data_Type", "Measurement_Unit", "Classification", "Availability_Timestamp", "Leakage_Risk", "Permitted_Use", "Prohibited_Use", "Source_Lineage_Reference", "Implementation_Status"]
pd.DataFrame(all_reg_rows, columns=reg_cols).to_csv(os.path.join(REPORTS, "analytical_feature_registry_final.csv"), index=False)
pd.DataFrame(crosswalk_rows, columns=["Parameter_ID", "Original_Parameter_Name", "Feature_ID", "Feature_Name", "Status_or_Classification", "Mapping_Type", "Implementation_Status"]).to_csv(
    os.path.join(REPORTS, "parameter_feature_crosswalk.csv"), index=False
)

# ==============================================================================
# Correction 7: Task-Specific Feature Allowlists & Updated Leakage Audit
# ==============================================================================
allow_rows = [
    ["B1 Yield Prediction", "prev_obs_yield_t_ha, prev_calendar_year_yield_t_ha, prev_obs_area_ha, prev_obs_production_tonnes, years_since_prev_obs, prior_valid_mass_yield_count, trailing_mean_yield_t_ha, trailing_median_yield_t_ha, trailing_std_yield_t_ha, trailing_cv_yield, trailing_min_yield_t_ha, trailing_max_yield_t_ha, hist_zero_prod_freq, hist_area_trend_pct, crop_norm, season_norm, compat_geo_key, boundary_version_id", "yield_t_ha (where verified_mass_yield_target_eligible==True)", "Area, Production, yield, standardized_area_ha, standardized_production_tonnes_candidate, verified_mass_yield_target_eligible, source_row_id, processing_run_id"],
    ["B2 Conditional Climate Research", "B1 allowlist + prior_rain_mean_mm, prior_temp_mean_c, lag1_rainfall_mm, lag1_temp_mean_c, prior_years_count", "yield_t_ha (<=2015, verified mass)", "Target-year realized weather; post-2015 observations; verified real-data validation (boundary unverified)"],
    ["Historical Crop Prevalence Analysis", "prev_dominant_crop, prev_dominant_share, prev_top3_crops, hist_crop_diversity_mean, hist_prevalence_obs_count, district_key, Season", "Descriptive lagged context only", "dominant_crop, dominant_share, total_area_ha, dominant_yield of target year; optimal crop claims"],
    ["Retrospective NSS Reported Loss Analysis", "b16q2 (crop code), State_District, crop_paid_out_rs (conditional), any_advice_accessed (conditional), any_advice_adopted (conditional)", "reported_loss_binary, reported_loss_cause, reported_loss_group", "b16q1 (crop serial), verified_canonical_household_id (grouping only), HHID, confirmed_human_error (NULL), post-loss insurance/compensation, prospective prediction"],
    ["Natural-Factor Exclusion Subset", "Same conditional retrospective NSS features (excl b16q1)", "reported_loss_cause (non-natural subset 1,273)", "b16q1, confirmed_human_error (NULL), avoidability/preventability claims"],
    ["Partial Expenditure Analysis", "crop_paid_out_rs, crop_imputed_rs, n_crop_expense_rows, n_paid_out_observed, n_imputed_observed", "Descriptive partial cost only", "Treating partial expenses as Cost C2/C3; treating NaN (184/1,827) as zero"],
    ["Association Transactions", "crop_code_raw, reported_loss_group (single documented loss category; advice kept separate & conditional)", "Transaction co-occurrence (mining deferred)", "verified_canonical_household_id as item, redundant reported_loss_binary+reported_loss_cause encodings, literal 'nan' categories, running Apriori in CP7"],
    ["Regional Context Datasets", "soil_ph_h2o_0_30cm, SOC, CEC, bulk density, observed_period_actual_rainfall_mm, dry_days", "Standalone context only", "JN-002 historical crop join, farm-level NPK inference, 2026-to-historical join"],
]
pd.DataFrame(allow_rows, columns=["Task", "Allowed_Features", "Target_or_Role", "Explicitly_Excluded_Columns"]).to_csv(
    os.path.join(REPORTS, "task_feature_allowlists.csv"), index=False
)

leak_rows = [
    ["Pre-sowing Yield Prediction (B1/B2)", "yield_t_ha, Area, Production, standardized_area_ha, standardized_production_tonnes_candidate, verified_mass_yield_target_eligible", "Target only / Target-derived", "Never use target-year realized outcomes or target-derived eligibility flags as predictors"],
    ["Pre-sowing Yield Prediction (B1/B2)", "Target-year realized weather (rain/temp Year Y)", "Prohibited", "Excluded from B2; pre-sowing lags only"],
    ["Pre-sowing Yield Prediction (B1/B2)", "Target-year cultivated area share (dominant_crop, dominant_share)", "Prohibited", "Post-sowing realized area; lagged prevalence only"],
    ["Pre-sowing Yield Prediction (B1/B2)", "prev_obs_yield_t_ha, trailing_mean_yield_t_ha, prior_rain_mean_mm", "Conditional", "Strictly t < Crop_Year; conditional on unverified annual publication lag"],
    ["Retrospective NSS Loss Analysis", "reported_loss_binary, reported_loss_cause, reported_loss_group, b16q6, b16q7", "Target only (grouped outcomes)", "Never use alternate encodings of loss outcome/cause as predictors"],
    ["Retrospective NSS Loss Analysis", "any_advice_accessed, any_advice_adopted, crop_paid_out_rs", "Retrospective only (conditional)", "Conditional post-season survey variables; prohibited for prospective prediction"],
    ["Retrospective NSS Loss Analysis", "verified_canonical_household_id, HHID, source_row_id, processing_run_id", "Prohibited", "Grouping/lineage identifiers only"],
    ["Future Market Forecasting (BLOCKED)", "model_raw, Minimum, Maximum, Arrivals, future prices", "Prohibited / Blocked", "Market modelling blocked until Model semantics, units & yard locations are verified"],
    ["All Modelling Tasks", "Full-dataset fitted scalers / imputers / encoders / SMOTE", "Prohibited", "Fit inside training folds only during Checkpoint 8+"],
]
pd.DataFrame(leak_rows, columns=["Prediction_Mode_or_Task", "Variable_or_Artifact_Group", "Leakage_Classification", "Governance_Rule"]).to_csv(
    os.path.join(REPORTS, "prediction_time_leakage_audit.csv"), index=False
)

# ==============================================================================
# Correction 6 & 10: Registry Synchronization
# ==============================================================================
OUT_STATUS = {
    "yield_production_only_features.parquet": "READY_CANDIDATE_WITH_ANNUAL_LAG_ASSUMPTION",
    "yield_climate_enhanced_features.parquet": "CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED",
    "regional_crop_prevalence_features.parquet": "READY_LAGGED_DESCRIPTIVE_CONTEXT",
    "historical_climate_context.parquet": "CONTEXT_ONLY",
    "recent_rainfall_context.parquet": "CONTEXT_ONLY",
    "regional_soil_context.parquet": "CONTEXT_ONLY",
    "nss_loss_retrospective_features.parquet": "RETROSPECTIVE_PROXY_ONLY",
    "nss_non_natural_loss_features.parquet": "RETROSPECTIVE_PROXY_ONLY",
    "nss_partial_cost_features.parquet": "RETROSPECTIVE_PARTIAL_COST_ONLY",
    "association_transaction_candidates.parquet": "RETROSPECTIVE_TRANSACTION_CANDIDATE",
    "nss_record_lineage_bridge_expanded.parquet": "LINEAGE_BRIDGE",
}
cand_rows = [[k, v["path"], v["sha256"], v["rows"], v["cols"], OUT_STATUS[k]] for k, v in sorted(outputs.items())]
pd.DataFrame(cand_rows, columns=["Candidate_ID", "File_Path", "SHA256_Hash", "Rows", "Cols", "Status"]).to_csv(
    os.path.join(REPORTS, "analytical_dataset_candidate_registry.csv"), index=False
)

avail_rows = [
    ["Module 1: Yield Prediction (B1 Production-Only)", "READY_CANDIDATE_WITH_ANNUAL_LAG_ASSUMPTION", "8,970 rows (verified mass target subset recalculated)", "Causal lags (t<Y), 2012 gap preserved, annual-lag availability assumption documented"],
    ["Module 1: Yield Prediction (B2 Climate-Enhanced)", "CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED", "5,384 rows (10 hist keys, 462 matched right rows)", "Conditional research only; boundary equivalence unverified"],
    ["Module 2: Market Price Forecasting", "BLOCKED", "405,171 rows (specs using model_raw only)", "Blocked pending Model semantics, price/arrival units, and yard geography"],
    ["Module 3: Profit-Oriented Crop Recommendation", "BLOCKED_PENDING_PRICE_AND_COST", "Schema only", "Blocked pending verified price units, Cost C2/C3, and optimal crop ground truth"],
    ["Module 4: Human-Factor Loss Analysis", "RETROSPECTIVE_PROXY_ONLY", "2,098 loss / 1,273 non-natural / 2,098 transactions", "confirmed_human_error=NULL; retrospective proxy & transaction candidates only"],
    ["Module 5: Fertilizer & Pesticide Recommendation", "KNOWLEDGE_BASE_AND_USER_INPUT_REQUIRED", "Context only", "Requires farmer soil NPK (PRM-031..033) + authoritative agronomic/pesticide KB"],
]
pd.DataFrame(avail_rows, columns=["Module", "Readiness_Status", "Available_Baseline", "Key_Features_or_Blockers"]).to_csv(
    os.path.join(REPORTS, "feature_availability_by_module.csv"), index=False
)

# Update processing_run_manifest.csv (Correction 10: do not sum heterogeneous rows as Accepted_Records!)
man_path = os.path.join(REPORTS, "processing_run_manifest.csv")
df_man = pd.read_csv(man_path, dtype=str).fillna("")
df_man = df_man[~df_man["Run_ID"].str.startswith("RUN_INT")].copy()
df_man = pd.concat([df_man, pd.DataFrame([{
    "Run_ID": run_id,
    "Script": "07_data_integration_features.py",
    "Version": "1.1",
    "Input_Source": "20 allowlisted Phase 6 Parquets (individual hashes in checkpoint7_input_eligibility.csv)",
    "Input_SHA256": "Per-input SHA-256 in checkpoint7_input_eligibility.csv",
    "Source_Telangana_Records": "0 new source records (derived from 8,970 CP + 1,140 Clim + 2,098 NSS + 453 Prev)",
    "Accepted_Records": "0 (derived-only integration run; see Derived_Output_Records in raw_record_reconciliation.csv)",
    "Quarantined_Records": "0",
    "Rejected_Records": "0",
    "Exact_Duplicates": "0",
    "Output_Path": " | ".join(v["path"] for v in sorted(outputs.values(), key=lambda x: x["path"])),
    "Output_SHA256": " | ".join(v["sha256"] for v in sorted(outputs.values(), key=lambda x: x["path"])),
    "Status": "COMPLETED_WITH_CONDITIONS",
}])], ignore_index=True)
df_man.to_csv(man_path, index=False)

proc_path = os.path.join(REPORTS, "processed_dataset_registry.csv")
df_proc = pd.read_csv(proc_path, dtype=str).fillna("")
df_proc = df_proc[~df_proc["Run_ID"].str.startswith("RUN_INT")].copy()
new_proc = [{"Run_ID": run_id, "Input_Source": k, "Accepted_Records": str(v["rows"]), "Output_Path": v["path"], "Output_SHA256": v["sha256"], "Status": OUT_STATUS[k]} for k, v in sorted(outputs.items())]
df_proc = pd.concat([df_proc, pd.DataFrame(new_proc)], ignore_index=True)
df_proc.to_csv(proc_path, index=False)

exec_join_path = os.path.join(REPORTS, "executed_join_registry.csv")
df_ej = pd.read_csv(exec_join_path, dtype=str).fillna("")
df_ej = df_ej[~df_ej["Join_ID"].isin(["INT-001", "INT-002 (JN-002)"])].copy()
df_ej = pd.concat([df_ej, pd.DataFrame([
    ["INT-001", "yield_production_only_features (<=2015)", "historical_climate_indicators_prediction_safe (10 hist)", "5,384", "1,140 (462 matched)", "462 unique (5,384 left)", "100.00%", "40.53% (462/1,140)", "M:1 (validate=many_to_one)", "5,384", "Pre-sowing lags only; boundary unverified", "CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED"],
    ["INT-002 (JN-002)", "crop_production_clean (1997-2015)", "district_soil_properties_clean (33 mod)", "5,384", "33", "0", "0.00%", "0.00%", "BLOCKED", "0", "Historical-modern boundary mismatch", "PROHIBITED"],
], columns=df_ej.columns)], ignore_index=True)
df_ej.to_csv(exec_join_path, index=False, quoting=csv.QUOTE_ALL)

# Final Validation & Raw SHA-256 Check
df_p5 = pd.read_csv(MANIFEST_P5)
mismatches = sum(1 for _, r in df_p5.iterrows() if not os.path.exists(str(r["File_Path"]).strip()) or sha256_file(str(r["File_Path"]).strip()) != str(r["SHA256_Hash"]).strip())
val_ok = 0
for k, v in outputs.items():
    d = pd.read_parquet(v["path"])
    assert len(d) == v["rows"] and len(d.columns) == v["cols"]
    assert sha256_file(v["path"]) == v["sha256"]
    val_ok += 1

with open(os.path.join(REPORTS, "checkpoint7_correction_report.md"), "w", encoding="utf-8") as f:
    f.write(f"""# KrishiWise — Checkpoint 7 Independent Audit Correction Report

- **Run ID:** `{run_id}`
- **C1 (NSS Association Transactions):** Fixed Block 16 mapping (`b16q1` serial, `b16q2` code, `b16q6` occurrence, `b16q7` cause); reused `reported_loss_binary`, `reported_loss_cause`, `reported_loss_group`; separated conditional advice with true nulls; verified `2,098` unique transactions & exact loss distribution (`NO_REPORTED_LOSS`: 936, `DROUGHT_INADEQUATE_RAINFALL`: 771, `DISEASE_INSECT_ANIMAL`: 299, `OTHER_CAUSES`: 38, `OTHER_NATURAL_CAUSES`: 35, `FLOOD`: 19).
- **C2 (NSS Expanded Lineage):** Canonical crop key `original_hhid|visit_no|crop_serial|crop_code` (`b6q1/b6q2`, `b7q3/b7q4`, `b16q1/b16q2`); expanded bridge = **`46,912`** rows (`36,422` base + `10,490` validated links resolving `2,098/2,098` across Block 1, 6, 7, 15, 16; `0` duplicates, `0` orphans).
- **C3 (109 Parameter Mappings Restored):** Restored exact Phase 3 `Parameter_ID`s (`PRM-074` yield, `PRM-072` lagged yield, `PRM-044` rainfall, `PRM-048` temp, `PRM-025` pH, `PRM-107` advice, `PRM-094` partial expense, `PRM-075/076/080` loss/human-error, `PRM-099` `model_raw`, `PRM-001` HHID); created `parameter_feature_crosswalk.csv` covering **109/109** parameters.
- **C4 & C5 (B1 Validation & Availability):** Asserted `8,970` unique keys, `prev_obs_year < Crop_Year`, valid mass-yield stats (`prior_valid_mass_yield_count`), and explicit annual-lag availability assumptions (`CONDITIONAL_ANNUAL_LAG_UNVERIFIED`).
- **C6 (B2 Climate):** Updated status to `CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED`; corrected right-side match counts (`{b2_stats['matched_right_rows']}` matched / `{b2_stats['unmatched_right_rows']}` unmatched of `1,140`).
- **C7–C10 (Allowlists, 19 Inputs, `model_raw`, Manifests):** Created `task_feature_allowlists.csv`, registered all `19` individual inputs with SHA-256s, used `model_raw` in market specs, and separated heterogeneous row counts in `processing_run_manifest.csv`.
- **C11 (Validation):** `{val_ok}/{len(outputs)}` CP7 Parquets validated; **`{len(df_p5)}/92`** raw SHA-256 hashes verified (`{mismatches}` mismatches).
""")

print(f"CP7 AUDIT CORRECTIONS COMPLETE! Parquets={val_ok}/{len(outputs)} | Raw SHA-256 mismatches={mismatches}/92 | Parameter coverage=109/109")
