"""
KrishiWise Phase 6 — Checkpoint 8: Analytical Dataset Construction and Data Splitting
Script: 08_analytical_datasets_and_splits.py
Version: 1.1 (Checkpoint 8 Independent Audit Corrections Applied)
"""
import hashlib
import json
import os
from datetime import datetime
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit, StratifiedShuffleSplit

import sys as _sys
_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _SCRIPTS_ROOT not in _sys.path:
    _sys.path.insert(0, _SCRIPTS_ROOT)
from config import DATASETS_ROOT as BASE
CAND = os.path.join(BASE, "data", "analytical", "candidates")
FINAL_DIR = os.path.join(BASE, "data", "analytical", "final")
SPLIT_REAL = os.path.join(BASE, "data", "splits", "real")
SPLIT_COND = os.path.join(BASE, "data", "splits", "conditional")
SPLIT_EXP = os.path.join(BASE, "data", "splits", "experimental")
SPLIT_MAN = os.path.join(BASE, "data", "splits", "manifests")
EXP_PROC = os.path.join(BASE, "data", "processed", "experimental")
REPORTS = os.path.join(BASE, "reports", "phase6")
META_OUT = os.path.join(REPORTS, "cp8_run_meta.json")

for d in [FINAL_DIR, SPLIT_REAL, SPLIT_COND, SPLIT_EXP, SPLIT_MAN, REPORTS]:
    os.makedirs(d, exist_ok=True)

RUN_ID = f"RUN_SPLIT_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
SEED = 42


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
    assert len(df_back) == len(df), f"[{name}] Row mismatch"
    assert len(df_back.columns) == len(df.columns), f"[{name}] Col mismatch"
    assert list(df_back.columns) == list(df.columns), f"[{name}] Schema mismatch"
    for c in required_cols:
        assert c in df_back.columns, f"[{name}] Missing col: {c}"
    if checks:
        for desc, fn in checks:
            assert fn(df_back), f"[{name}] Failed: {desc}"
    outputs_meta[name] = {"path": out_path, "sha256": h, "rows": int(len(df_back)), "cols": int(len(df_back.columns))}
    return df_back


outputs_meta = {}
manifest_parts = []


def add_manifest(df, ds_id, obs_col, grp_col, part_col, strategy, ref_period, elig_val, seed_val, src_sha):
    ref_vals = df[ref_period].astype(str) if ref_period in df.columns else str(ref_period)
    sub = pd.DataFrame({
        "Dataset_ID": ds_id,
        "Observation_ID": df[obs_col].astype(str),
        "Group_ID": df[grp_col].astype(str) if grp_col else "N/A",
        "Partition": df[part_col].astype(str),
        "Split_Strategy": strategy,
        "Reference_Period": ref_vals,
        "Target_Eligibility": elig_val,
        "Random_Seed": str(seed_val),
        "Source_Dataset_SHA256": src_sha,
        "Partition_Version": "v1.2",
        "Processing_Run_ID": RUN_ID,
    })
    manifest_parts.append(sub)


# ==============================================================================
# 1. B1 Restricted Historical Yield (1997-2011) & Chronological Split (C1.5-1.6)
# ==============================================================================
b1_path = os.path.join(CAND, "yield_production_only_features.parquet")
b1_src_sha = sha256_file(b1_path)
b1_raw = pd.read_parquet(b1_path)
b1_raw["obs_id"] = (
    b1_raw["compat_geo_key"].astype(str) + "|" + b1_raw["boundary_version_id"].astype(str)
    + "|" + b1_raw["crop_norm"].astype(str) + "|" + b1_raw["season_norm"].astype(str) + "|" + b1_raw["Crop_Year"].astype(str)
)
assert b1_raw["obs_id"].nunique() == len(b1_raw)

b1_elig_mask = b1_raw["yield_eligibility_status"] == "MASS_YIELD_UNIT_CONDITIONAL"
b1_excl = b1_raw[~b1_elig_mask].copy()
b1_excl["exclusion_reason"] = b1_excl["yield_eligibility_status"]
save_and_validate(b1_excl, os.path.join(FINAL_DIR, "yield_b1_excluded_targets.parquet"), outputs_meta, "yield_b1_excluded_targets.parquet", ["obs_id", "exclusion_reason"], [("4,236 excluded rows", lambda d: len(d) == 4236)])

B1_FEATURES = [
    "crop_norm", "season_norm", "compat_geo_key", "boundary_version_id",
    "prev_obs_yield_t_ha", "prev_calendar_year_yield_t_ha", "prev_obs_area_ha", "prev_obs_production_tonnes",
    "years_since_prev_obs", "total_prior_obs_count", "prior_valid_mass_yield_count", "prior_valid_area_count",
    "trailing_mean_yield_t_ha", "trailing_median_yield_t_ha", "trailing_std_yield_t_ha", "trailing_cv_yield",
    "trailing_min_yield_t_ha", "trailing_max_yield_t_ha", "hist_zero_prod_freq", "hist_area_trend_pct",
    "min_hist_obs_satisfied_lag1", "min_hist_obs_satisfied_stats",
]
B1_META = ["obs_id", "Crop_Year", "district_norm", "source_row_id", "availability_verification_status", "conservative_lag_sensitivity_flag"]
B1_TARGET = ["yield_t_ha"]

b1_ana = b1_raw.loc[b1_elig_mask, B1_META + B1_FEATURES + B1_TARGET].copy()
# Restricted 1997-2011 chronological split: 1997-2006 Train, 2007-2008 Val, 2009-2011 Test
b1_ana["partition"] = np.where(
    b1_ana["Crop_Year"] <= 2006, "train",
    np.where(b1_ana["Crop_Year"] <= 2008, "validation", "test")
)
save_and_validate(b1_ana, os.path.join(FINAL_DIR, "yield_b1_analytical.parquet"), outputs_meta, "yield_b1_analytical.parquet", ["obs_id", "yield_t_ha", "partition"], [("4,734 verified mass rows", lambda d: len(d) == 4734)])
for part in ["train", "validation", "test"]:
    save_and_validate(b1_ana[b1_ana["partition"] == part].copy(), os.path.join(SPLIT_REAL, f"yield_b1_{part}.parquet"), outputs_meta, f"yield_b1_{part}.parquet", ["obs_id", "yield_t_ha"])
add_manifest(b1_ana, "yield_b1_analytical", "obs_id", "compat_geo_key", "partition", "CHRONOLOGICAL_RESTRICTED_1997_2006_2007_2008_2009_2011", "Crop_Year", "MASS_YIELD_UNIT_CONDITIONAL", "N/A", b1_src_sha)

# ==============================================================================
# 2. Full Conservative >=2-Year Lag Sensitivity Candidate (Correction 3)
# ==============================================================================
b1_cons_src = b1_raw.loc[b1_elig_mask].sort_values(["compat_geo_key", "boundary_version_id", "crop_norm", "season_norm", "Crop_Year"]).reset_index(drop=True)
cons_rows = []
for _, grp_df in b1_cons_src.groupby(["compat_geo_key", "boundary_version_id", "crop_norm", "season_norm"], dropna=False):
    yrs = grp_df["Crop_Year"].to_numpy()
    ylds = grp_df["yield_t_ha"].to_numpy()
    areas = grp_df["eligible_area_ha"].to_numpy()
    prods = grp_df["verified_production_tonnes"].to_numpy()
    zeros = grp_df["is_zero_production"].to_numpy().astype(float)
    for i in range(len(grp_df)):
        m2 = yrs <= (yrs[i] - 2)
        vy = ylds[m2 & np.isfinite(ylds)]
        va = areas[m2 & np.isfinite(areas)]
        vp = prods[m2 & np.isfinite(prods)]
        vz = zeros[m2]
        prev_yr2 = int(yrs[m2][-1]) if m2.any() else np.nan
        mean_y = float(np.mean(vy)) if len(vy) >= 1 else np.nan
        std_y = float(np.std(vy, ddof=1)) if len(vy) >= 2 else np.nan
        cons_rows.append({
            "obs_id": grp_df["obs_id"].iloc[i],
            "Crop_Year": int(yrs[i]),
            "crop_norm": grp_df["crop_norm"].iloc[i],
            "season_norm": grp_df["season_norm"].iloc[i],
            "compat_geo_key": grp_df["compat_geo_key"].iloc[i],
            "boundary_version_id": grp_df["boundary_version_id"].iloc[i],
            "cons2_prev_obs_year": prev_yr2,
            "cons2_years_since_prev_obs": (int(yrs[i]) - prev_yr2) if pd.notna(prev_yr2) else np.nan,
            "cons2_prior_valid_yield_count": int(len(vy)),
            "cons2_prior_valid_area_count": int(len(va)),
            "cons2_prev_valid_yield_t_ha": float(vy[-1]) if len(vy) >= 1 else np.nan,
            "cons2_prev_valid_area_ha": float(va[-1]) if len(va) >= 1 else np.nan,
            "cons2_prev_verified_prod_tonnes": float(vp[-1]) if len(vp) >= 1 else np.nan,
            "cons2_trailing_mean_yield_t_ha": mean_y,
            "cons2_trailing_median_yield_t_ha": float(np.median(vy)) if len(vy) >= 1 else np.nan,
            "cons2_trailing_std_yield_t_ha": std_y,
            "cons2_trailing_cv_yield": (std_y / mean_y) if (len(vy) >= 2 and mean_y > 0) else np.nan,
            "cons2_trailing_min_yield_t_ha": float(np.min(vy)) if len(vy) >= 1 else np.nan,
            "cons2_trailing_max_yield_t_ha": float(np.max(vy)) if len(vy) >= 1 else np.nan,
            "cons2_hist_zero_prod_freq": float(np.mean(vz)) if len(vz) >= 1 else np.nan,
            "cons2_hist_area_trend_pct": (((va[-1] - va[0]) / va[0]) * 100.0) if (len(va) >= 2 and va[0] > 0) else np.nan,
            "availability_assumption": "SENSITIVITY_LAG_GE_2_YEARS_NOT_PROOF_OF_PUBLICATION",
            "yield_t_ha": float(ylds[i]),
            "partition": "train" if yrs[i] <= 2006 else ("validation" if yrs[i] <= 2008 else "test"),
        })
df_b1_cons = pd.DataFrame(cons_rows)
save_and_validate(df_b1_cons, os.path.join(FINAL_DIR, "yield_b1_conservative_lag_candidate.parquet"), outputs_meta, "yield_b1_conservative_lag_candidate.parquet", ["obs_id", "cons2_prior_valid_yield_count", "yield_t_ha"], [("Matches B1 4,734 rows", lambda d: len(d) == len(b1_ana))])
add_manifest(df_b1_cons, "yield_b1_conservative_lag_candidate", "obs_id", "compat_geo_key", "partition", "CHRONOLOGICAL_RESTRICTED_CONSERVATIVE_2YR_LAG", "Crop_Year", "MASS_YIELD_UNIT_CONDITIONAL", "N/A", b1_src_sha)

# ==============================================================================
# 3. B2 Conditional Climate Research Dataset (Matched 1997-2011, Correction 2)
# ==============================================================================
b2_path = os.path.join(CAND, "yield_climate_enhanced_features.parquet")
b2_src_sha = sha256_file(b2_path)
b2_raw = pd.read_parquet(b2_path)
b2_raw["obs_id"] = (
    b2_raw["compat_geo_key"].astype(str) + "|" + b2_raw["boundary_version_id"].astype(str)
    + "|" + b2_raw["crop_norm"].astype(str) + "|" + b2_raw["season_norm"].astype(str) + "|" + b2_raw["Crop_Year"].astype(str)
)
b2_elig = b2_raw[b2_raw["yield_eligibility_status"] == "MASS_YIELD_UNIT_CONDITIONAL"].copy()
B2_FEATURES = B1_FEATURES + ["prior_years_count", "prior_rain_mean_mm", "prior_temp_mean_c", "lag1_rainfall_mm", "lag1_temp_mean_c"]
b2_ana = b2_elig[B1_META + B2_FEATURES + B1_TARGET].copy()
b2_ana["partition"] = np.where(b2_ana["Crop_Year"] <= 2006, "train", np.where(b2_ana["Crop_Year"] <= 2008, "validation", "test"))
b2_ana["readiness_status"] = "CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED"

# Assert exact 1:1 obs_id match with B1 analytical cohort!
assert set(b2_ana["obs_id"]) == set(b1_ana["obs_id"]), "B2 obs_id set does not match B1!"
save_and_validate(b2_ana, os.path.join(SPLIT_COND, "yield_b2_conditional_analytical.parquet"), outputs_meta, "yield_b2_conditional_analytical.parquet", ["obs_id", "prior_rain_mean_mm", "readiness_status"])
for part in ["train", "validation", "test"]:
    save_and_validate(b2_ana[b2_ana["partition"] == part].copy(), os.path.join(SPLIT_COND, f"yield_b2_conditional_{part}.parquet"), outputs_meta, f"yield_b2_conditional_{part}.parquet", ["obs_id", "partition"])
add_manifest(b2_ana, "yield_b2_conditional_analytical", "obs_id", "compat_geo_key", "partition", "CHRONOLOGICAL_MATCHED_TO_B1_1997_2011", "Crop_Year", "CONDITIONAL_BOUNDARY_UNVERIFIED", "N/A", b2_src_sha)

# Matched B1/B2 Comparison Manifest
b1_b2_match = b1_ana[["obs_id", "Crop_Year", "partition"]].merge(b2_ana[["obs_id", "readiness_status"]], on="obs_id", how="inner", validate="one_to_one")
b1_b2_match.to_csv(os.path.join(REPORTS, "b1_b2_matched_comparison_manifest.csv"), index=False)

# ==============================================================================
# 4. NSS Reported Loss & Derived Subsets (Corrections 4, 5, 7)
# ==============================================================================
nss_path = os.path.join(CAND, "nss_loss_retrospective_features.parquet")
nss_src_sha = sha256_file(nss_path)
nss_raw = pd.read_parquet(nss_path)
nss_raw["obs_id"] = nss_raw["verified_canonical_household_id"].astype(str) + "|" + nss_raw["visit_no"].astype(str) + "|" + nss_raw["b16q1"].astype(str) + "|" + nss_raw["b16q2"].astype(str)
nss_raw["survey_reference_period"] = np.where(nss_raw["visit_no"].astype(str) == "1", "July-December 2018 (NSS 77th Visit 1, Collection 2019)", "January-June 2019 (NSS 77th Visit 2, Collection 2019)")

hh_strat = nss_raw.groupby("verified_canonical_household_id")["reported_loss_group"].agg(lambda s: s.value_counts().index[0]).reset_index()
sss1 = StratifiedShuffleSplit(n_splits=1, test_size=0.30, random_state=SEED)
tr_idx, tmp_idx = next(sss1.split(hh_strat, hh_strat["reported_loss_group"]))
hh_train = set(hh_strat.iloc[tr_idx]["verified_canonical_household_id"])
hh_tmp = hh_strat.iloc[tmp_idx].reset_index(drop=True)
sss2 = StratifiedShuffleSplit(n_splits=1, test_size=0.50, random_state=SEED)
va_idx, te_idx = next(sss2.split(hh_tmp, hh_tmp["reported_loss_group"]))
hh_val = set(hh_tmp.iloc[va_idx]["verified_canonical_household_id"])
hh_test = set(hh_tmp.iloc[te_idx]["verified_canonical_household_id"])

hh_part_map = {h: "train" for h in hh_train}
hh_part_map.update({h: "validation" for h in hh_val})
hh_part_map.update({h: "test" for h in hh_test})

pd.DataFrame([
    {"verified_canonical_household_id": h, "partition": p, "split_strategy": "STRATIFIED_HOUSEHOLD_GROUPED_70_15_15", "random_seed": SEED, "reference_period": "2018-19 (NSS 77th)", "source_sha256": nss_src_sha, "processing_run_id": RUN_ID}
    for h, p in sorted(hh_part_map.items())
]).to_csv(os.path.join(SPLIT_MAN, "nss_household_partition_manifest.csv"), index=False)

nss_raw["partition"] = nss_raw["verified_canonical_household_id"].map(hh_part_map)
# Correction 5: Explicit predictor/target/metadata separation
NSS_KEEP_COLS = [
    "obs_id", "verified_canonical_household_id", "visit_no", "survey_reference_period", "partition",
    "b16q2", "State_District",  # Verified predictors (excluding b16q1 crop serial & HHID)
    "crop_paid_out_rs", "any_advice_accessed", "any_advice_adopted",  # Conditional predictors
    "reported_loss_binary", "reported_loss_cause", "reported_loss_group", "confirmed_human_error",  # Targets (separate!)
]
nss_clean_out = nss_raw[NSS_KEEP_COLS].copy()
save_and_validate(nss_clean_out, os.path.join(FINAL_DIR, "nss_reported_loss_analytical.parquet"), outputs_meta, "nss_reported_loss_analytical.parquet", ["obs_id", "partition", "confirmed_human_error"])
for part in ["train", "validation", "test"]:
    save_and_validate(nss_clean_out[nss_clean_out["partition"] == part].copy(), os.path.join(SPLIT_REAL, f"nss_reported_loss_{part}.parquet"), outputs_meta, f"nss_reported_loss_{part}.parquet", ["obs_id", "partition"])
add_manifest(nss_clean_out, "nss_reported_loss_analytical", "obs_id", "verified_canonical_household_id", "partition", "HOUSEHOLD_GROUPED_70_15_15", "survey_reference_period", "RETROSPECTIVE_PROXY_ONLY", SEED, nss_src_sha)

# Inherited NSS Subsets
nn_path = os.path.join(CAND, "nss_non_natural_loss_features.parquet")
nn_raw = pd.read_parquet(nn_path)
nn_raw["obs_id"] = nn_raw["verified_canonical_household_id"].astype(str) + "|" + nn_raw["visit_no"].astype(str) + "|" + nn_raw["b16q1"].astype(str) + "|" + nn_raw["b16q2"].astype(str)
nn_raw["survey_reference_period"] = np.where(nn_raw["visit_no"].astype(str) == "1", "July-December 2018 (NSS 77th Visit 1, Collection 2019)", "January-June 2019 (NSS 77th Visit 2, Collection 2019)")
nn_raw["partition"] = nn_raw["verified_canonical_household_id"].map(hh_part_map)
nn_out = nn_raw[NSS_KEEP_COLS].copy()
save_and_validate(nn_out, os.path.join(SPLIT_REAL, "nss_non_natural_loss_partitioned.parquet"), outputs_meta, "nss_non_natural_loss_partitioned.parquet", ["obs_id", "partition"])
add_manifest(nn_out, "nss_non_natural_loss_partitioned", "obs_id", "verified_canonical_household_id", "partition", "INHERITED_FROM_NSS_HH_MANIFEST", "survey_reference_period", "RETROSPECTIVE_PROXY_ONLY", SEED, sha256_file(nn_path))

assoc_path = os.path.join(CAND, "association_transaction_candidates.parquet")
assoc_raw = pd.read_parquet(assoc_path)
assoc_raw["obs_id"] = assoc_raw["verified_canonical_household_id"].astype(str) + "|" + assoc_raw["visit_no"].astype(str) + "|" + assoc_raw["crop_serial_raw"].astype(str) + "|" + assoc_raw["crop_code_raw"].astype(str)
assoc_raw["survey_reference_period"] = np.where(assoc_raw["visit_no"].astype(str) == "1", "July-December 2018 (NSS 77th Visit 1, Collection 2019)", "January-June 2019 (NSS 77th Visit 2, Collection 2019)")
assoc_raw["partition"] = assoc_raw["verified_canonical_household_id"].map(hh_part_map)
assoc_out = assoc_raw[["obs_id", "verified_canonical_household_id", "visit_no", "survey_reference_period", "crop_code_raw", "reported_loss_group", "advice_accessed_conditional", "advice_adopted_conditional", "partition", "apriori_executed"]].copy()
save_and_validate(assoc_out, os.path.join(SPLIT_REAL, "nss_association_transactions_partitioned.parquet"), outputs_meta, "nss_association_transactions_partitioned.parquet", ["obs_id", "reported_loss_group", "partition"])
add_manifest(assoc_out, "nss_association_transactions_partitioned", "obs_id", "verified_canonical_household_id", "partition", "INHERITED_FROM_NSS_HH_MANIFEST", "survey_reference_period", "RETROSPECTIVE_TRANSACTION_CANDIDATE", SEED, sha256_file(assoc_path))

cost_path = os.path.join(CAND, "nss_partial_cost_features.parquet")
cost_raw = pd.read_parquet(cost_path)
cost_raw["obs_id"] = cost_raw["verified_canonical_household_id"].astype(str) + "|" + cost_raw["visit_no"].astype(str) + "|" + cost_raw["b7q3_crop_srl_raw"].astype(str) + "|" + cost_raw["b7q4_crop_code_raw"].astype(str)
cost_raw["survey_reference_period"] = np.where(cost_raw["visit_no"].astype(str) == "1", "July-December 2018 (NSS 77th Visit 1, Collection 2019)", "January-June 2019 (NSS 77th Visit 2, Collection 2019)")
cost_raw["partition"] = cost_raw["verified_canonical_household_id"].map(hh_part_map).fillna("UNPARTITIONED_NO_LOSS_RECORD")
save_and_validate(cost_raw, os.path.join(SPLIT_REAL, "nss_partial_cost_partitioned.parquet"), outputs_meta, "nss_partial_cost_partitioned.parquet", ["obs_id", "crop_paid_out_rs", "partition"])
add_manifest(cost_raw, "nss_partial_cost_partitioned", "obs_id", "verified_canonical_household_id", "partition", "INHERITED_FROM_NSS_HH_MANIFEST", "survey_reference_period", "PARTIAL_TARGET_ONLY", SEED, sha256_file(cost_path))

# ==============================================================================
# 5. Experimental Group-Aware Splits & Leakage-Cleaned Soil Nutrients (C6, C7)
# ==============================================================================
exp_cr_path = os.path.join(EXP_PROC, "experimental_crop_rec_train_test_dedup.parquet")
exp_cr_sha = sha256_file(exp_cr_path)
exp_cr = pd.read_parquet(exp_cr_path)
exp_cr["obs_id"] = "EXP_CR_" + exp_cr["feature_vector_id"].astype(str) + "_" + exp_cr["Crop"].astype(str)
gss1 = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=SEED)
e_tr, e_tmp = next(gss1.split(exp_cr, exp_cr["Crop"], groups=exp_cr["feature_vector_id"]))
gss2 = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=SEED)
e_va_r, e_te_r = next(gss2.split(exp_cr.iloc[e_tmp], exp_cr.iloc[e_tmp]["Crop"], groups=exp_cr.iloc[e_tmp]["feature_vector_id"]))
exp_cr["partition"] = "train"
exp_cr.iloc[e_tmp[e_va_r], exp_cr.columns.get_loc("partition")] = "validation"
exp_cr.iloc[e_tmp[e_te_r], exp_cr.columns.get_loc("partition")] = "test"
for part in ["train", "validation", "test"]:
    save_and_validate(exp_cr[exp_cr["partition"] == part].copy(), os.path.join(SPLIT_EXP, f"exp_crop_rec_dedup_{part}.parquet"), outputs_meta, f"exp_crop_rec_dedup_{part}.parquet", ["obs_id", "feature_vector_id", "partition"])
add_manifest(exp_cr, "exp_crop_rec_dedup", "obs_id", "feature_vector_id", "partition", "GROUP_SHUFFLE_FEATURE_VECTOR_ID", "UNSPECIFIED", "EXPERIMENTAL_ONLY", SEED, exp_cr_sha)

exp_nc = exp_cr[~exp_cr["conflicting_label_flag"]].copy()
save_and_validate(exp_nc, os.path.join(SPLIT_EXP, "exp_crop_rec_non_conflicting_cohort.parquet"), outputs_meta, "exp_crop_rec_non_conflicting_cohort.parquet", ["obs_id", "feature_vector_id", "partition"])
add_manifest(exp_nc, "exp_crop_rec_non_conflicting_cohort", "obs_id", "feature_vector_id", "partition", "INHERITED_NON_CONFLICTING_COHORT", "UNSPECIFIED", "EXPERIMENTAL_ONLY", SEED, exp_cr_sha)

# Soil Nutrients: exclude post-outcome Yield and circular N_Ratio/P_Ratio/K_Ratio/Fertility!
sn_path = os.path.join(EXP_PROC, "experimental_soil_nutrients_crop_rec.parquet")
sn_df = pd.read_parquet(sn_path)
sn_df["obs_id"] = "EXP_SN_" + sn_df["source_row_id"].astype(str)
SN_ALLOWED_PREDICTORS = ["Temperature", "Rainfall", "pH", "Light_Hours", "Light_Intensity", "Rh", "Nitrogen", "Phosphorus", "Potassium", "Photoperiod", "Soil_Type", "Season", "Category_pH"]
assert sn_df.duplicated(subset=SN_ALLOWED_PREDICTORS).sum() == 0, "Repeated feature vectors in Soil Nutrients!"
sn_clean = sn_df[["obs_id", "source_row_id"] + SN_ALLOWED_PREDICTORS + ["Name"]].copy()
s1 = StratifiedShuffleSplit(n_splits=1, test_size=0.30, random_state=SEED)
i_tr, i_tmp = next(s1.split(sn_clean, sn_clean["Name"]))
s2 = StratifiedShuffleSplit(n_splits=1, test_size=0.50, random_state=SEED)
i_va_r, i_te_r = next(s2.split(sn_clean.iloc[i_tmp], sn_clean.iloc[i_tmp]["Name"]))
sn_clean["partition"] = "train"
sn_clean.iloc[i_tmp[i_va_r], sn_clean.columns.get_loc("partition")] = "validation"
sn_clean.iloc[i_tmp[i_te_r], sn_clean.columns.get_loc("partition")] = "test"
for part in ["train", "validation", "test"]:
    save_and_validate(sn_clean[sn_clean["partition"] == part].copy(), os.path.join(SPLIT_EXP, f"exp_soil_nutrients_{part}.parquet"), outputs_meta, f"exp_soil_nutrients_{part}.parquet", ["obs_id", "partition"])
add_manifest(sn_clean, "exp_soil_nutrients", "obs_id", "source_row_id", "partition", "STRATIFIED_70_15_15", "UNSPECIFIED", "EXPERIMENTAL_ONLY", SEED, sha256_file(sn_path))

# data_core & dataset.csv
for exp_fn, target_col, prefix, pred_cols in [
    ("experimental_fertilizer_recommendations.parquet", "Fertilizer Name", "exp_fertilizer", ["Temparature", "Humidity", "Moisture", "Soil Type", "Crop Type", "Nitrogen", "Potassium", "Phosphorous"]),
    ("experimental_micronutrient_crop_rec.parquet", "label", "exp_micronutrient", ["N", "P", "K", "ph", "EC", "S", "Cu", "Fe", "Mn", "Zn", "B"]),
]:
    ep = os.path.join(EXP_PROC, exp_fn)
    edf = pd.read_parquet(ep)
    assert edf.duplicated(subset=pred_cols).sum() == 0, f"Repeated feature vectors in {exp_fn}!"
    edf["obs_id"] = f"EXP_{prefix.upper()}_" + edf["source_row_id"].astype(str)
    s1 = StratifiedShuffleSplit(n_splits=1, test_size=0.30, random_state=SEED)
    j_tr, j_tmp = next(s1.split(edf, edf[target_col]))
    s2 = StratifiedShuffleSplit(n_splits=1, test_size=0.50, random_state=SEED)
    j_va_r, j_te_r = next(s2.split(edf.iloc[j_tmp], edf.iloc[j_tmp][target_col]))
    edf["partition"] = "train"
    edf.iloc[j_tmp[j_va_r], edf.columns.get_loc("partition")] = "validation"
    edf.iloc[j_tmp[j_te_r], edf.columns.get_loc("partition")] = "test"
    for part in ["train", "validation", "test"]:
        save_and_validate(edf[edf["partition"] == part].copy(), os.path.join(SPLIT_EXP, f"{prefix}_{part}.parquet"), outputs_meta, f"{prefix}_{part}.parquet", ["obs_id", "partition"])
    add_manifest(edf, prefix, "obs_id", "source_row_id", "partition", "STRATIFIED_70_15_15", "UNSPECIFIED", "EXPERIMENTAL_ONLY", SEED, sha256_file(ep))

# Complete 12-dataset partition manifest (Correction 7)
df_manifest = pd.concat(manifest_parts, ignore_index=True)
df_manifest.to_csv(os.path.join(SPLIT_MAN, "dataset_split_manifest.csv"), index=False)

with open(META_OUT, "w", encoding="utf-8") as f:
    json.dump({
        "run_id": RUN_ID,
        "outputs": outputs_meta,
        "manifest_total_rows": int(len(df_manifest)),
        "manifest_datasets": df_manifest["Dataset_ID"].value_counts().to_dict(),
        "b1_counts": {"raw": len(b1_raw), "eligible": len(b1_ana), "excluded": len(b1_excl), "train": int((b1_ana["partition"] == "train").sum()), "val": int((b1_ana["partition"] == "validation").sum()), "test": int((b1_ana["partition"] == "test").sum())},
        "b2_counts": {"eligible": len(b2_ana), "train": int((b2_ana["partition"] == "train").sum()), "val": int((b2_ana["partition"] == "validation").sum()), "test": int((b2_ana["partition"] == "test").sum())},
        "nss_counts": {"total_obs": len(nss_clean_out), "total_hh": len(hh_strat), "train_hh": len(hh_train), "val_hh": len(hh_val), "test_hh": len(hh_test), "train_obs": int((nss_clean_out["partition"] == "train").sum()), "val_obs": int((nss_clean_out["partition"] == "validation").sum()), "test_obs": int((nss_clean_out["partition"] == "test").sum())},
        "nss_cost_counts": {"total": len(cost_raw), "unique_hh": int(cost_raw["verified_canonical_household_id"].nunique()), "part_counts": cost_raw["partition"].value_counts().to_dict(), "paid_out_nan": int(cost_raw["crop_paid_out_rs"].isna().sum()), "imputed_nan": int(cost_raw["crop_imputed_rs"].isna().sum())},
    }, f, indent=2)

print(f"CP8 v1.1 COMPLETE! RUN_ID={RUN_ID} | Parquets={len(outputs_meta)} | Manifest={len(df_manifest)} rows across {df_manifest['Dataset_ID'].nunique()} datasets")
print(f"B1 (1997-2011): {len(b1_ana)} eligible (train={(b1_ana['partition']=='train').sum()}, val={(b1_ana['partition']=='validation').sum()}, test={(b1_ana['partition']=='test').sum()})")
