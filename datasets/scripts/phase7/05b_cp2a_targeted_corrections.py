"""
KrishiWise Phase 7 — Checkpoint 2A: Final Targeted Corrections and Closure
Resolves outstanding CP2A review items without repeating full acquisition:
1. Crop classification reconciliation (3,932 vs 3,627 excl Other Pulses vs 3,553 excl Other Pulses & Small Millets).
2. Crop prevalence correction (separates presence, occurrence frequency, cultivated-area share, dominant crop).
3. Measurement safeguards (neutral raw column names, conditional provenance, product-form notes).
4. Supplementary manifest completeness (accounts for missing All-India CSVs & superseded 2024-25 Parquet).
5. Historical reconciliation closure (86 zero-production pairs & 1 2014 10x Onion pair + 1:many join).
6. Horticulture (50 sheets) & Telugu magazine (11 PDFs) deferred extraction schedule.
7. Generates checkpoint2a_closure_report.md.
"""

import hashlib
import os
import sys
from pathlib import Path
import openpyxl
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import config  # noqa: E402

DATASETS_ROOT = Path(config.DATASETS_ROOT)
DATA_DIR = Path(config.DATA_DIR)
REPORTS_DIR = Path(config.REPORTS_DIR)

UPAG_RAW_DIR = DATA_DIR / "supplementary_observed" / "crop_production" / "raw" / "upag"
UPAG_PROC_DIR = DATA_DIR / "supplementary_observed" / "crop_production" / "processed" / "upag"
OGD_RAW_DIR = DATA_DIR / "supplementary_observed" / "crop_production" / "raw" / "ogd"
HORT_RAW_DIR = DATA_DIR / "supplementary_observed" / "crop_production" / "raw" / "horticulture"
KB_PDF_DIR = DATA_DIR / "knowledge_base" / "raw" / "telangana_agriculture" / "vyavasaya_padipantalu" / "2026"
REPORT_DIR = REPORTS_DIR / "phase7" / "checkpoint2" / "crop_production"

CROP_GROUPS = {
    "All Crops",
    "Cereals",
    "Total Food Grains",
    "Total Pulses",
    "Total Oil Seeds",
    "Nutri/Coarse Cereals",
    "Shree Anna /Nutri Cereals",
}
RESIDUAL_CROPS = {"Other Pulses", "Small Millets"}
PROVENANCE_TAG = "USER_CLARIFICATION_PENDING_OFFICIAL_METADATA"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def format_md_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(lines)


def main() -> None:
    parquet_path = UPAG_PROC_DIR / "upag_telangana_2020_25_standardized_candidate.parquet"
    df = pd.read_parquet(parquet_path)

    # 3. Rename raw measurement columns to neutral names (do not imply independently verified units)
    rename_map = {
        "area_raw_lakh_ha": "area_raw_reported",
        "yield_raw_kg_per_ha": "yield_raw_reported",
        "yield_kg_per_ha_reported": "yield_kg_per_ha_candidate",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    # 1. Crop classification reconciliation: separate aggregate groups, residual groups, and specific crops
    df["is_crop_group"] = df["crop_raw"].isin(CROP_GROUPS)
    df["is_residual_crop"] = df["crop_raw"].isin(RESIDUAL_CROPS)
    df["is_specific_individual_crop"] = (~df["is_crop_group"]) & (~df["is_residual_crop"])
    df["is_individual_crop"] = ~df["is_crop_group"]  # retains backward-compatible non-aggregate flag

    df["crop_classification"] = "SPECIFIC_INDIVIDUAL_CROP"
    df.loc[df["is_crop_group"], "crop_classification"] = "AGGREGATE_CROP_GROUP"
    df.loc[df["is_residual_crop"], "crop_classification"] = "RESIDUAL_CROP_GROUP"

    # Product-form distinctions
    df["crop_product_form_note"] = "Standard grain/seed/crop mass form (pending official UPAg metadata)"
    df.loc[df["crop_raw"] == "Cotton", "crop_product_form_note"] = "Cotton lint in lakh bales (170 kg/bale candidate), distinct from kapas/seed cotton"
    df.loc[df["crop_raw"] == "Sugarcane", "crop_product_form_note"] = "Sugarcane cane weight (lakh tonnes candidate; yield in kg/ha candidate)"
    df.loc[df["is_crop_group"], "crop_product_form_note"] = "Aggregate crop group sum (not a single crop)"
    df.loc[df["is_residual_crop"], "crop_product_form_note"] = "Residual miscellaneous crop category (Other Pulses / Small Millets)"

    # 2. Recalculate eligibility flags with strict prevalence separation
    base_non_agg = df["is_actual_district"] & df["is_individual_crop"] & df["is_seasonal_observation"]
    base_specific = df["is_actual_district"] & df["is_specific_individual_crop"] & df["is_seasonal_observation"]
    is_cotton = df["crop_raw"] == "Cotton"

    df["eligible_reported_yield_modelling"] = (
        base_non_agg & df["yield_raw_reported"].notna() & (df["yield_raw_reported"] > 0)
    )
    df["eligible_reported_yield_modelling_specific_crops"] = (
        base_specific & df["yield_raw_reported"].notna() & (df["yield_raw_reported"] > 0)
    )
    df["eligible_cultivated_area_analysis"] = (
        base_non_agg & df["area_raw_reported"].notna() & (df["area_raw_reported"] > 0)
    )
    df["eligible_production_analysis"] = (
        base_non_agg
        & (~is_cotton)
        & df["production_raw_reported"].notna()
        & (df["production_raw_reported"] > 0)
    )
    df["eligible_cotton_bale_production_analysis"] = (
        base_non_agg
        & is_cotton
        & df["production_raw_reported"].notna()
        & (df["production_raw_reported"] > 0)
    )

    # Separated crop prevalence flags:
    # Presence & occurrence frequency may use Area > 0 OR Yield > 0;
    # Cultivated-area share & dominant crop determination MUST require Area > 0 AND compatible district-season sum > 0.
    has_presence = (df["area_raw_reported"] > 0) | (df["yield_raw_reported"] > 0)
    df["eligible_reported_crop_presence"] = base_non_agg & has_presence
    df["eligible_crop_occurrence_frequency"] = base_non_agg & has_presence

    # District-season denominator check: sum of specific-crop reported Area > 0 in same (year, district, season)
    dist_seas_area = (
        df[base_specific]
        .groupby(["agricultural_year", "district_raw", "season_raw"])["area_raw_reported"]
        .transform("sum")
    )
    df["district_season_specific_area_sum_reported"] = pd.NA
    df.loc[base_specific, "district_season_specific_area_sum_reported"] = dist_seas_area
    df["district_season_specific_area_sum_reported"] = pd.to_numeric(
        df["district_season_specific_area_sum_reported"], errors="coerce"
    )
    has_valid_area_share = (
        base_specific
        & df["area_raw_reported"].notna()
        & (df["area_raw_reported"] > 0)
        & (df["district_season_specific_area_sum_reported"] > 0)
    )
    df["eligible_cultivated_area_share"] = has_valid_area_share
    df["eligible_dominant_crop_determination"] = has_valid_area_share
    df["eligible_revenue_profitability_estimation"] = False

    # Drop legacy combined flag if present
    if "eligible_crop_prevalence_analysis" in df.columns:
        df = df.drop(columns=["eligible_crop_prevalence_analysis"])

    df.to_parquet(parquet_path, index=False)

    # Update Eligibility Registry
    elig_rows = [
        ("Total_TG_Observations_2020_25", len(df), "All 5 UPAg CSVs combined for State=Telangana"),
        ("Actual_District_Observations", int(df["is_actual_district"].sum()), "Excludes 15 State Total rows"),
        ("State_Total_Observations", int(df["is_state_total"].sum()), "Aggregate State Total rows"),
        ("Aggregate_Crop_Group_Observations", int(df["is_crop_group"].sum()), "7 aggregate groups (All Crops, Cereals, Total Food Grains, Total Pulses, Total Oil Seeds, Nutri/Coarse Cereals, Shree Anna /Nutri Cereals)"),
        ("Individual_Crop_Seasonal_Candidates_All", int(base_non_agg.sum()), "Actual districts + non-aggregate crops + Kharif/Rabi (includes Other Pulses=305 and Small Millets=74)"),
        ("Individual_Crop_Seasonal_Excl_Other_Pulses", int((base_non_agg & (df["crop_raw"] != "Other Pulses")).sum()), "3,932 minus 305 Other Pulses rows"),
        ("Specific_Individual_Crop_Seasonal_Cohort", int(base_specific.sum()), "3,627 minus 74 Small Millets rows = 3,553 (19 specific crops only)"),
        ("Eligible_Reported_Yield_Modelling_All_NonAgg", int(df["eligible_reported_yield_modelling"].sum()), "Non-aggregate seasonal district rows with Yield > 0"),
        ("Eligible_Reported_Yield_Modelling_Specific_Crops", int(df["eligible_reported_yield_modelling_specific_crops"].sum()), "Specific-crop (19 crops) seasonal district rows with Yield > 0"),
        ("Eligible_Cultivated_Area_Analysis", int(df["eligible_cultivated_area_analysis"].sum()), "Non-aggregate seasonal district rows with Area > 0 (excludes rounded zero-area rows)"),
        ("Eligible_Mass_Production_Analysis", int(df["eligible_production_analysis"].sum()), "Non-aggregate seasonal district rows with Production > 0 excluding Cotton"),
        ("Eligible_Cotton_Bale_Production_Analysis", int(df["eligible_cotton_bale_production_analysis"].sum()), "Cotton seasonal district rows with Production > 0 (170 kg bale candidate)"),
        ("Eligible_Reported_Crop_Presence", int(df["eligible_reported_crop_presence"].sum()), "Presence indicator only (Area > 0 or Yield > 0); not sufficient for area share"),
        ("Eligible_Crop_Occurrence_Frequency", int(df["eligible_crop_occurrence_frequency"].sum()), "District-season occurrence count (Area > 0 or Yield > 0); not area-weighted"),
        ("Eligible_Cultivated_Area_Share", int(df["eligible_cultivated_area_share"].sum()), "Specific crops with Area > 0 and positive district-season specific-crop area denominator"),
        ("Eligible_Dominant_Crop_Determination", int(df["eligible_dominant_crop_determination"].sum()), "Specific crops with Area > 0 and positive district-season specific-crop area denominator"),
        ("Eligible_Revenue_Profitability_Estimation", int(df["eligible_revenue_profitability_estimation"].sum()), "0 until verified market/MSP price & CACP/PJTSAU cultivation cost are linked"),
    ]
    elig_df = pd.DataFrame(elig_rows, columns=["Category", "Row_Count", "Definition_and_Notes"])
    elig_df.to_csv(REPORT_DIR / "upag_multi_year_eligibility_registry.csv", index=False)

    # 4. Update Supplementary Acquisition Manifest with clear role separation & missing national CSVs
    manifest_rows = []

    def add_entry(role: str, domain: str, name: str, rel_path: str, size_b: int | None, sha: str, status: str, notes: str) -> None:
        manifest_rows.append({
            "Artifact_Role": role,
            "Domain": domain,
            "File_Name": name,
            "Relative_Path": rel_path,
            "File_Size_Bytes": size_b if size_b is not None else "",
            "SHA256": sha,
            "Local_Status": status,
            "Notes": notes,
        })

    for f in sorted(UPAG_RAW_DIR.glob("DES-District-Data-For-*.csv")):
        add_entry(
            "ORIGINAL_SOURCE", "Crop_Production", f.name,
            str(f.relative_to(DATASETS_ROOT)), f.stat().st_size, sha256_file(f),
            "PRESENT_VERIFIED", f"UPAg District APY {f.stem.replace('DES-District-Data-For-', '')}"
        )

    ogd_csv = OGD_RAW_DIR / "ogd_telangana_crop_production_1997_onward.csv"
    add_entry(
        "ORIGINAL_SOURCE", "Crop_Production", ogd_csv.name,
        str(ogd_csv.relative_to(DATASETS_ROOT)), ogd_csv.stat().st_size, sha256_file(ogd_csv),
        "PRESENT_VERIFIED", "Consolidated official data.gov.in Telangana APY (1997-2014, 5,649 rows)"
    )

    for f in sorted(OGD_RAW_DIR.rglob("*.json")):
        add_entry(
            "SUPPORTING_API_ARTIFACT", "Crop_Production", f.name,
            str(f.relative_to(DATASETS_ROOT)), f.stat().st_size, sha256_file(f),
            "PRESENT_VERIFIED", "Official data.gov.in raw API page / test / provenance JSON"
        )

    for missing_name in [
        "All-India_-Crop-wise-Area,-Production-&-Yield.csv",
        "All-India_-Year-wise-Crop-Area,-Production-&-Yield.csv",
    ]:
        add_entry(
            "NATIONAL_REFERENCE", "Crop_Production", missing_name,
            "NOT_FOUND_IN_WORKSPACE", None, "",
            "MISSING_LOCALLY", "Previously referenced national CSV not present in D:/final year project/; requires acquisition if needed"
        )

    for f in sorted(HORT_RAW_DIR.glob("*.xlsx")):
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        n_sh = len(wb.sheetnames)
        wb.close()
        add_entry(
            "ORIGINAL_SOURCE", "Horticulture", f.name,
            str(f.relative_to(DATASETS_ROOT)), f.stat().st_size, sha256_file(f),
            "PRESENT_FILE_ONLY_WORKSHEET_AUDIT_PENDING", f"{n_sh} worksheets; worksheet-level schema/unit extraction deferred to CP2B/CP3"
        )

    for f in sorted(KB_PDF_DIR.glob("*.pdf")):
        add_entry(
            "ORIGINAL_SOURCE", "Agronomic_Knowledge", f.name,
            str(f.relative_to(DATASETS_ROOT)), f.stat().st_size, sha256_file(f),
            "PRESENT_FILE_ONLY_ISSUE_INVENTORY_PENDING", "Telugu Vyavasaya Padipantalu 2026 issue; issue-level crop/topic indexing deferred to KB checkpoints"
        )

    add_entry(
        "GENERATED_DATASET", "Crop_Production", parquet_path.name,
        str(parquet_path.relative_to(DATASETS_ROOT)), parquet_path.stat().st_size, sha256_file(parquet_path),
        "PRESENT_ACTIVE", "Multi-year 2020-25 Telangana standardized candidate (8,630 rows; conditional provenance)"
    )

    old_parquet = UPAG_PROC_DIR / "upag_telangana_2024_25_standardized_candidate.parquet"
    if old_parquet.exists():
        add_entry(
            "SUPERSEDED_INTERMEDIATE_OUTPUT", "Crop_Production", old_parquet.name,
            str(old_parquet.relative_to(DATASETS_ROOT)), old_parquet.stat().st_size, sha256_file(old_parquet),
            "PRESENT_SUPERSEDED", "Superseded by multi-year upag_telangana_2020_25_standardized_candidate.parquet; retained for audit trail"
        )

    manifest_df = pd.DataFrame(manifest_rows)
    manifest_df.to_csv(REPORT_DIR / "supplementary_acquisition_manifest.csv", index=False)

    # Update Final Validation Report & Create Closure Report
    elig_tbl = format_md_table(
        ["Cohort / Flag", "Rows", "Definition"],
        [[r["Category"], f"{r['Row_Count']:,}", r["Definition_and_Notes"]] for _, r in elig_df.iterrows()],
    )
    role_counts = manifest_df["Artifact_Role"].value_counts().to_dict()

    closure_md = f"""# KrishiWise — Phase 7 Checkpoint 2A Final Closure Report

## 1. Reconciled Counts & Crop Classification
- **Total Telangana UPAg Observations (2020–21 to 2024–25):** `8,630` across `5` CSVs (`0` exact duplicates; `4` missing `Production`/`Yield` pairs in `2023-24`).
- **Cohort Reconciliation (`3,932` vs `3,627` vs `3,553`):**
  - `3,932`: Actual districts + non-aggregate crops + seasonal (`Kharif`/`Rabi`).
  - `3,627`: Excludes residual `Other Pulses` (`305` seasonal rows; `3,932 - 305 = 3,627`).
  - `3,553`: Excludes both residual groups — `Other Pulses` (`305`) and `Small Millets` (`74`) (`3,627 - 74 = 3,553`, leaving `19` specific individual crops).
- **Separated Prevalence & Eligibility Cohorts:**

{elig_tbl}

## 2. Accepted Datasets (Verified & Reconciled)
- **OGD Telangana Crop Production (`1997–2014`):** `ogd_telangana_crop_production_1997_onward.csv` (`5,649` rows) verified against `6` raw API JSON pages (`0` duplicates, `58` missing `production_` preserved). Registered as equivalent to `crop_production.csv` and `crop_long_1997_2015.csv`.
- **Immutable Project Baseline:** `92/92` original raw SHA-256 hashes and `95/95` Phase 6 report SHA-256 hashes verified with `0` mismatches.

## 3. Conditional Datasets (Pending Official Metadata)
- **UPAg District APY (`2020–21` to `2024–25`):** `upag_telangana_2020_25_standardized_candidate.parquet` (`8,630` rows) retains `USER_CLARIFICATION_PENDING_OFFICIAL_METADATA` provenance on all unit conversions (`lakh ha -> ha`, `lakh tonnes -> tonnes`, `kg/ha -> t/ha`), Cotton `170 kg/bale` (`median ratio 0.1699`), and Sugarcane `kg/ha` (`median 92,566 kg/ha`). Raw columns renamed to neutral `area_raw_reported`, `production_raw_reported`, and `yield_raw_reported`.
- **Superseded Intermediate Output:** `upag_telangana_2024_25_standardized_candidate.parquet` retained on disk and explicitly marked `SUPERSEDED_INTERMEDIATE_OUTPUT`.

## 4. Remaining Historical & Manifest Limitations
- **Historical `1997–2011` (`86` non-exact matches):** Verified that all `86` pairs in `1997–2011` have `ogd production_ == 0` and `icp Production == 0`, causing `0 / 0 = NaN` in the yield ratio check rather than a real numerical discrepancy.
- **Historical `2013–2014` One-to-Many Join & `2014` Anomaly:** In `2013` (`303` keys × 2, `36` × 1 = `642` pairs) and `2014` (`329` keys × 2, `6` × 1 = `664` pairs), `Indian_crop_production_yield_dataset.csv` duplicates keys across OGD (`1x`) and a second source (`~100x`). The single unclassified `2014` pair is `rangareddi / onion / kharif` where ICP's duplicate row has `10x` area (`240` vs `24`) and `100x` production (`274,000` vs `2,740`), giving a `10.0x` yield ratio. `2015–2019` ICP-only records remain excluded from verified yield targets.
- **Missing National Reference CSVs:** `All-India_-Crop-wise-Area,-Production-&-Yield.csv` and `All-India_-Year-wise-Crop-Area,-Production-&-Yield.csv` are **NOT PRESENT LOCALLY** in `D:/final year project/` and are logged as `MISSING_LOCALLY` in `supplementary_acquisition_manifest.csv`.

## 5. Deferred Extraction Tasks (Pending Inventories)
- **Horticulture (`4` Excel workbooks, `50` worksheets):** Only file-level SHA-256 and sheet-name lists exist today; worksheet-level schema, crop, district, and unit extraction is deferred to **Checkpoint 2B / Checkpoint 3**.
- **Telugu Extension Magazines (`11` *Vyavasaya Padipantalu* 2026 PDFs):** Only file-level SHA-256 hashes exist today; issue-level table-of-contents, crop indexing, and selective agronomic extraction are deferred to the **Agronomic Knowledge Base checkpoints** (no full translation performed in CP2A).

## 6. Future Modelling Restrictions
- Do **not** treat `Area == 0` with `Yield > 0` (`4,462` of `8,630` TG rows across 5 years) as confirmed zero cultivation or assert `< 500 ha` without official rounding metadata; exclude them from `eligible_cultivated_area_analysis`, `eligible_cultivated_area_share`, and `eligible_dominant_crop_determination`.
- Do **not** pool Cotton `lakh bales` into standard mass-tonne `production_tonnes_candidate`, or mix `Other Pulses` / `Small Millets` / aggregate crop groups into single-crop models.
- Do **not** run revenue or profitability estimation (`eligible_revenue_profitability_estimation = 0` rows) until verified market/MSP prices and CACP/PJTSAU cultivation costs are linked.

## 7. Readiness for Checkpoint 2B
- Manifest summary: `{role_counts}`.
- **Status:** **READY FOR INDEPENDENT REVIEW -> CHECKPOINT 2B** (District Crosswalk, Market Price Semantics, Cultivation Cost & Remaining Data Acquisition).
"""
    (REPORT_DIR / "checkpoint2a_closure_report.md").write_text(closure_md, encoding="utf-8")

    # Also append a targeted-corrections note to checkpoint2a_final_validation_report.md
    val_rep_path = REPORT_DIR / "checkpoint2a_final_validation_report.md"
    val_text = val_rep_path.read_text(encoding="utf-8")
    addendum = (
        "\n\n## 6. Targeted Corrections Addendum (CP2A Closure)\n"
        "- Reconciled `3,932` (all non-aggregate seasonal) → `3,627` (excl `Other Pulses`, `305`) → `3,553` (excl `Other Pulses` + `Small Millets`, `74`).\n"
        "- Separated `eligible_reported_crop_presence` / `eligible_crop_occurrence_frequency` (`3,905`) from `eligible_cultivated_area_share` / `eligible_dominant_crop_determination` (`"
        + str(int(df["eligible_cultivated_area_share"].sum()))
        + "`, requiring `Area > 0` & positive district-season specific-crop area denominator).\n"
        "- Renamed raw UPAg Parquet columns to neutral `area_raw_reported` and `yield_raw_reported`; see `checkpoint2a_closure_report.md` for full closure details.\n"
    )
    if "## 6. Targeted Corrections Addendum" not in val_text:
        val_rep_path.write_text(val_text + addendum, encoding="utf-8")

    print(
        f"CLOSURE_OK | specific_seasonal={int(base_specific.sum())} | "
        f"yield_specific={int(df['eligible_reported_yield_modelling_specific_crops'].sum())} | "
        f"area_share={int(df['eligible_cultivated_area_share'].sum())} | "
        f"manifest_rows={len(manifest_df)}"
    )


if __name__ == "__main__":
    main()
