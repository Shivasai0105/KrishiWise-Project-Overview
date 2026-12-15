"""
KrishiWise Phase 7 Checkpoint 2A — UPAg Measurement Clarification & Exception Audit
Script: 04c_upag_measurement_audit.py
Records user-provided lakh-based clarification separately from official metadata,
audits Cotton (lakh bales) & Sugarcane yield units, and flags zero-area/positive-yield rounding.
"""
import hashlib
import os
import sys
import numpy as np
import pandas as pd

_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _SCRIPTS_ROOT not in sys.path:
    sys.path.insert(0, _SCRIPTS_ROOT)

from config import DATASETS_ROOT, DATA_DIR

UPAG_CSV = os.path.join(DATA_DIR, "supplementary_observed", "crop_production", "raw", "upag", "DES-District-Data-For-2024-25.csv")
OUT_PROC = os.path.join(DATA_DIR, "supplementary_observed", "crop_production", "processed", "upag")
OUT_REP = os.path.join(DATASETS_ROOT, "reports", "phase7", "checkpoint2", "crop_production")
os.makedirs(OUT_PROC, exist_ok=True)
os.makedirs(OUT_REP, exist_ok=True)

df = pd.read_csv(UPAG_CSV, low_memory=False)
tg = df[df["State"].astype(str).str.strip().str.upper() == "TELANGANA"].copy()

# Check zero-area / positive-yield rounding effects
tg["area_raw_lakh_ha"] = pd.to_numeric(tg["Area-2024-25"], errors="coerce")
tg["prod_raw_lakh_units"] = pd.to_numeric(tg["Production-2024-25"], errors="coerce")
tg["yield_raw_reported"] = pd.to_numeric(tg["Yield-2024-25"], errors="coerce")

tg["rounded_zero_area_positive_yield_flag"] = (tg["area_raw_lakh_ha"] == 0) & (tg["yield_raw_reported"] > 0)
tg["calc_prod_div_area_x1000"] = np.where(tg["area_raw_lakh_ha"] > 0, (tg["prod_raw_lakh_units"] / tg["area_raw_lakh_ha"]) * 1000.0, np.nan)
tg["ratio_reported_vs_calc"] = np.where(tg["calc_prod_div_area_x1000"] > 0, tg["yield_raw_reported"] / tg["calc_prod_div_area_x1000"], np.nan)

# Crop-specific exception check across Telangana (and national if needed)
crop_diag = []
for crop_name, g in tg.groupby("Crop"):
    pos = g[g["area_raw_lakh_ha"] > 0]
    med_r = float(pos["ratio_reported_vs_calc"].median()) if len(pos) and pos["ratio_reported_vs_calc"].notna().any() else np.nan
    c_u = str(crop_name).strip().upper()
    if "COTTON" in c_u:
        exc = "COTTON_LAKH_BALES_EXCEPTION (170kg/bale candidate; ratio ~5.88x)"
    elif "SUGARCANE" in c_u:
        exc = "SUGARCANE_YIELD_UNIT_CHECK"
    else:
        exc = "STANDARD_LAKH_TONNES_AND_KG_HA_CANDIDATE"
    crop_diag.append([
        crop_name, len(g), int((g["area_raw_lakh_ha"] == 0).sum()),
        int(g["rounded_zero_area_positive_yield_flag"].sum()),
        float(pos["yield_raw_reported"].median()) if len(pos) else np.nan,
        med_r, exc,
    ])

df_cdiag = pd.DataFrame(crop_diag, columns=[
    "Crop", "TG_Rows", "Zero_Area_Rows", "Zero_Area_Positive_Yield_Rows",
    "Median_Reported_Yield", "Median_Ratio_Reported_vs_ProdDivAreaX1000", "Unit_Exception_Classification"
])
df_cdiag.to_csv(os.path.join(OUT_REP, "upag_crop_unit_exception_audit.csv"), index=False)

# Standardized candidate table preserving raw values + separated provenance
is_cotton = tg["Crop"].astype(str).str.upper().str.contains("COTTON")
is_cane = tg["Crop"].astype(str).str.upper().str.contains("SUGARCANE")

tg["area_ha_candidate"] = tg["area_raw_lakh_ha"] * 100000.0
tg["production_tonnes_candidate"] = np.where(~is_cotton, tg["prod_raw_lakh_units"] * 100000.0, np.nan)
tg["production_unit_candidate"] = np.where(is_cotton, "lakh_bales_excluded_from_tonnes", "tonnes_candidate_x100000")
tg["yield_kg_ha_reported"] = tg["yield_raw_reported"]
tg["yield_t_ha_from_reported"] = np.where(~is_cane, tg["yield_raw_reported"] / 1000.0, np.nan)
tg["unit_provenance_status"] = "USER_CLARIFICATION_PENDING_OFFICIAL_METADATA"

out_pq = os.path.join(OUT_PROC, "upag_telangana_2024_25_standardized_candidate.parquet")
tg.to_parquet(out_pq, index=False)

n_zero_pos = int(tg["rounded_zero_area_positive_yield_flag"].sum())
with open(os.path.join(OUT_REP, "upag_measurement_clarification_report.md"), "w", encoding="utf-8") as f:
    f.write(f"""# KrishiWise — UPAg Measurement Clarification & Exception Audit (`2024-25`)

- **Provenance Separation:** All conversions below are recorded under **`USER_CLARIFICATION_PENDING_OFFICIAL_METADATA`** (provided by user clarification, kept separate from independently verified official DES/UPAg metadata documentation).
- **Standardized Candidate Conversions (`DES-District-Data-For-2024-25.csv`, `{len(tg):,}` Telangana rows):**
  - `Area`: `Area-2024-25` (lakh ha) × `100,000` → `area_ha_candidate` (ha).
  - `Production` (non-Cotton mass crops): `Production-2024-25` (lakh tonnes) × `100,000` → `production_tonnes_candidate` (tonnes).
  - `Yield`: `Yield-2024-25` preserved as `yield_kg_ha_reported` (`kg/ha`), and divided by `1,000` → `yield_t_ha_from_reported` (`t/ha`) for non-Sugarcane crops.
- **Crop-Specific Exceptions (`upag_crop_unit_exception_audit.csv`):**
  - **Cotton:** Excluded from `production_tonnes_candidate` (lakh bales reporting; `1000 / 170 ≈ 5.882` ratio between `kg/ha` yield and `bales/ha`).
  - **Sugarcane:** Flagged for explicit yield-unit check (`yield_t_ha_from_reported` kept `NaN` until cane yield unit `kg/ha` vs `t/ha` is confirmed).
- **Zero-Area / Positive-Yield Rounding (`{n_zero_pos}` Telangana rows):**
  - `{n_zero_pos}` rows have `Area-2024-25 == 0.00` (rounded below `0.005` lakh ha = `500` ha) alongside positive `Yield-2024-25 > 0`. Flagged via `rounded_zero_area_positive_yield_flag=True` and **never** interpreted as confirmed absence of cultivation.
""")

print(f"UPAg audit COMPLETE! TG rows={len(tg)} | ZeroArea+PosYield={n_zero_pos}")
print(df_cdiag[df_cdiag["Crop"].str.contains("Cotton|Sugarcane|Rice|Maize", case=False)].to_string(index=False))
