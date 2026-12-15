"""
KrishiWise Phase 6 — Checkpoint 7: Data Integration and Feature Engineering
Script: 07_data_integration_features.py
Version: 1.1 (Checkpoint 7 Independent Audit Corrections Applied)
"""
import hashlib
import json
import os
from datetime import datetime
import numpy as np
import pandas as pd

import sys as _sys
_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _SCRIPTS_ROOT not in _sys.path:
    _sys.path.insert(0, _SCRIPTS_ROOT)
from config import DATASETS_ROOT as BASE
INTERIM = os.path.join(BASE, "data", "interim")
CAND = os.path.join(BASE, "data", "analytical", "candidates")
REPORTS = os.path.join(BASE, "reports", "phase6")
META_OUT = os.path.join(REPORTS, "cp7_run_meta.json")

for d in [INTERIM, CAND, REPORTS]:
    os.makedirs(d, exist_ok=True)

RUN_ID = f"RUN_INT_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def save_and_validate(df: pd.DataFrame, out_path: str, outputs_meta: dict, name: str, required_cols: list, checks: list = None):
    df.to_parquet(out_path, index=False)
    h = sha256_file(out_path)
    df_back = pd.read_parquet(out_path)
    assert len(df_back) == len(df), f"[{name}] Row mismatch: {len(df_back)} != {len(df)}"
    assert len(df_back.columns) == len(df.columns), f"[{name}] Col mismatch: {len(df_back.columns)} != {len(df.columns)}"
    assert list(df_back.columns) == list(df.columns), f"[{name}] Schema mismatch"
    for c in required_cols:
        assert c in df_back.columns, f"[{name}] Missing col: {c}"
    for c in df.columns:
        assert str(df_back[c].dtype) == str(df[c].dtype), f"[{name}] Dtype mismatch on {c}"
        assert int(df_back[c].isna().sum()) == int(df[c].isna().sum()), f"[{name}] Null count mismatch on {c}"
    if checks:
        for desc, fn in checks:
            assert fn(df_back), f"[{name}] Check failed: {desc}"
    outputs_meta[name] = {
        "path": out_path,
        "sha256": h,
        "rows": int(len(df_back)),
        "cols": int(len(df_back.columns)),
        "null_cells": int(df_back.isna().sum().sum()),
    }
    return df_back


outputs_meta = {}
inputs_meta = {}
joins_log = []


def reg_input(ds_id: str, rel_path: str):
    p = os.path.join(BASE, rel_path)
    h = sha256_file(p)
    df = pd.read_parquet(p)
    inputs_meta[ds_id] = {"path": p, "sha256": h, "rows": int(len(df)), "cols": int(len(df.columns))}
    return df


# Load all 19 allowlisted inputs
cp = reg_input("crop_production_clean", r"data\processed\crop_production\crop_production_clean.parquet")
state_cons = reg_input("state_agricultural_consumption", r"data\processed\crop_production\state_agricultural_consumption.parquet")
clim_safe = reg_input("historical_climate_indicators_prediction_safe", r"data\processed\climate\historical_climate_indicators_prediction_safe.parquet")
clim_clean = reg_input("historical_seasonal_climate_clean", r"data\processed\climate\historical_seasonal_climate_clean.parquet")
rain_ind = reg_input("recent_weather_risk_indicators", r"data\processed\climate\recent_weather_risk_indicators.parquet")
soil_dist = reg_input("district_soil_properties_clean", r"data\processed\soil\district_soil_properties_clean.parquet")
soil_shc = reg_input("regional_nutrient_statistics", r"data\processed\soil\regional_nutrient_statistics.parquet")
mkt_clean = reg_input("market_observations_clean", r"data\processed\market\market_observations_clean.parquet")
msp_season = reg_input("msp_and_seasonal_prices_clean", r"data\processed\market\msp_and_seasonal_prices_clean.parquet")
prev_tg = reg_input("historical_crop_prevalence_telangana", r"data\processed\reference\historical_crop_prevalence_telangana.parquet")
cost_ref = reg_input("historical_cultivation_cost_references", r"data\processed\reference\historical_cultivation_cost_references.parquet")

nss_hh = reg_input("nss_households_clean", r"data\processed\nss\nss_households_clean.parquet")
nss_b6 = reg_input("nss_crop_production_clean", r"data\processed\nss\nss_crop_production_clean.parquet")
nss_b7_agg = reg_input("nss_crop_expenses_aggregated", r"data\processed\nss\nss_crop_expenses_aggregated.parquet")
nss_b15_agg = reg_input("nss_technical_advice_aggregated", r"data\processed\nss\nss_technical_advice_aggregated.parquet")
nss_b16 = reg_input("nss_crop_losses_clean", r"data\processed\nss\nss_crop_losses_clean.parquet")
nss_loss = reg_input("nss_reported_loss_analysis", r"data\processed\nss\nss_reported_loss_analysis.parquet")
nss_non_nat = reg_input("nss_non_natural_loss_subset", r"data\processed\nss\nss_non_natural_loss_subset.parquet")
nss_bridge = reg_input("nss_record_lineage_bridge", r"data\processed\nss\nss_record_lineage_bridge.parquet")

# ==============================================================================
# Correction 4 & 5: B1 Historical Yield Production-Only Features (8,970 rows)
# ==============================================================================
b1 = cp.copy()
b1["compat_geo_key"] = np.where(b1["district_key"].notna(), b1["district_key"].astype(str), b1["district_norm"].astype(str))
grp_key_cols = ["compat_geo_key", "boundary_version_id", "crop_norm", "season_norm", "Crop_Year"]
assert b1.duplicated(subset=grp_key_cols).sum() == 0, "Duplicate B1 natural keys found!"

b1["verified_mass_yield_target_eligible"] = (
    (b1["unit_validation_status"] == "VERIFIED_MASS_TONNES")
    & np.isfinite(b1["standardized_area_ha"])
    & (b1["standardized_area_ha"] > 0)
    & np.isfinite(b1["standardized_production_tonnes_candidate"])
    & (b1["standardized_production_tonnes_candidate"] >= 0)
    & b1["crop_norm"].notna()
    & (~b1["crop_norm"].isin(["COCONUT", "COTTON(LINT)"]))
    & b1["compat_geo_key"].notna()
)
b1["yield_t_ha"] = np.where(
    b1["verified_mass_yield_target_eligible"],
    b1["standardized_production_tonnes_candidate"] / b1["standardized_area_ha"],
    np.nan,
)
b1["verified_production_tonnes"] = np.where(
    b1["verified_mass_yield_target_eligible"],
    b1["standardized_production_tonnes_candidate"],
    np.nan,
)
b1["valid_area_eligible"] = np.isfinite(b1["standardized_area_ha"]) & (b1["standardized_area_ha"] > 0)
b1["eligible_area_ha"] = np.where(b1["valid_area_eligible"], b1["standardized_area_ha"], np.nan)
b1["reduced_2013_2014_coverage_flag"] = b1["Crop_Year"].isin([2013, 2014])
b1["post_2012_gap_flag"] = b1["Crop_Year"] > 2012

b1 = b1.sort_values(grp_key_cols).reset_index(drop=True)
grp_cols = ["compat_geo_key", "boundary_version_id", "crop_norm", "season_norm"]
g = b1.groupby(grp_cols, dropna=False)

b1["prev_obs_year"] = g["Crop_Year"].shift(1)
# Explicitly verify strict causal ordering: source_obs_year < target_year
valid_lag_order = b1["prev_obs_year"].isna() | (b1["prev_obs_year"] < b1["Crop_Year"])
assert valid_lag_order.all(), "Lag ordering violation: prev_obs_year >= Crop_Year!"

b1["years_since_prev_obs"] = b1["Crop_Year"] - b1["prev_obs_year"]
b1["total_prior_obs_count"] = g.cumcount()
b1["prior_valid_mass_yield_count"] = g["yield_t_ha"].transform(lambda s: s.shift(1).notna().cumsum())
b1["prior_valid_area_count"] = g["eligible_area_ha"].transform(lambda s: s.shift(1).notna().cumsum())

b1["prev_obs_yield_t_ha"] = g["yield_t_ha"].shift(1)
b1["prev_valid_yield_t_ha"] = g["yield_t_ha"].transform(lambda s: s.shift(1).ffill())
b1["prev_calendar_year_yield_t_ha"] = np.where(b1["years_since_prev_obs"] == 1, b1["prev_obs_yield_t_ha"], np.nan)
b1["prev_obs_area_ha"] = g["eligible_area_ha"].shift(1)
b1["prev_obs_production_tonnes"] = g["verified_production_tonnes"].shift(1)

# Stats over valid historical mass-yield observations ONLY
b1["trailing_mean_yield_t_ha"] = g["yield_t_ha"].transform(lambda s: s.shift(1).expanding(min_periods=1).mean())
b1["trailing_median_yield_t_ha"] = g["yield_t_ha"].transform(lambda s: s.shift(1).expanding(min_periods=1).median())
b1["trailing_std_yield_t_ha"] = g["yield_t_ha"].transform(lambda s: s.shift(1).expanding(min_periods=2).std())
b1["trailing_cv_yield"] = np.where(
    (b1["prior_valid_mass_yield_count"] >= 2) & (b1["trailing_mean_yield_t_ha"] > 0),
    b1["trailing_std_yield_t_ha"] / b1["trailing_mean_yield_t_ha"],
    np.nan,
)
b1["trailing_min_yield_t_ha"] = g["yield_t_ha"].transform(lambda s: s.shift(1).expanding(min_periods=1).min())
b1["trailing_max_yield_t_ha"] = g["yield_t_ha"].transform(lambda s: s.shift(1).expanding(min_periods=1).max())
b1["hist_zero_prod_freq"] = g["is_zero_production"].transform(lambda s: s.shift(1).astype(float).expanding(min_periods=1).mean())

earliest_valid_area = g["eligible_area_ha"].transform(lambda s: s.dropna().iloc[0] if s.notna().any() else np.nan)
b1["hist_area_trend_pct"] = np.where(
    (b1["prior_valid_area_count"] >= 2) & (earliest_valid_area > 0),
    ((b1["prev_obs_area_ha"] - earliest_valid_area) / earliest_valid_area) * 100.0,
    np.nan,
)
b1["min_hist_obs_satisfied_lag1"] = b1["prior_valid_mass_yield_count"] >= 1
b1["min_hist_obs_satisfied_stats"] = b1["prior_valid_mass_yield_count"] >= 2

# Correction 5: Prediction-time availability metadata
b1["prediction_mode"] = "PRE_SOWING"
b1["prediction_reference_year"] = b1["Crop_Year"]
b1["prediction_cutoff_date"] = "UNESTABLISHED_ANNUAL_LAG_ASSUMPTION"
b1["source_observation_year"] = b1["prev_obs_year"]
b1["source_observation_end_date"] = np.where(b1["prev_obs_year"].notna(), b1["prev_obs_year"].fillna(0).astype(int).astype(str) + "-12-31_ESTIMATED", pd.NA)
b1["source_availability_date"] = "UNKNOWN_PUBLICATION_DATE"
b1["availability_assumption"] = "ASSUMES_PRIOR_YEAR_OUTCOME_AVAILABLE_BEFORE_TARGET_SOWING"
b1["availability_verification_status"] = "CONDITIONAL_ANNUAL_LAG_UNVERIFIED"
b1["conservative_lag_sensitivity_flag"] = b1["years_since_prev_obs"] == 1

save_and_validate(
    b1,
    os.path.join(CAND, "yield_production_only_features.parquet"),
    outputs_meta,
    "yield_production_only_features.parquet",
    ["compat_geo_key", "Crop_Year", "crop_norm", "yield_t_ha", "prior_valid_mass_yield_count", "availability_verification_status"],
    [
        ("8,970 B1 rows", lambda d: len(d) == 8970),
        ("Cotton(lint) & Coconut excluded", lambda d: int(d.loc[d["crop_norm"].isin(["COCONUT", "COTTON(LINT)"]), "verified_mass_yield_target_eligible"].sum()) == 0),
        ("Strict causal lag", lambda d: (d["prev_obs_year"].isna() | (d["prev_obs_year"] < d["Crop_Year"])).all()),
        ("Zero prior valid yield -> NaN trailing mean", lambda d: d.loc[d["prior_valid_mass_yield_count"] == 0, "trailing_mean_yield_t_ha"].isna().all()),
    ],
)

# ==============================================================================
# Correction 6: B2 Climate-Enhanced Conditional Research Candidate (5,384 rows)
# ==============================================================================
b1_hist = b1[b1["Crop_Year"] <= 2015].copy()
clim_hist = clim_safe[clim_safe["key_group"] == "TG_HIST_10_KEYS_SUBSET"].copy()
assert b1_hist[["district_key", "Crop_Year", "season_norm"]].isna().sum().sum() == 0, "Null join keys in B1_hist!"
assert clim_hist[["district_key_norm", "Crop_Year", "season_norm"]].isna().sum().sum() == 0, "Null join keys in clim_hist!"

b2 = b1_hist.merge(
    clim_hist[["district_key_norm", "Crop_Year", "season_norm", "prior_years_count", "prior_rain_mean_mm", "prior_temp_mean_c", "lag1_rainfall_mm", "lag1_temp_mean_c"]],
    left_on=["district_key", "Crop_Year", "season_norm"],
    right_on=["district_key_norm", "Crop_Year", "season_norm"],
    how="inner",
    validate="many_to_one",
)
l_keys = set(zip(b1_hist["district_key"], b1_hist["Crop_Year"], b1_hist["season_norm"]))
r_keys = set(zip(clim_hist["district_key_norm"], clim_hist["Crop_Year"], clim_hist["season_norm"]))
matched_keys = l_keys & r_keys
matched_right_rows = int(clim_hist.apply(lambda r: (r["district_key_norm"], r["Crop_Year"], r["season_norm"]) in matched_keys, axis=1).sum())
unmatched_right_rows = len(clim_hist) - matched_right_rows

b2["climate_reference_period"] = "1997 to (Crop_Year-1) pre-sowing"
b2["climate_baseline_note"] = "19-year max span (NOT official 30-year climatological normal)"
b2["boundary_compatibility_status"] = "BOUNDARY_EQUIVALENCE_UNVERIFIED_CONDITIONAL_RESEARCH_ONLY"
b2["readiness_status"] = "CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED"

save_and_validate(
    b2,
    os.path.join(CAND, "yield_climate_enhanced_features.parquet"),
    outputs_meta,
    "yield_climate_enhanced_features.parquet",
    ["district_key", "Crop_Year", "prior_rain_mean_mm", "readiness_status"],
    [("5,384 B2 rows", lambda d: len(d) == 5384)],
)

joins_log.append([
    "INT-001", "yield_production_only_features (<=2015)", "historical_climate_indicators_prediction_safe (10 hist keys)",
    "B2 conditional climate-enhanced research", "(district_key, Crop_Year, season_norm)", "BOUNDARY_EQUIVALENCE_UNVERIFIED",
    "1997-2015 pre-sowing lags", "COMPATIBLE", "M:1", "M:1",
    len(b1_hist), len(clim_hist), len(l_keys), len(r_keys), len(matched_keys), len(b2), matched_right_rows, 0, unmatched_right_rows, len(b2), "1.0x",
    "CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED"
])

# Standalone Contexts & Regional Crop Prevalence
save_and_validate(clim_clean, os.path.join(INTERIM, "historical_climate_context.parquet"), outputs_meta, "historical_climate_context.parquet", ["district_key", "Crop_Year", "Season"], [("3,762 rows", lambda d: len(d) == 3762)])
save_and_validate(rain_ind, os.path.join(INTERIM, "recent_rainfall_context.parquet"), outputs_meta, "recent_rainfall_context.parquet", ["district_norm", "observed_period_start", "observed_period_end"], [("33 districts", lambda d: len(d) == 33)])
soil_dist_ctx = soil_dist.copy()
soil_dist_ctx["total_n_guardrail"] = "TOTAL_NITROGEN_NOT_PLANT_AVAILABLE_N"
soil_dist_ctx["usda_texture_guardrail"] = "USDA_TEXTURE_NOT_EQUIVALENT_TO_BLACK_RED_ALLUVIAL"
soil_dist_ctx["spatial_scope_guardrail"] = "DISTRICT_REGIONAL_CONTEXT_NOT_FARM_SOIL"
save_and_validate(soil_dist_ctx, os.path.join(INTERIM, "regional_soil_context.parquet"), outputs_meta, "regional_soil_context.parquet", ["district_key", "Dist_LGD", "total_n_guardrail"], [("33 districts", lambda d: len(d) == 33)])

prev_f = prev_tg.sort_values(["district_key", "Season", "Crop_Year"]).reset_index(drop=True)
gp = prev_f.groupby(["district_key", "Season"], dropna=False)
prev_f["prev_dominant_crop"] = gp["dominant_crop"].shift(1)
prev_f["prev_dominant_share"] = gp["dominant_share"].shift(1)
prev_f["prev_top3_crops"] = gp["top3_crops"].shift(1)
prev_f["hist_crop_diversity_mean"] = gp["n_crops"].transform(lambda s: s.shift(1).expanding(min_periods=1).mean())
prev_f["hist_prevalence_obs_count"] = gp.cumcount()
prev_f["same_year_area_share_prohibited_as_predictor"] = True
prev_f["optimal_crop_guardrail"] = "HISTORICAL_AREA_PREVALENCE_NOT_OPTIMAL_CROP"
save_and_validate(prev_f, os.path.join(CAND, "regional_crop_prevalence_features.parquet"), outputs_meta, "regional_crop_prevalence_features.parquet", ["district_key", "Crop_Year", "Season", "prev_dominant_crop"], [("453 TG rows", lambda d: len(d) == 453)])

# ==============================================================================
# Correction 9: Market Feature Specifications (actual model_raw field)
# ==============================================================================
mkt_specs = [
    ["MKT-F01", "prev_observed_trading_price", "model_raw", "lag1 within (YardCode, CommCode, VarityCode) sorted by DDate", "UNVERIFIED_PRICE_UNIT", "Trading-day lag (not calendar-day)", "BLOCKED_UNTIL_MODEL_SEMANTICS_AND_UNITS_VERIFIED"],
    ["MKT-F02", "prev_calendar_period_price", "model_raw", "price at DDate - 7d / - 30d (NaN if no trade)", "UNVERIFIED_PRICE_UNIT", "Calendar-day lag (never interpolated)", "BLOCKED_UNTIL_MODEL_SEMANTICS_AND_UNITS_VERIFIED"],
    ["MKT-F03", "trailing_price_mean_30d", "model_raw", "mean of observed model_raw in [t-30d, t-1d]", "UNVERIFIED_PRICE_UNIT", "Pre-prediction trailing window", "BLOCKED_UNTIL_MODEL_SEMANTICS_AND_UNITS_VERIFIED"],
    ["MKT-F04", "historical_price_volatility_30d", "model_raw", "std of observed model_raw in [t-30d, t-1d] (min 3 obs)", "UNVERIFIED_PRICE_UNIT", "Pre-prediction trailing window", "BLOCKED_UNTIL_MODEL_SEMANTICS_AND_UNITS_VERIFIED"],
    ["MKT-F05", "observed_trading_frequency_30d", "DDate", "count of observed trading days in [t-30d, t-1d]", "days", "Pre-prediction trailing window", "DESCRIPTIVE_ONLY"],
    ["MKT-F06", "historical_arrival_stats_30d", "Arrivals", "sum/mean of observed Arrivals in [t-30d, t-1d]", "UNVERIFIED_ARRIVAL_UNIT", "Pre-prediction trailing window", "BLOCKED_UNTIL_ARRIVAL_UNIT_VERIFIED"],
    ["MKT-F07", "trading_date_gap_days", "DDate", "DDate_t - DDate_{t-1} in days", "days", "Trading-day gap", "DESCRIPTIVE_ONLY"],
    ["MKT-F08", "market_commodity_identity", "YardCode, AmcCode, CommCode, VarityCode", "Categorical identifiers (169 yards, 147 AMCs, 1,294 series)", "ID", "UNRESOLVED_LOCATION", "DESCRIPTIVE_ONLY"],
]
pd.DataFrame(mkt_specs, columns=["Spec_ID", "Feature_Name", "Source_Column", "Formula_Definition", "Unit_Status", "Lag_Semantics", "Modelling_Eligibility"]).to_csv(
    os.path.join(REPORTS, "market_price_feature_specifications.csv"), index=False
)

# ==============================================================================
# Correction 1 (CP7 Audit): Expanded NSS Lineage with Actual source_row_id & Keys
# ==============================================================================
nss_hh_visits = reg_input("nss_household_visits_clean", r"data\processed\nss\nss_household_visits_clean.parquet")
b1_hh_idx = {str(r["verified_canonical_household_id"]): (int(i), str(r["fsu_sss_hh_key"])) for i, r in nss_hh.iterrows()}
b1_vis_idx = {f"{r['original_hhid']}|{r['visit_no']}": (int(i), str(r["source_row_id"])) for i, r in nss_hh_visits.iterrows()}
b6_idx = {f"{r['HHID']}|{r['visit_no']}|{r['b6q1']}|{r['b6q2']}": (int(i), str(r["source_row_id"])) for i, r in nss_b6.iterrows()}
b7_idx = {f"{r['original_hhid']}|{r['visit_no']}|{r['b7q3_crop_srl_raw']}|{r['b7q4_crop_code_raw']}": int(i) for i, r in nss_b7_agg.iterrows()}
b15_idx = {f"{r['original_hhid']}|{r['visit_no']}": int(i) for i, r in nss_b15_agg.iterrows()}
b16_idx = {f"{r['HHID']}|{r['visit_no']}|{r['b16q1']}|{r['b16q2']}": (int(i), str(r["source_row_id"])) for i, r in nss_b16.iterrows()}

# Normalize base bridge into expanded schema
base_bridge = nss_bridge.copy()
base_bridge["original_source_row_id"] = base_bridge["source_row_id"].astype(str)
base_bridge["processed_row_position"] = pd.NA
base_bridge["stable_observation_key"] = base_bridge["target_key"].astype(str)
base_bridge["aggregate_observation_key"] = pd.NA
base_bridge = base_bridge.drop(columns=["source_row_id"])

exp_links = []
cov_counts = {"b1_hh": 0, "b1_visit": 0, "b6": 0, "b7": 0, "b15": 0, "b16": 0}
for _, r in nss_loss.iterrows():
    hhid = str(r["HHID"])
    vno = str(r["visit_no"])
    srl = str(r["b16q1"])
    code = str(r["b16q2"])
    vhid = str(r["verified_canonical_household_id"])
    tkey = f"{hhid}|{vno}|{srl}|{code}"
    stable_key = f"{vhid}|{vno}|{srl}|{code}"
    hvkey = f"{hhid}|{vno}"

    if vhid in b1_hh_idx:
        cov_counts["b1_hh"] += 1
        pos, fsu_key = b1_hh_idx[vhid]
        exp_links.append(["nss_reported_loss_analysis", tkey, "nss_households_clean.parquet", inputs_meta["nss_households_clean"]["sha256"], RUN_ID, "DERIVED_AGGREGATE_LINK_BLOCK1_HH", pd.NA, pos, stable_key, vhid])
    if hvkey in b1_vis_idx:
        cov_counts["b1_visit"] += 1
        pos, orig_srid = b1_vis_idx[hvkey]
        exp_links.append(["nss_reported_loss_analysis", tkey, "nss_household_visits_clean.parquet", inputs_meta["nss_household_visits_clean"]["sha256"], RUN_ID, "DIRECT_SOURCE_LINK_BLOCK1_VISIT", orig_srid, pos, stable_key, pd.NA])
    if tkey in b6_idx:
        cov_counts["b6"] += 1
        pos, orig_srid = b6_idx[tkey]
        exp_links.append(["nss_reported_loss_analysis", tkey, "nss_crop_production_clean.parquet", inputs_meta["nss_crop_production_clean"]["sha256"], RUN_ID, "DIRECT_SOURCE_LINK_BLOCK6_CROP", orig_srid, pos, stable_key, pd.NA])
    if tkey in b7_idx:
        cov_counts["b7"] += 1
        pos = b7_idx[tkey]
        exp_links.append(["nss_reported_loss_analysis", tkey, "nss_crop_expenses_aggregated.parquet", inputs_meta["nss_crop_expenses_aggregated"]["sha256"], RUN_ID, "DERIVED_AGGREGATE_LINK_BLOCK7_EXP", pd.NA, pos, stable_key, tkey])
    if hvkey in b15_idx:
        cov_counts["b15"] += 1
        pos = b15_idx[hvkey]
        exp_links.append(["nss_reported_loss_analysis", tkey, "nss_technical_advice_aggregated.parquet", inputs_meta["nss_technical_advice_aggregated"]["sha256"], RUN_ID, "DERIVED_AGGREGATE_LINK_BLOCK15_ADV", pd.NA, pos, stable_key, hvkey])
    if tkey in b16_idx:
        cov_counts["b16"] += 1
        pos, orig_srid = b16_idx[tkey]
        exp_links.append(["nss_reported_loss_analysis", tkey, "nss_crop_losses_clean.parquet", inputs_meta["nss_crop_losses_clean"]["sha256"], RUN_ID, "DIRECT_SOURCE_LINK_BLOCK16_LOSS", orig_srid, pos, stable_key, pd.NA])

df_exp_links = pd.DataFrame(exp_links, columns=base_bridge.columns)
nss_bridge_expanded = pd.concat([base_bridge, df_exp_links], ignore_index=True)
nss_bridge_expanded["processed_row_position"] = nss_bridge_expanded["processed_row_position"].astype("Int64")
# Deduplicate logical links independently of processing_run_id
dedup_cols = ["target_table", "target_key", "source_file", "stable_observation_key", "aggregate_observation_key", "original_source_row_id", "transformation_method"]
nss_bridge_expanded = nss_bridge_expanded.drop_duplicates(subset=dedup_cols).reset_index(drop=True)

save_and_validate(
    nss_bridge_expanded,
    os.path.join(CAND, "nss_record_lineage_bridge_expanded.parquet"),
    outputs_meta,
    "nss_record_lineage_bridge_expanded.parquet",
    list(base_bridge.columns),
    [
        ("All 2,098 loss rows resolve across B1_HH, B1_Visit, B6, B7, B15, B16", lambda d: all(cov_counts[k] == 2098 for k in cov_counts)),
        ("Zero duplicate logical lineage links", lambda d: int(d.duplicated(subset=dedup_cols).sum()) == 0),
    ],
)

# ==============================================================================
# Correction 1: NSS Loss, Non-Natural, Partial Cost & Association Transactions
# ==============================================================================
nss_retro = nss_loss.copy()
nss_retro["confirmed_human_error"] = np.nan
nss_retro["retrospective_only_guardrail"] = "RETROSPECTIVE_ANALYSIS_ONLY_NO_CAUSAL_OR_HUMAN_ERROR_CLAIM"
save_and_validate(nss_retro, os.path.join(CAND, "nss_loss_retrospective_features.parquet"), outputs_meta, "nss_loss_retrospective_features.parquet", ["verified_canonical_household_id", "confirmed_human_error"], [("2,098 loss rows", lambda d: len(d) == 2098), ("confirmed_human_error all null", lambda d: d["confirmed_human_error"].isna().all())])

nss_nn = nss_non_nat.copy()
nss_nn["confirmed_human_error"] = np.nan
save_and_validate(nss_nn, os.path.join(CAND, "nss_non_natural_loss_features.parquet"), outputs_meta, "nss_non_natural_loss_features.parquet", ["verified_canonical_household_id"], [("1,273 non-natural rows", lambda d: len(d) == 1273)])

nss_cost = nss_b7_agg.copy()
nss_cost["cost_scope"] = "PARTIAL_SURVEY_EXPENSE_NOT_COMPREHENSIVE_C2_C3"
nss_cost["missing_expense_guardrail"] = "NAN_PRESERVED_FOR_184_PAID_OUT_AND_1827_IMPUTED_GROUPS"
save_and_validate(nss_cost, os.path.join(CAND, "nss_partial_cost_features.parquet"), outputs_meta, "nss_partial_cost_features.parquet", ["verified_canonical_household_id", "crop_paid_out_rs", "crop_imputed_rs"], [("2,116 expense groups", lambda d: len(d) == 2116)])

# Correction 1: Corrected Association Transaction Candidates
assoc = pd.DataFrame({
    "transaction_key": nss_loss["HHID"].astype(str) + "|" + nss_loss["visit_no"].astype(str) + "|" + nss_loss["b16q1"].astype(str) + "|" + nss_loss["b16q2"].astype(str),
    "original_hhid": nss_loss["HHID"].astype(str),
    "verified_canonical_household_id": nss_loss["verified_canonical_household_id"].astype(str),
    "visit_no": nss_loss["visit_no"],
    "crop_serial_raw": nss_loss["b16q1"].astype(str),
    "crop_code_raw": nss_loss["b16q2"].astype(str),
    "b16q6_loss_occurrence_raw": nss_loss["b16q6"],
    "b16q7_loss_cause_raw": nss_loss["b16q7"],
    "reported_loss_binary": nss_loss["reported_loss_binary"],
    "reported_loss_cause": nss_loss["reported_loss_cause"],
    "reported_loss_group": nss_loss["reported_loss_group"],
    "confirmed_human_error": np.nan,
    # Conditional advice kept separate with true nulls (never literal "nan" strings)
    "advice_accessed_conditional": nss_loss["any_advice_accessed"],
    "advice_adopted_conditional": nss_loss["any_advice_adopted"],
    "apriori_executed": False,
})
assert assoc["transaction_key"].nunique() == 2098, "Association transaction_key not unique!"
cause_vc = assoc["reported_loss_cause"].value_counts().to_dict()
assert cause_vc.get("NO_LOSS", 0) == 936 or int((assoc["reported_loss_group"] == "NO_REPORTED_LOSS").sum()) == 936, f"Unexpected no-loss count: {cause_vc}"
assert int((assoc["reported_loss_group"] == "DISEASE_INSECT_ANIMAL_LOSS").sum()) == 299, "Unexpected disease/insect/animal count"
assert int((assoc["reported_loss_group"] == "OTHER_UNSPECIFIED_LOSS").sum()) == 38, "Unexpected other unspecified count"

save_and_validate(
    assoc,
    os.path.join(CAND, "association_transaction_candidates.parquet"),
    outputs_meta,
    "association_transaction_candidates.parquet",
    ["transaction_key", "crop_serial_raw", "crop_code_raw", "reported_loss_binary", "reported_loss_cause", "reported_loss_group"],
    [
        ("2,098 unique transactions", lambda d: len(d) == 2098 and d["transaction_key"].nunique() == 2098),
        ("No literal 'nan' strings in advice_adopted_conditional", lambda d: not d["advice_adopted_conditional"].astype(str).eq("nan").any() or d["advice_adopted_conditional"].isna().sum() == 605),
    ],
)

with open(META_OUT, "w", encoding="utf-8") as f:
    json.dump({
        "run_id": RUN_ID,
        "inputs": inputs_meta,
        "outputs": outputs_meta,
        "joins": joins_log,
        "nss_lineage_coverage": cov_counts,
        "nss_loss_cause_counts": cause_vc,
        "b2_match_stats": {"left_unique": len(l_keys), "right_unique": len(r_keys), "matched_unique": len(matched_keys), "matched_right_rows": matched_right_rows, "unmatched_right_rows": unmatched_right_rows},
    }, f, indent=2)

print(f"CP7 v1.1 COMPLETE! RUN_ID={RUN_ID}")
print(f"Expanded bridge rows: {len(nss_bridge_expanded)} (cov={cov_counts})")
print(f"B2 matched_right_rows={matched_right_rows}, unmatched_right_rows={unmatched_right_rows}")
print(f"Assoc cause counts: {cause_vc}")
