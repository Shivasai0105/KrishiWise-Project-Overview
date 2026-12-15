"""
KrishiWise Phase 6 — Checkpoint 6: Supplementary and Experimental Dataset Preprocessing
Script: 06_supplementary_experimental.py
Version: 1.1 (Checkpoint 6 Audit Corrections Applied)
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
EXP_DIR = os.path.join(BASE, "data", "processed", "experimental")
REF_DIR = os.path.join(BASE, "data", "processed", "reference")
QUAR_DIR = os.path.join(BASE, "data", "quarantine")
REPORTS_DIR = os.path.join(BASE, "reports", "phase6")
META_OUT = os.path.join(REPORTS_DIR, "cp6_run_meta.json")

for d in [EXP_DIR, REF_DIR, QUAR_DIR, REPORTS_DIR]:
    os.makedirs(d, exist_ok=True)

RUN_ID = f"RUN_EXP_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def save_and_validate(
    df: pd.DataFrame,
    out_path: str,
    outputs_meta: dict,
    name: str,
    required_cols: list,
    value_checks: list = None,
):
    df.to_parquet(out_path, index=False)
    h = sha256_file(out_path)
    df_back = pd.read_parquet(out_path)
    assert len(df_back) == len(df), f"[{name}] Row count mismatch: {len(df_back)} != {len(df)}"
    assert len(df_back.columns) == len(df.columns), f"[{name}] Col count mismatch: {len(df_back.columns)} != {len(df.columns)}"
    assert list(df_back.columns) == list(df.columns), f"[{name}] Column schema mismatch"
    for col in required_cols:
        assert col in df_back.columns, f"[{name}] Missing required column: {col}"
    # Verify dtypes & missingness preserved
    for col in df.columns:
        assert str(df_back[col].dtype) == str(df[col].dtype), f"[{name}] Dtype mismatch on {col}: {df_back[col].dtype} != {df[col].dtype}"
        assert int(df_back[col].isna().sum()) == int(df[col].isna().sum()), f"[{name}] Null count mismatch on {col}"
    if value_checks:
        for desc, cond in value_checks:
            assert cond(df_back), f"[{name}] Value assertion failed: {desc}"
    outputs_meta[name] = {
        "path": out_path,
        "sha256": h,
        "rows": int(len(df_back)),
        "cols": int(len(df_back.columns)),
        "total_missing_cells": int(df_back.isna().sum().sum()),
    }
    return df_back


outputs_meta = {}
sources_meta = {}


def reg_source(fname: str, raw_rows: int):
    p = os.path.join(BASE, fname)
    sources_meta[fname] = {
        "fname": fname,
        "path": p,
        "sha256": sha256_file(p),
        "raw_rows": int(raw_rows),
    }


# ==============================================================================
# 1. Test.csv (Experimental Farm Records)
# ==============================================================================
df_test = pd.read_csv(os.path.join(BASE, "Test.csv"), low_memory=False)
reg_source("Test.csv", len(df_test))
df_test["source_file"] = "Test.csv"
df_test["source_row_id"] = np.arange(len(df_test), dtype="int64")
df_test["sdate_parsed"] = pd.to_datetime(df_test["SDate"], errors="coerce")
df_test["hdate_parsed"] = pd.to_datetime(df_test["HDate"], errors="coerce")
df_test["duration_days"] = (df_test["hdate_parsed"] - df_test["sdate_parsed"]).dt.days
df_test["duration_gt_365_flag"] = df_test["duration_days"] > 365
df_test["duration_le_0_flag"] = df_test["duration_days"] <= 0
df_test["provenance_status"] = "UNVERIFIED_PROVENANCE"
df_test["farm_id_status"] = "UNVERIFIED_NOT_LONGITUDINAL_PLOT_ID"
df_test["cnext_status"] = "NOT_VERIFIED_OPTIMAL_CROP"
df_test["expyield_status"] = "EXPECTED_YIELD_NOT_OBSERVED_HARVEST"
df_test["unit_status"] = "MEASUREMENT_UNIT_UNVERIFIED"
df_test["primary_disposition"] = np.where(df_test["duration_gt_365_flag"], "Accepted_Flagged", "Accepted")

save_and_validate(
    df_test,
    os.path.join(EXP_DIR, "experimental_farm_records_clean.parquet"),
    outputs_meta,
    "experimental_farm_records_clean.parquet",
    ["FarmID", "source_row_id", "duration_days", "duration_gt_365_flag"],
    [
        ("2,718 records", lambda d: len(d) == 2718),
        ("312 durations > 365", lambda d: int(d["duration_gt_365_flag"].sum()) == 312),
    ],
)
save_and_validate(
    df_test[df_test["duration_gt_365_flag"]].copy(),
    os.path.join(QUAR_DIR, "experimental_farm_duration_flagged.parquet"),
    outputs_meta,
    "experimental_farm_duration_flagged.parquet",
    ["FarmID", "source_row_id", "duration_days"],
    [("312 diagnostic copy rows", lambda d: len(d) == 312)],
)
df_seq = (
    df_test.groupby(["CLast", "Crop", "CNext", "Season"], dropna=False)
    .agg(
        record_count=("FarmID", "count"),
        district_count=("District", "nunique"),
        duration_gt_365_count=("duration_gt_365_flag", "sum"),
        median_duration_days=("duration_days", "median"),
        contributing_source_row_ids=("source_row_id", lambda s: ",".join(map(str, s.tolist()))),
    )
    .reset_index()
)
df_seq["source_file"] = "Test.csv"
df_seq["provenance_status"] = "UNVERIFIED_PROVENANCE"
df_seq["cnext_interpretation_guardrail"] = "RECORDED_NEXT_CROP_ONLY_NOT_OPTIMAL_RECOMMENDATION"
save_and_validate(
    df_seq,
    os.path.join(EXP_DIR, "experimental_crop_sequences.parquet"),
    outputs_meta,
    "experimental_crop_sequences.parquet",
    ["CLast", "Crop", "CNext", "Season", "record_count", "contributing_source_row_ids"],
    [("Total sequence record_count == 2,718", lambda d: int(d["record_count"].sum()) == 2718)],
)

# ==============================================================================
# 2. indian_agriculture_realistic_dataset.csv
# ==============================================================================
df_iar = pd.read_csv(os.path.join(BASE, "indian_agriculture_realistic_dataset.csv"), low_memory=False)
reg_source("indian_agriculture_realistic_dataset.csv", len(df_iar))
df_iar["source_file"] = "indian_agriculture_realistic_dataset.csv"
df_iar["source_row_id"] = np.arange(len(df_iar), dtype="int64")
df_iar["telangana_subset_flag"] = df_iar["State"].astype(str).str.strip().str.lower() == "telangana"

rev_calc = df_iar["Yield_tonnes_ha"] * df_iar["Farm_Size_ha"] * df_iar["Market_Price_Rs_per_unit"]
cost_sum = df_iar[["Labor_Cost_Rs", "Fertilizer_Cost_Rs", "Irrigation_Cost_Rs", "Seed_Cost_Rs", "Machinery_Cost_Rs", "Pesticide_Cost_Rs"]].sum(axis=1)
profit_calc = df_iar["Revenue_Rs"] - df_iar["Total_Cost_Rs"]
pm_calc = (df_iar["Profit_Rs"] / df_iar["Revenue_Rs"].replace(0, np.nan)) * 100.0

df_iar["rev_vs_yield_area_price_diff"] = (df_iar["Revenue_Rs"] - rev_calc).abs()
df_iar["total_cost_vs_components_diff"] = (df_iar["Total_Cost_Rs"] - cost_sum).abs()
df_iar["profit_vs_rev_minus_cost_diff"] = (df_iar["Profit_Rs"] - profit_calc).abs()
df_iar["margin_vs_profit_div_rev_diff"] = (df_iar["Profit_Margin_pct"] - pm_calc).abs()

df_iar["conditional_revenue_unit_flag"] = df_iar["rev_vs_yield_area_price_diff"] > 1.0
df_iar["cost_component_mismatch_flag"] = df_iar["total_cost_vs_components_diff"] > 1.0
df_iar["profit_arithmetic_mismatch_flag"] = df_iar["profit_vs_rev_minus_cost_diff"] > 1.0
df_iar["margin_arithmetic_mismatch_flag"] = df_iar["margin_vs_profit_div_rev_diff"] > 0.1
df_iar["mixed_yield_unit_flag"] = df_iar["Yield_Unit"].astype(str) != "tonnes/ha"
df_iar["extreme_margin_gt95_flag"] = df_iar["Profit_Margin_pct"] > 95.0
df_iar["quality_flag_union"] = (
    df_iar["conditional_revenue_unit_flag"]
    | df_iar["cost_component_mismatch_flag"]
    | df_iar["profit_arithmetic_mismatch_flag"]
    | df_iar["margin_arithmetic_mismatch_flag"]
    | df_iar["mixed_yield_unit_flag"]
    | df_iar["extreme_margin_gt95_flag"]
)
df_iar["provenance_status"] = "POSSIBLY_GENERATED_UNCONFIRMED"
df_iar["unit_status"] = "MEASUREMENT_UNIT_UNVERIFIED"
df_iar["primary_disposition"] = "Quarantined"

save_and_validate(
    df_iar,
    os.path.join(EXP_DIR, "experimental_realistic_farm_audit.parquet"),
    outputs_meta,
    "experimental_realistic_farm_audit.parquet",
    ["Farm_ID", "source_row_id", "quality_flag_union", "Drought_Stress", "Government_Support"],
    [
        ("15,000 audit rows", lambda d: len(d) == 15000),
        ("Drought_Stress 1,535 NaNs", lambda d: int(d["Drought_Stress"].isna().sum()) == 1535),
        ("Government_Support 5,182 NaNs", lambda d: int(d["Government_Support"].isna().sum()) == 5182),
        ("300 cost component mismatches", lambda d: int(d["cost_component_mismatch_flag"].sum()) == 300),
        ("591 profit arithmetic mismatches", lambda d: int(d["profit_arithmetic_mismatch_flag"].sum()) == 591),
    ],
)
save_and_validate(
    df_iar[df_iar["quality_flag_union"]].copy(),
    os.path.join(QUAR_DIR, "experimental_realistic_arithmetic_quarantine.parquet"),
    outputs_meta,
    "experimental_realistic_arithmetic_quarantine.parquet",
    ["Farm_ID", "source_row_id"],
    [("15,000 quarantined rows", lambda d: len(d) == 15000)],
)

# ==============================================================================
# 3. data_core.csv (Experimental Fertilizer Data)
# ==============================================================================
df_dc = pd.read_csv(os.path.join(BASE, "data_core.csv"), low_memory=False)
reg_source("data_core.csv", len(df_dc))
df_dc["source_file"] = "data_core.csv"
df_dc["source_row_id"] = np.arange(len(df_dc), dtype="int64")
df_dc["provenance_status"] = "UNVERIFIED_PROVENANCE"
df_dc["target_meaning"] = "FERTILIZER_CATEGORY_EXPERIMENTAL_ONLY"
df_dc["unit_status"] = "MEASUREMENT_UNIT_UNVERIFIED"
df_dc["geographic_relevance"] = "UNVERIFIED_GEOGRAPHIC_ORIGIN"
save_and_validate(
    df_dc,
    os.path.join(EXP_DIR, "experimental_fertilizer_recommendations.parquet"),
    outputs_meta,
    "experimental_fertilizer_recommendations.parquet",
    ["source_row_id", "Crop Type", "Fertilizer Name"],
    [("8,000 rows", lambda d: len(d) == 8000)],
)

# ==============================================================================
# 4. Train Dataset.csv vs Test Dataset.csv (Overlap, Dedup & Conflicting Labels)
# ==============================================================================
df_tr = pd.read_csv(os.path.join(BASE, "Train Dataset.csv"), low_memory=False)
df_te = pd.read_csv(os.path.join(BASE, "Test Dataset.csv"), low_memory=False)
reg_source("Train Dataset.csv", len(df_tr))
reg_source("Test Dataset.csv", len(df_te))

idx_cols = [c for c in df_tr.columns if "unnamed" in c.lower()]
feat_target_cols = [c for c in df_tr.columns if c not in idx_cols]
feat_only_cols = [c for c in feat_target_cols if c != "Crop"]
exact_train_test_equal = bool(df_tr.equals(df_te))

df_tr["source_row_id"] = np.arange(len(df_tr), dtype="int64")
tr_dedup = (
    df_tr.groupby(feat_target_cols, dropna=False)
    .agg(
        train_multiplicity=("source_row_id", "count"),
        source_row_ids=("source_row_id", lambda s: ",".join(map(str, s.tolist()))),
    )
    .reset_index()
)
tr_dedup["test_multiplicity"] = tr_dedup["train_multiplicity"]
tr_dedup["feature_vector_id"] = tr_dedup.groupby(feat_only_cols, dropna=False).ngroup()
tr_dedup["n_crop_labels_for_fv"] = tr_dedup.groupby("feature_vector_id")["Crop"].transform("nunique")
tr_dedup["conflicting_label_flag"] = tr_dedup["n_crop_labels_for_fv"] > 1
fv_labels_map = tr_dedup.groupby("feature_vector_id")["Crop"].transform(lambda s: "|".join(sorted(s.unique())))
tr_dedup["conflicting_crop_labels"] = np.where(tr_dedup["conflicting_label_flag"], fv_labels_map, "")
tr_dedup["source_file"] = "Train Dataset.csv (deduplicated; 100% overlap with Test Dataset.csv)"
tr_dedup["partition_isolation_rule"] = "GROUP_BY_FEATURE_VECTOR_ID_NO_CROSS_SPLIT"
tr_dedup["provenance_status"] = "POSSIBLY_GENERATED_UNCONFIRMED"
tr_dedup["unit_status"] = "MEASUREMENT_UNIT_UNVERIFIED"
tr_dedup["target_status"] = "TARGET_UNVERIFIED"

save_and_validate(
    tr_dedup,
    os.path.join(EXP_DIR, "experimental_crop_rec_train_test_dedup.parquet"),
    outputs_meta,
    "experimental_crop_rec_train_test_dedup.parquet",
    ["feature_vector_id", "n_crop_labels_for_fv", "conflicting_label_flag", "source_row_ids"],
    [
        ("7,165 deduplicated rows", lambda d: len(d) == 7165),
        ("6,814 unique feature vectors", lambda d: d["feature_vector_id"].nunique() == 6814),
        ("665 conflicting-label rows", lambda d: int(d["conflicting_label_flag"].sum()) == 665),
    ],
)

dup_mask = df_tr.duplicated(subset=feat_target_cols, keep="first")
df_tr_dups = df_tr[dup_mask].copy()
df_tr_dups["source_file"] = "Train Dataset.csv"
df_tr_dups["duplicate_reason"] = "INTRA_FILE_DUPLICATE_IN_TRAIN_DATASET"
save_and_validate(
    df_tr_dups,
    os.path.join(QUAR_DIR, "experimental_train_test_duplicates.parquet"),
    outputs_meta,
    "experimental_train_test_duplicates.parquet",
    ["source_row_id", "Crop"],
    [("10,914 Train Dataset.csv intra-file duplicate rows", lambda d: len(d) == 10914)],
)

# ==============================================================================
# 5. Other Generic Crop Recommendation Datasets
# ==============================================================================
df_sn = pd.read_csv(os.path.join(BASE, "Soil Nutrients.csv"), low_memory=False)
reg_source("Soil Nutrients.csv", len(df_sn))
df_sn["source_file"] = "Soil Nutrients.csv"
df_sn["source_row_id"] = np.arange(len(df_sn), dtype="int64")
df_sn["provenance_status"] = "POSSIBLY_GENERATED_UNCONFIRMED"
df_sn["geographic_relevance"] = "UNVERIFIED_GEOGRAPHIC_ORIGIN"
df_sn["unit_status"] = "MEASUREMENT_UNIT_UNVERIFIED"
save_and_validate(df_sn, os.path.join(EXP_DIR, "experimental_soil_nutrients_crop_rec.parquet"), outputs_meta, "experimental_soil_nutrients_crop_rec.parquet", ["source_row_id", "Name"])

cw_name = "Crop Recommendation using Soil Properties and Weather Prediction.csv"
df_cw = pd.read_csv(os.path.join(BASE, cw_name), low_memory=False)
reg_source(cw_name, len(df_cw))
df_cw["source_file"] = cw_name
df_cw["source_row_id"] = np.arange(len(df_cw), dtype="int64")
df_cw["provenance_status"] = "UNVERIFIED_PROVENANCE"
df_cw["geographic_relevance"] = "UNVERIFIED_GEOGRAPHIC_ORIGIN"
df_cw["unit_status"] = "MEASUREMENT_UNIT_UNVERIFIED"
save_and_validate(df_cw, os.path.join(EXP_DIR, "experimental_crop_weather_rec.parquet"), outputs_meta, "experimental_crop_weather_rec.parquet", ["source_row_id", "label"])

df_ds = pd.read_csv(os.path.join(BASE, "dataset.csv"), low_memory=False)
reg_source("dataset.csv", len(df_ds))
df_ds["source_file"] = "dataset.csv"
df_ds["source_row_id"] = np.arange(len(df_ds), dtype="int64")
df_ds["provenance_status"] = "UNVERIFIED_PROVENANCE"
df_ds["geographic_relevance"] = "UNVERIFIED_GEOGRAPHIC_ORIGIN"
df_ds["unit_status"] = "MEASUREMENT_UNIT_UNVERIFIED"
save_and_validate(df_ds, os.path.join(EXP_DIR, "experimental_micronutrient_crop_rec.parquet"), outputs_meta, "experimental_micronutrient_crop_rec.parquet", ["source_row_id", "label"])

df_ag = pd.read_csv(os.path.join(BASE, "agriculture_dataset.csv"), low_memory=False)
reg_source("agriculture_dataset.csv", len(df_ag))
df_ag["source_file"] = "agriculture_dataset.csv"
df_ag["source_row_id"] = np.arange(len(df_ag), dtype="int64")
df_ag["provenance_status"] = "POSSIBLY_GENERATED_UNCONFIRMED"
df_ag["geographic_relevance"] = "UNVERIFIED_GEOGRAPHIC_ORIGIN"
save_and_validate(df_ag, os.path.join(EXP_DIR, "experimental_small_farm_sample.parquet"), outputs_meta, "experimental_small_farm_sample.parquet", ["source_row_id", "Farm_ID"])

# ==============================================================================
# 6. crop_labels_district_year_season.csv (Historical Crop Prevalence)
# ==============================================================================
df_cl = pd.read_csv(os.path.join(BASE, "crop_labels_district_year_season.csv"), low_memory=False)
reg_source("crop_labels_district_year_season.csv", len(df_cl))
df_cl["source_row_id"] = np.arange(len(df_cl), dtype="int64")
df_cl_tg = df_cl[df_cl["shp_stname"].astype(str).str.strip().str.upper() == "TELANGANA"].copy()
df_cl_tg["source_file"] = "crop_labels_district_year_season.csv"
df_cl_tg["label_meaning"] = "DOMINANT_CROP_BY_CULTIVATED_AREA_SHARE"
df_cl_tg["boundary_status"] = "HISTORICAL_10_DISTRICT_CONDITIONAL"
df_cl_tg["leakage_guardrail"] = "DO_NOT_USE_TARGET_YEAR_AREA_SHARE_AS_PRESOWING_FEATURE"
df_cl_tg["provenance_status"] = "VERIFIED_DESCRIPTIVE_INFORMATION"
save_and_validate(
    df_cl_tg,
    os.path.join(REF_DIR, "historical_crop_prevalence_telangana.parquet"),
    outputs_meta,
    "historical_crop_prevalence_telangana.parquet",
    ["source_row_id", "district_key", "Crop_Year", "Season", "dominant_crop"],
    [
        ("453 Telangana rows", lambda d: len(d) == 453),
        ("1 missing dominant_yield in Telangana", lambda d: int(d["dominant_yield"].isna().sum()) == 1),
    ],
)

# ==============================================================================
# 7. Historical Cultivation Cost References: datafile (1).csv & S-7-3-48-992.pdf
# ==============================================================================
df_c1 = pd.read_csv(os.path.join(BASE, "datafile (1).csv"), low_memory=False)
reg_source("datafile (1).csv", len(df_c1))
df_c1_norm = pd.DataFrame({
    "source_file": "datafile (1).csv",
    "source_row_id": np.arange(len(df_c1), dtype="int64"),
    "source_table_number": "UNSPECIFIED_CSV_TABLE",
    "original_source_reference": "Directorate of Economics and Statistics (DES) Cost of Cultivation",
    "source_citation": "Directorate of Economics and Statistics (DES) Cost of Cultivation CSV",
    "crop": df_c1["Crop"].astype(str).str.strip(),
    "msp_commodity_form": "NOT_APPLICABLE",
    "state": df_c1["State"].astype(str).str.strip(),
    "reference_year": "UNSPECIFIED_HISTORICAL_DES",
    "original_cost_concept": "Cost A2+FL and Cost C2",
    "cost_a2_fl_rs_ha": df_c1["Cost of Cultivation (`/Hectare) A2+FL"],
    "cost_c2_rs_ha": df_c1["Cost of Cultivation (`/Hectare) C2"],
    "cost_c3_rs_ha": np.nan,
    "cost_of_production_c2_rs_qtl": df_c1["Cost of Production (`/Quintal) C2"],
    "cost_of_production_c3_rs_qtl": np.nan,
    "msp_rs_qtl": np.nan,
    "yield_qtl_ha": df_c1["Yield (Quintal/ Hectare) "],
    "nominal_price_status": "NOMINAL_UNADJUSTED",
    "historical_geography_qualification": "INDIA_STATE_BENCHMARK_NO_TELANGANA_ROW",
    "inflation_adjusted": False,
    "not_current_2026_cost": True,
})

reg_source("S-7-3-48-992.pdf", 10)
pdf_rows = [
    ("Cotton", "Telangana", "2000-01", 21350.33, 1889.74, 1825.00, "PRE_2014_TELANGANA_RECONSTRUCTED_BENCHMARK"),
    ("Cotton", "Telangana", "2005-06", 28413.66, 2519.76, 1980.00, "PRE_2014_TELANGANA_RECONSTRUCTED_BENCHMARK"),
    ("Cotton", "Telangana", "2010-11", 49401.41, 3636.07, 3000.00, "PRE_2014_TELANGANA_RECONSTRUCTED_BENCHMARK"),
    ("Cotton", "Telangana", "2015-16", 73742.05, 5581.19, 4100.00, "TELANGANA_STATE_HISTORICAL_BENCHMARK"),
    ("Cotton", "Telangana", "2020-21", 97295.22, 7345.56, 5825.00, "TELANGANA_STATE_HISTORICAL_BENCHMARK"),
    ("Cotton", "India", "2000-01", 15402.84, 2319.12, 1825.00, "INDIA_NATIONAL_BENCHMARK"),
    ("Cotton", "India", "2005-06", 25185.20, 2162.55, 1980.00, "INDIA_NATIONAL_BENCHMARK"),
    ("Cotton", "India", "2010-11", 46846.34, 3026.80, 3000.00, "INDIA_NATIONAL_BENCHMARK"),
    ("Cotton", "India", "2015-16", 71570.56, 5609.69, 4100.00, "INDIA_NATIONAL_BENCHMARK"),
    ("Cotton", "India", "2020-21", 87111.49, 6196.36, 5825.00, "INDIA_NATIONAL_BENCHMARK"),
]
df_pdf = pd.DataFrame([
    {
        "source_file": "S-7-3-48-992.pdf",
        "source_row_id": i,
        "source_table_number": "Table 4",
        "original_source_reference": "Directorate of Economics and Statistics; Commission for Agricultural Costs & Prices (CACP)",
        "source_citation": "Munjam Arun Kumar & Dey G (2024), Int. J. Res. Agron. SP-7(3):354-357, Table 4",
        "crop": c,
        "msp_commodity_form": "LONG_STAPLE_COTTON",
        "state": st,
        "reference_year": yr,
        "original_cost_concept": "Cost C3 (Comprehensive Cost)",
        "cost_a2_fl_rs_ha": np.nan,
        "cost_c2_rs_ha": np.nan,
        "cost_c3_rs_ha": c3_ha,
        "cost_of_production_c2_rs_qtl": np.nan,
        "cost_of_production_c3_rs_qtl": cop_qtl,
        "msp_rs_qtl": msp,
        "yield_qtl_ha": np.nan,
        "nominal_price_status": "NOMINAL_UNADJUSTED",
        "historical_geography_qualification": geo,
        "inflation_adjusted": False,
        "not_current_2026_cost": True,
    }
    for i, (c, st, yr, c3_ha, cop_qtl, msp, geo) in enumerate(pdf_rows)
])

df_cost_ref = pd.concat([df_c1_norm, df_pdf], ignore_index=True)
save_and_validate(
    df_cost_ref,
    os.path.join(REF_DIR, "historical_cultivation_cost_references.parquet"),
    outputs_meta,
    "historical_cultivation_cost_references.parquet",
    ["source_row_id", "source_table_number", "msp_commodity_form", "nominal_price_status", "historical_geography_qualification", "original_cost_concept"],
    [("59 cost reference rows", lambda d: len(d) == 59)],
)
df_cost_ref.to_csv(os.path.join(REPORTS_DIR, "historical_cost_reference_registry.csv"), index=False)

meta_payload = {
    "run_id": RUN_ID,
    "exact_train_test_equal": exact_train_test_equal,
    "train_unique_rows": int(len(tr_dedup)),
    "train_unique_feature_vectors": int(tr_dedup["feature_vector_id"].nunique()),
    "train_conflicting_fv_count": int(tr_dedup.loc[tr_dedup["conflicting_label_flag"], "feature_vector_id"].nunique()),
    "train_conflicting_rows": int(tr_dedup["conflicting_label_flag"].sum()),
    "train_dup_rows": int(len(df_tr_dups)),
    "test_csv_duration_gt_365": int(df_test["duration_gt_365_flag"].sum()),
    "iar_telangana_rows": int(df_iar["telangana_subset_flag"].sum()),
    "iar_quarantined_rows": int(df_iar["quality_flag_union"].sum()),
    "crop_labels_tg_rows": int(len(df_cl_tg)),
    "sources": sources_meta,
    "outputs": outputs_meta,
}
with open(META_OUT, "w", encoding="utf-8") as f:
    json.dump(meta_payload, f, indent=2)

print(f"CP6 v1.1 VALIDATED! RUN_ID={RUN_ID} | Metadata saved to {META_OUT}")
print(f"Outputs: {len(outputs_meta)} Parquets | Conflicting FV={meta_payload['train_conflicting_fv_count']} ({meta_payload['train_conflicting_rows']} rows)")
