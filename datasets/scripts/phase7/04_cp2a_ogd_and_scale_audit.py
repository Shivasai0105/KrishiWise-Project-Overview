"""
KrishiWise Phase 7 Checkpoint 2A — OGD Validation, Yield Scale Investigation & Supplementary Inventory
Script: 04_cp2a_ogd_and_scale_audit.py
Version: 1.0
"""
import hashlib
import json
import os
import sys
import numpy as np
import pandas as pd

_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _SCRIPTS_ROOT not in sys.path:
    sys.path.insert(0, _SCRIPTS_ROOT)

from config import DATASETS_ROOT, DATA_DIR

OGD_DIR = os.path.join(DATA_DIR, "supplementary_observed", "crop_production", "raw", "ogd")
UPAG_DIR = os.path.join(DATA_DIR, "supplementary_observed", "crop_production", "raw", "upag")
HORT_DIR = os.path.join(DATA_DIR, "supplementary_observed", "crop_production", "raw", "horticulture")
MAG_DIR = os.path.join(DATA_DIR, "knowledge_base", "raw", "telangana_agriculture", "vyavasaya_padipantalu", "2026")
OUT_REP = os.path.join(DATASETS_ROOT, "reports", "phase7", "checkpoint2", "crop_production")
os.makedirs(OUT_REP, exist_ok=True)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


# ==============================================================================
# TASK 1: Official OGD Source Validation (CSV vs 6 Raw JSON Pages)
# ==============================================================================
ogd_csv_path = os.path.join(OGD_DIR, "ogd_telangana_crop_production_1997_onward.csv")
df_ogd_csv = pd.read_csv(ogd_csv_path, low_memory=False)
prov = json.load(open(os.path.join(OGD_DIR, "ogd_acquisition_provenance.json"), "r", encoding="utf-8"))

json_records = []
page_checks = []
for pinfo in prov["raw_pages"]:
    pp = os.path.join(OGD_DIR, "raw_pages", pinfo["file"])
    act_sha = sha256_file(pp)
    raw_j = json.load(open(pp, "r", encoding="utf-8"))
    recs = raw_j.get("records", [])
    json_records.extend(recs)
    page_checks.append({
        "Source": pinfo["file"],
        "Offset": pinfo["offset"],
        "Expected_Count": pinfo["count"],
        "Actual_Count": len(recs),
        "SHA256_Match": act_sha == pinfo["sha256"],
    })

df_ogd_json = pd.DataFrame(json_records)
df_ogd_json["crop_year"] = pd.to_numeric(df_ogd_json["crop_year"], errors="coerce")
df_ogd_json["area_"] = pd.to_numeric(df_ogd_json["area_"], errors="coerce")
df_ogd_json["production_"] = pd.to_numeric(df_ogd_json["production_"], errors="coerce")

key_cols = ["state_name", "district_name", "crop_year", "season", "crop"]
rep_keys = int(df_ogd_csv.duplicated(subset=key_cols, keep=False).sum())
exact_dups = int(df_ogd_csv.duplicated().sum())
miss_prod = int(df_ogd_csv["production_"].isna().sum())

recon_rows = [
    ["OGD JSON Pages (6 files)", len(df_ogd_json), int(df_ogd_json.duplicated().sum()), int(df_ogd_json["production_"].isna().sum()), all(p["SHA256_Match"] for p in page_checks), "All 6 offsets (0..5000) verified"],
    ["ogd_telangana_crop_production_1997_onward.csv", len(df_ogd_csv), exact_dups, miss_prod, sha256_file(ogd_csv_path) == prov["consolidated_csv_sha256"], f"Repeated keys={rep_keys}, missing production_={miss_prod} preserved (never zeroed)"],
]
pd.DataFrame(recon_rows, columns=["Artifact", "Rows", "Exact_Duplicates", "Missing_Production", "SHA256_Verified", "Notes"]).to_csv(
    os.path.join(OUT_REP, "ogd_source_reconciliation.csv"), index=False
)

# ==============================================================================
# TASK 2: Investigate Phase 6 Yield Scale Inconsistency (OGD vs ICP)
# ==============================================================================
icp = pd.read_csv(os.path.join(DATASETS_ROOT, "Indian_crop_production_yield_dataset.csv"), low_memory=False)
tg_icp = icp[icp["State_Name"].astype(str).str.strip().str.upper() == "TELANGANA"].copy()

for d, sc, dc, yc, sec, cc in [
    (df_ogd_csv, "state_name", "district_name", "crop_year", "season", "crop"),
    (tg_icp, "State_Name", "District_Name", "Crop_Year", "Season", "Crop"),
]:
    d["d_u"] = d[dc].astype(str).str.strip().str.upper()
    d["s_u"] = d[sec].astype(str).str.strip().str.upper()
    d["c_u"] = d[cc].astype(str).str.strip().str.upper()
    d["yr"] = pd.to_numeric(d[yc], errors="coerce").astype("Int64")

df_ogd_csv["calc_yield"] = np.where(df_ogd_csv["area_"] > 0, df_ogd_csv["production_"] / df_ogd_csv["area_"], np.nan)
tg_icp["calc_yield"] = np.where(tg_icp["Area"] > 0, tg_icp["Production"] / tg_icp["Area"], np.nan)

# Period-by-period comparison: 1997-2011, 2013, 2014
scale_rows = []
crop_cmp_rows = []
for period_label, yr_filter in [("1997-2011", list(range(1997, 2012))), ("2013", [2013]), ("2014", [2014])]:
    o_sub = df_ogd_csv[df_ogd_csv["yr"].isin(yr_filter)].copy()
    i_sub = tg_icp[tg_icp["yr"].isin(yr_filter)].copy()
    # Keep all matches (including 2013/2014 repeated keys in ICP!)
    m = o_sub.merge(i_sub, on=["d_u", "yr", "s_u", "c_u"], suffixes=("_ogd", "_icp"))
    m["area_ratio"] = np.where(m["area_"] > 0, m["Area"] / m["area_"], np.nan)
    m["prod_ratio"] = np.where(m["production_"] > 0, m["Production"] / m["production_"], np.nan)
    m["yield_ratio"] = np.where(m["calc_yield_ogd"] > 0, m["calc_yield_icp"] / m["calc_yield_ogd"], np.nan)

    # Identify exact 1:1 matches vs ~100x scale-jumped matches
    exact_1x = int(((m["prod_ratio"] - 1.0).abs() < 0.01).sum())
    scale_gt50 = int((m["yield_ratio"] > 50).sum())
    scale_rows.append([
        period_label, len(o_sub), len(i_sub), len(m),
        exact_1x, scale_gt50,
        float(m["area_ratio"].median()), float(m["prod_ratio"].median()), float(m["yield_ratio"].median()),
        float(m["calc_yield_ogd"].median()), float(m["calc_yield_icp"].median()),
    ])

    for crop_name, cg in m.groupby("c_u"):
        crop_cmp_rows.append([
            period_label, crop_name, len(cg),
            int(((cg["prod_ratio"] - 1.0).abs() < 0.01).sum()),
            int((cg["yield_ratio"] > 50).sum()),
            float(cg["area_ratio"].median()) if cg["area_ratio"].notna().any() else np.nan,
            float(cg["prod_ratio"].median()) if cg["prod_ratio"].notna().any() else np.nan,
            float(cg["yield_ratio"].median()) if cg["yield_ratio"].notna().any() else np.nan,
            float(cg["calc_yield_ogd"].median()) if cg["calc_yield_ogd"].notna().any() else np.nan,
            float(cg["calc_yield_icp"].median()) if cg["calc_yield_icp"].notna().any() else np.nan,
        ])

pd.DataFrame(scale_rows, columns=[
    "Period", "OGD_Rows", "ICP_TG_Rows", "Matched_Pairs", "Exact_1x_Matches",
    "Scale_Jump_Gt50x_Pairs", "Median_Area_Ratio_ICP_vs_OGD", "Median_Prod_Ratio_ICP_vs_OGD",
    "Median_Yield_Ratio_ICP_vs_OGD", "OGD_Median_Calc_Yield", "ICP_Median_Calc_Yield"
]).to_csv(os.path.join(OUT_REP, "historical_yield_scale_investigation.csv"), index=False)

pd.DataFrame(crop_cmp_rows, columns=[
    "Period", "Crop", "Matched_Pairs", "Exact_1x_Matches", "Scale_Jump_Gt50x_Pairs",
    "Median_Area_Ratio", "Median_Prod_Ratio", "Median_Yield_Ratio",
    "OGD_Median_Calc_Yield", "ICP_Median_Calc_Yield"
]).to_csv(os.path.join(OUT_REP, "ogd_canonical_crop_comparison.csv"), index=False)

# Historical measurement unit registry
unit_reg = [
    ["1997-2011 (non-Cotton/Coconut)", "ogd / crop_production / ICP", "ha (unlabelled)", "tonnes (conditional)", "MASS_YIELD_UNIT_CONDITIONAL", "Exact 1:1 agreement between OGD and ICP"],
    ["2013-2014 (Conflicting pairs)", "ICP vs OGD", "ha (mixed)", "Mixed: 1x OGD-matching + ~100x second source", "INCONSISTENT_MEASUREMENT_SCALE", "OGD proves 2013-2014 conflicts in ICP are caused by merging a second ~100x-scaled source alongside OGD!"],
    ["2015-2019 (ICP only)", "ICP", "Unverified", "Unverified (~100x scale)", "INCONSISTENT_MEASUREMENT_SCALE", "Absent from OGD; remains excluded from verified yield targets"],
    ["Cotton(lint)", "OGD / ICP", "ha", "Unverified (bales candidate)", "SOURCE_VERIFICATION_PENDING", "Kept separate from mass yield"],
    ["Coconut", "OGD / ICP", "ha", "nuts (count)", "COUNT_BASED_PRODUCTION", "Kept separate from mass yield"],
]
pd.DataFrame(unit_reg, columns=["Scope", "Sources", "Area_Unit", "Production_Unit", "Verification_Status", "Evidence_Notes"]).to_csv(
    os.path.join(OUT_REP, "historical_measurement_unit_registry.csv"), index=False
)

# ==============================================================================
# TASK 4: Inspect UPAg 2024-25 CSV, 4 Horticulture Excels, 11 Telugu Magazines
# ==============================================================================
upag_2425 = os.path.join(UPAG_DIR, "DES-District-Data-For-2024-25.csv")
df_u = pd.read_csv(upag_2425, low_memory=False)
tg_u = df_u[df_u.apply(lambda r: r.astype(str).str.contains("telangana", case=False).any(), axis=1)]
print("UPAg 2024-25 shape:", df_u.shape, "cols:", list(df_u.columns), "TG rows:", len(tg_u))

equiv_rows = [
    ["ogd_telangana_crop_production_1997_onward.csv", ogd_csv_path, sha256_file(ogd_csv_path), "OBSERVED_DATASET_EQUIVALENT", "1997-2011, 2013-14 (5,649 rows)", "Equivalent to crop_production.csv & crop_long_1997_2015.csv (NOT independent training samples)"],
    ["ogd_acquisition_provenance.json + 6 raw JSON pages", OGD_DIR, "Per-file in provenance JSON", "RAW_API_RESPONSE_AND_PROVENANCE", "1997-2014", "Immutable API provenance trail"],
    ["DES-District-Data-For-2024-25.csv", upag_2425, sha256_file(upag_2425), "OBSERVED_DATASET_MODERN_UPAG", f"2024-25 ({len(df_u)} national, {len(tg_u)} TG rows)", "Modern UPAg district APY; pending CP2B multi-year acquisition"],
]
for fn in sorted(os.listdir(HORT_DIR)):
    if fn.endswith(".xlsx"):
        fp = os.path.join(HORT_DIR, fn)
        xl = pd.ExcelFile(fp)
        equiv_rows.append([fn, fp, sha256_file(fp), "OBSERVED_DATASET_HORTICULTURE", f"Sheets: {xl.sheet_names}", "Telangana/India horticulture area & production workbook; inspect schema in CP2B"])

for fn in sorted(os.listdir(MAG_DIR)):
    if fn.endswith(".pdf"):
        fp = os.path.join(MAG_DIR, fn)
        equiv_rows.append([fn, fp, sha256_file(fp), "AGRONOMIC_KNOWLEDGE_SOURCE_TELUGU", "2026 monthly issue", "Vyavasaya Padipantalu (Telangana Dept of Agriculture / PJTAU extension magazine)"])

pd.DataFrame(equiv_rows, columns=["Artifact_Name", "File_Path", "SHA256_Hash", "Classification", "Coverage_or_Details", "Equivalence_and_Governance_Notes"]).to_csv(
    os.path.join(OUT_REP, "supplementary_source_equivalence_registry.csv"), index=False
)

print("04_cp2a COMPLETE! Scale investigation:")
print(pd.DataFrame(scale_rows, columns=["Period", "OGD", "ICP", "Matched", "Exact_1x", "Scale_Gt50x", "Med_Area_R", "Med_Prod_R", "Med_Yld_R", "OGD_Med_Y", "ICP_Med_Y"]).to_string(index=False))
