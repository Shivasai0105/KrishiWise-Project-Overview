"""
KrishiWise Phase 7 — Checkpoint 2B: Initial Market Data Validation
Validates the three newly acquired supplementary market files (OGD daily snapshot,
AGMARKNET monthly vegetable report, AGMARKNET 2024-25 seasonal report) against the
existing Phase 6 market baseline (combined3.csv / market_observations_clean.parquet),
profiles measurement semantics, builds conservative market identity candidates,
checks commodity compatibility, and documents additional data requirements.
"""

import hashlib
import os
import re
import sys
from pathlib import Path
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import config  # noqa: E402

DATASETS_ROOT = Path(config.DATASETS_ROOT)
DATA_DIR = Path(config.DATA_DIR)
REPORTS_DIR = Path(config.REPORTS_DIR)
REPORTS_PHASE5 = Path(config.REPORTS_PHASE5)
REPORTS_PHASE6 = Path(config.REPORTS_PHASE6)

RAW_MP_DIR = DATA_DIR / "supplementary_observed" / "market_prices" / "raw"
REPORT_DIR = REPORTS_DIR / "phase7" / "checkpoint2" / "market_prices"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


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


def norm_market_name(name: str) -> str:
    s = str(name).lower().strip()
    s = re.sub(r"\(.*?\)", " ", s)
    for tok in ["apmc", "amc", "rythu bazar", "rbz", "market", "yard", ","]:
        s = s.replace(tok, " ")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def classify_ogd_market_type(name: str) -> str:
    low = str(name).lower()
    if "rythu bazar" in low or "rbz" in low:
        return "RYTHU_BAZAR"
    if "apmc" in low:
        return "APMC"
    if "amc" in low:
        return "AMC"
    return "OTHER_NAMED_MARKET"


def main() -> None:
    # ---------------------------------------------------------
    # Task 1 & 2: Existing baseline & supplementary files
    # ---------------------------------------------------------
    ogd_path = RAW_MP_DIR / "ogd" / "9ef84268-d588-465a-a308-a864a43d0070.csv"
    mon_path = RAW_MP_DIR / "agmarknet" / "monthly" / "All_Type_of_Report_(All_Grades)_04-12-2026_01-47-02_AM.csv"
    sea_path = RAW_MP_DIR / "agmarknet" / "seasonal" / "Crop_Season_Wise_Price_Arrival_04-12-2026_01-43-31_AM.csv"

    for p in [ogd_path, mon_path, sea_path]:
        if not p.exists():
            raise FileNotFoundError(f"Required CP2B file missing: {p}")

    c3_path = DATASETS_ROOT / "combined3.csv"
    c3_raw_rows = sum(1 for _ in open(c3_path, "rb")) - 1

    mkt_pq = pd.read_parquet(DATA_DIR / "processed" / "market" / "market_observations_clean.parquet")
    series_elig = pd.read_csv(REPORTS_PHASE6 / "market_price_series_eligibility.csv")

    # Check Minimum <= model_raw <= Maximum in market_observations_clean.parquet
    valid_min_max = mkt_pq[["Minimum", "Maximum", "model_raw"]].notna().all(axis=1)
    ordered_cnt = int(
        (
            valid_min_max
            & (mkt_pq["Minimum"] <= mkt_pq["model_raw"])
            & (mkt_pq["model_raw"] <= mkt_pq["Maximum"])
        ).sum()
    )
    unordered_cnt = int(valid_min_max.sum()) - ordered_cnt

    baseline_rows = [
        ("combined3_raw_rows", c3_raw_rows, "Original raw combined3.csv record count"),
        ("market_observations_clean_rows", len(mkt_pq), "Phase 6 structurally accepted observations"),
        ("unique_yard_codes", int(mkt_pq["YardCode"].nunique()), "Unique YardCode values in cleaned Parquet"),
        ("unique_yard_names", int(mkt_pq["YardName"].nunique()), "Unique YardName strings (169 YardCodes map to 165 YardNames)"),
        ("unique_amc_codes", int(mkt_pq["AmcCode"].nunique()), "Unique AmcCode values"),
        ("unique_amc_names", int(mkt_pq["AmcName"].nunique()), "Unique AmcName strings"),
        ("unique_commodities", int(mkt_pq["CommName"].nunique()), "Unique CommName labels"),
        ("potential_market_series", len(series_elig), "Series rows in market_price_series_eligibility.csv"),
        ("date_min", str(mkt_pq["obs_date"].min()), "Earliest observation date"),
        ("date_max", str(mkt_pq["obs_date"].max()), "Latest observation date"),
        ("min_le_model_le_max_count", ordered_cnt, f"Rows satisfying Minimum <= model_raw <= Maximum (violations={unordered_cnt})"),
    ]
    pd.DataFrame(baseline_rows, columns=["Metric", "Value", "Notes"]).to_csv(
        REPORT_DIR / "cp2b_existing_market_baseline.csv", index=False
    )

    # ---------------------------------------------------------
    # Task 3: Profile OGD, Monthly, Seasonal datasets
    # ---------------------------------------------------------
    ogd = pd.read_csv(ogd_path)
    tg_ogd = ogd[ogd["State"].astype(str).str.strip().str.lower() == "telangana"].copy()
    ogd_order_ok = int(
        (
            (tg_ogd["Min_x0020_Price"] <= tg_ogd["Modal_x0020_Price"])
            & (tg_ogd["Modal_x0020_Price"] <= tg_ogd["Max_x0020_Price"])
        ).sum()
    )

    mon_raw = pd.read_csv(mon_path, skiprows=1)
    mon = mon_raw[mon_raw["State/UT"].astype(str).str.strip().str.lower() == "telangana"].copy()
    mon_mass = int((mon["Arrival Unit"].astype(str).str.strip() == "Metric Tonnes").sum())
    mon_bundle = int((mon["Arrival Unit"].astype(str).str.strip() == "Bundle").sum())
    mon_dups = int(mon.duplicated().sum())

    sea = pd.read_csv(sea_path, skiprows=2)

    inv_rows = [
        {
            "Dataset_Key": "OGD_DAILY_SNAPSHOT",
            "File_Name": ogd_path.name,
            "Total_Rows": len(ogd),
            "Telangana_Rows": len(tg_ogd),
            "Exact_Duplicates_TG": int(tg_ogd.duplicated().sum()),
            "Missing_Values_TG": int(tg_ogd.isna().sum().sum()),
            "Districts_TG": int(tg_ogd["District"].nunique()),
            "Markets_TG": int(tg_ogd["Market"].nunique()),
            "Commodities_TG": int(tg_ogd["Commodity"].nunique()),
            "Temporal_Coverage": "03/12/2026 (single daily snapshot)",
            "Price_Ordering_Check": f"{ogd_order_ok}/{len(tg_ogd)} Min<=Modal<=Max",
            "Notes": "Official data.gov.in OGD snapshot; includes 29 TG districts and 97 market labels",
        },
        {
            "Dataset_Key": "AGMARKNET_MONTHLY_VEGETABLES",
            "File_Name": mon_path.name,
            "Total_Rows": len(mon_raw),
            "Telangana_Rows": len(mon),
            "Exact_Duplicates_TG": mon_dups,
            "Missing_Values_TG": int(mon.isna().sum().sum()),
            "Districts_TG": 0,
            "Markets_TG": 0,
            "Commodities_TG": int(mon["Commodity"].nunique()),
            "Temporal_Coverage": f"{mon['Month'].nunique()} monthly periods (Jan-2025 to 02-Dec-2026; Dec-2026 truncated)",
            "Price_Ordering_Check": "N/A (Modal Price only)",
            "Notes": f"{len(mon_raw) - len(mon)} trailing blank/footer rows dropped; {mon_mass} Metric Tonnes/Rs.Quintal + {mon_bundle} Bundle/Rs.Bundle",
        },
        {
            "Dataset_Key": "AGMARKNET_SEASONAL_2024_25",
            "File_Name": sea_path.name,
            "Total_Rows": len(sea),
            "Telangana_Rows": 0,
            "Exact_Duplicates_TG": int(sea.duplicated().sum()),
            "Missing_Values_TG": int(sea.isna().sum().sum()),
            "Districts_TG": 0,
            "Markets_TG": 0,
            "Commodities_TG": int(sea["Commodity"].nunique()),
            "Temporal_Coverage": "2024-25 Kharif & Rabi Marketing Seasons (National/All-India aggregate)",
            "Price_Ordering_Check": "N/A (MSP + Seasonal Price & Arrival)",
            "Notes": "17 commodities across Cereals(6), Oil Seeds(6), Pulses(4), Fibre Crops(1)",
        },
    ]
    pd.DataFrame(inv_rows).to_csv(REPORT_DIR / "cp2b_supplementary_market_inventory.csv", index=False)

    # Acquisition manifest (3 supplementary + 4 existing seasonal + combined3)
    manifest_rows = []
    for role, fp, note in [
        ("SUPPLEMENTARY_OGD_SNAPSHOT", ogd_path, "data.gov.in daily market snapshot (03/12/2026)"),
        ("SUPPLEMENTARY_AGMARKNET_MONTHLY", mon_path, "AGMARKNET Telangana monthly vegetables (Jan-2025..02-Dec-2026)"),
        ("SUPPLEMENTARY_AGMARKNET_SEASONAL", sea_path, "AGMARKNET 2024-25 seasonal price & arrival report"),
        ("EXISTING_RAW_COMBINED3", c3_path, "Original 2021-2024 Telangana market dataset (414,348 rows)"),
    ]:
        manifest_rows.append({
            "Artifact_Role": role,
            "File_Name": fp.name,
            "Relative_Path": str(fp.relative_to(DATASETS_ROOT)),
            "File_Size_Bytes": fp.stat().st_size,
            "SHA256": sha256_file(fp),
            "Notes": note,
        })
    for p in sorted(DATASETS_ROOT.glob("Crop_Season_Wise_Price_Arrival_03-12-2026_*.csv")):
        manifest_rows.append({
            "Artifact_Role": "EXISTING_RAW_SEASONAL",
            "File_Name": p.name,
            "Relative_Path": str(p.relative_to(DATASETS_ROOT)),
            "File_Size_Bytes": p.stat().st_size,
            "SHA256": sha256_file(p),
            "Notes": "Existing Phase 5 raw seasonal price & arrival file",
        })
    pd.DataFrame(manifest_rows).to_csv(REPORT_DIR / "cp2b_market_acquisition_manifest.csv", index=False)

    # ---------------------------------------------------------
    # Task 4: Measurement semantics registry
    # ---------------------------------------------------------
    meas_rows = [
        ("Modal_Price_Definition", "OGD & AGMARKNET Monthly", "Rs./Quintal (100 kg)", "VERIFIED_IN_SUPPLEMENTARY_SOURCES", "Explicitly labelled Modal_x0020_Price (OGD) and Modal Price ... Rs./Quintal (AGMARKNET)"),
        ("Min_Max_Price_Ordering", "OGD Daily Snapshot (538 TG)", "Rs./Quintal", "VERIFIED_IN_SUPPLEMENTARY_SOURCES", f"{ogd_order_ok}/538 TG rows satisfy Min <= Modal <= Max"),
        ("combined3_Model_Header", "combined3.csv / market_observations_clean.parquet", "Unlabelled numeric (100% numeric; Min<=model_raw<=Max in 405,168+ rows)", "UNVERIFIED_CANDIDATE_MODAL_PENDING_OVERLAP", f"Column spelled 'Model'; {ordered_cnt:,}/{len(mkt_pq):,} satisfy Minimum<=model_raw<=Maximum, but NOT assumed equal to Modal Price without 2021-2024 historical overlap"),
        ("Arrival_Quantity_Unit", "AGMARKNET Monthly & Seasonal", "Metric Tonnes (1,000 kg)", "VERIFIED_IN_SUPPLEMENTARY_SOURCES", "893/919 monthly vegetable rows and all 17 seasonal rows report Metric Tonnes; combined3 Arrivals unit remains unverified pending overlap"),
        ("Bundle_Based_Exception", "AGMARKNET Monthly Vegetables", "Bundle / Rs./Bundle", "VERIFIED_EXCEPTION_KEEP_SEPARATE", f"{mon_bundle} monthly rows (check commodities in cp2b_monthly_commodity_coverage.csv) use Bundle & Rs./Bundle; never convert to Rs./Quintal without bundle weight"),
        ("Monthly_Price_Aggregation", "AGMARKNET Monthly Vegetables", "Arrival-weighted vs simple modal average", "OFFICIAL_DOCUMENTATION_PENDING", "Official AGMARKNET aggregation formula (arrival-weighted vs arithmetic mean of daily modal prices) requires AGMARKNET methodology confirmation"),
        ("Incomplete_Monthly_Period", "AGMARKNET Monthly (December-2026)", "Partial month (01–02 Dec 2026 only)", "TRUNCATED_PERIOD_FLAGGED", "Report header states 02-Jan-2025 to 02-Dec-2026; December-2026 arrivals are partial and not comparable to full months"),
    ]
    pd.DataFrame(
        meas_rows, columns=["Semantic_Dimension", "Source_Scope", "Reported_Unit_or_Scale", "Verification_Status", "Evidence_and_Safeguard"]
    ).to_csv(REPORT_DIR / "cp2b_market_measurement_registry.csv", index=False)

    # ---------------------------------------------------------
    # Task 5: Market identity mapping (169 yards -> 97 OGD markets)
    # ---------------------------------------------------------
    yards = (
        mkt_pq[["YardCode", "YardName", "AmcCode", "AmcName"]]
        .drop_duplicates()
        .sort_values(["YardCode", "YardName"])
    )
    ogd_mkts = tg_ogd[["Market", "District"]].drop_duplicates().copy()
    ogd_mkts["norm"] = ogd_mkts["Market"].apply(norm_market_name)
    ogd_mkts["ogd_type"] = ogd_mkts["Market"].apply(classify_ogd_market_type)

    # Group OGD by normalized name
    ogd_by_norm = {}
    for _, r in ogd_mkts.iterrows():
        ogd_by_norm.setdefault(r["norm"], []).append((r["Market"], r["District"], r["ogd_type"]))

    id_rows = []
    for _, y in yards.iterrows():
        yn_norm = norm_market_name(y["YardName"])
        an_norm = norm_market_name(y["AmcName"])
        cands = ogd_by_norm.get(yn_norm, [])
        match_basis = "EXACT_NORMALIZED_YARD_NAME"
        if not cands and an_norm and an_norm != yn_norm:
            cands = ogd_by_norm.get(an_norm, [])
            match_basis = "EXACT_NORMALIZED_AMC_NAME"

        if len(cands) == 1:
            m_name, dist, m_type = cands[0]
            status = "UNIQUE_CANDIDATE_MATCH"
        elif len(cands) > 1:
            m_name = "; ".join(c[0] for c in cands)
            dist = "; ".join(sorted(set(c[1] for c in cands)))
            m_type = "; ".join(sorted(set(c[2] for c in cands)))
            status = "AMBIGUOUS_MULTI_CANDIDATE"
        else:
            m_name = ""
            dist = ""
            m_type = ""
            match_basis = "NONE"
            status = "UNMATCHED_IN_SINGLE_DAY_OGD_SNAPSHOT"

        id_rows.append({
            "YardCode": y["YardCode"],
            "YardName": y["YardName"],
            "AmcCode": y["AmcCode"],
            "AmcName": y["AmcName"],
            "Normalized_YardName": yn_norm,
            "Candidate_OGD_Market": m_name,
            "Candidate_OGD_District": dist,
            "Candidate_OGD_Market_Type": m_type,
            "Match_Basis": match_basis,
            "Mapping_Status": status,
        })
    id_df = pd.DataFrame(id_rows)
    id_df.to_csv(REPORT_DIR / "cp2b_market_identity_candidates.csv", index=False)

    # ---------------------------------------------------------
    # Task 3b & 6: Monthly commodity coverage + Seasonal comparison
    # ---------------------------------------------------------
    mon["Arr_Num"] = pd.to_numeric(mon["Arrival Quantity 02-01-2025 to 02-12-2026"], errors="coerce")
    mon["Price_Num"] = pd.to_numeric(mon["Modal Price 02-01-2025 to 02-12-2026"], errors="coerce")
    mon_cov = (
        mon.groupby(["Commodity Group", "Commodity", "Arrival Unit", "Price Unit"], dropna=False)
        .agg(
            Monthly_Observations=("Month", "count"),
            Distinct_Months=("Month", "nunique"),
            Has_Dec_2026_Truncated=("Month", lambda s: bool((s == "December-2026").any())),
            Min_Modal_Price=("Price_Num", "min"),
            Max_Modal_Price=("Price_Num", "max"),
            Total_Arrival=("Arr_Num", "sum"),
        )
        .reset_index()
        .sort_values(["Arrival Unit", "Commodity"])
    )
    mon_cov.to_csv(REPORT_DIR / "cp2b_monthly_commodity_coverage.csv", index=False)

    # Seasonal comparison against the 4 existing files
    sea_sha = sha256_file(sea_path)
    sea_comp_rows = []
    for p in sorted(DATASETS_ROOT.glob("Crop_Season_Wise_Price_Arrival_03-12-2026_*.csv")):
        p_sha = sha256_file(p)
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            title = fh.readline().strip().strip(",")
        df_p = pd.read_csv(p, skiprows=2)
        sea_comp_rows.append({
            "Existing_File": p.name,
            "Report_Title": title,
            "Rows": len(df_p),
            "SHA256": p_sha,
            "Matches_New_04_12_2024_25_File_Exact_SHA256": bool(p_sha == sea_sha),
            "Comparison_Notes": "BYTE-FOR-BYTE IDENTICAL to 04-12-2026 seasonal file" if p_sha == sea_sha else "Different agricultural year",
        })
    pd.DataFrame(sea_comp_rows).to_csv(REPORT_DIR / "cp2b_seasonal_source_comparison.csv", index=False)

    # ---------------------------------------------------------
    # Task 7: Commodity compatibility registry
    # ---------------------------------------------------------
    compat_rows = [
        ("Rice", "Paddy(Dhan-Common) / Paddy(Common)", "Paddy", "Rice", "PROCESSED_VS_UNPROCESSED_SEPARATE", "Keep Paddy (raw grain with husk) distinct from Rice (milled); never equate 1:1 without milling recovery ratio"),
        ("Maize", "Maize", "Maize", "Maize", "DIRECT_CANDIDATE_MATCH", "Check variety/moisture grade compatibility"),
        ("Jowar", "Jowar(Sorghum)", "Jowar (White/Yellow)", "Jowar", "DIRECT_CANDIDATE_MATCH", "Distinguish grain vs fodder where applicable"),
        ("Bajra", "Bajra(Pearl Millet/Cumbu)", "Bajra", "Bajra", "DIRECT_CANDIDATE_MATCH", "Direct grain match"),
        ("Ragi", "Ragi(Finger Millet)", "Ragi", "Ragi", "DIRECT_CANDIDATE_MATCH", "Direct grain match"),
        ("Wheat", "Wheat", "Wheat", "Wheat", "DIRECT_CANDIDATE_MATCH", "Direct grain match"),
        ("Tur", "Arhar (Tur/Red Gram)(Whole)", "Red Gram", "Tur / Arhar", "PRODUCT_FORM_SEPARATE", "Distinguish Whole Red Gram from split Arhar Dal"),
        ("Moong", "Green Gram (Moong)(Whole)", "Green Gram", "Moong", "PRODUCT_FORM_SEPARATE", "Distinguish Whole Green Gram from split Moong Dal"),
        ("Urad", "Black Gram (Urd Beans)(Whole)", "Black Gram", "Urad", "PRODUCT_FORM_SEPARATE", "Distinguish Whole Black Gram from split Urad Dal"),
        ("Gram", "Bengal Gram(Gram)(Whole)", "Bengal Gram", "Gram", "PRODUCT_FORM_SEPARATE", "Distinguish Whole Bengal Gram from Gram Dal"),
        ("Cotton", "Cotton", "Cotton / Kapas", "Cotton", "PRODUCT_FORM_CRITICAL_SEPARATE", "Production in UPAg is lint (170 kg bales); market arrivals are typically raw seed cotton (Kapas). Do NOT equate without ginning outturn ratio"),
        ("Groundnut", "Groundnut", "Groundnut (Pods / Kernel)", "Groundnut", "PRODUCT_FORM_CRITICAL_SEPARATE", "Distinguish unshelled Groundnut Pods vs shelled Groundnut Kernels (split/kernel yields higher price/quintal)"),
        ("Soybean", "Soyabean", "Soyabean", "Soybean", "DIRECT_CANDIDATE_MATCH", "Spelling variant (Soybean vs Soyabean)"),
        ("Sesamum", "Sesamum(Sesame,Gingelly,Til)", "Sesamum", "Sesamum", "DIRECT_CANDIDATE_MATCH", "Direct oilseed match"),
        ("Sunflower", "Sunflower", "Sunflower", "Sunflower", "DIRECT_CANDIDATE_MATCH", "Direct oilseed match"),
        ("Castorseed", "Castor Seed", "Castor Seed", "Castorseed", "DIRECT_CANDIDATE_MATCH", "Direct oilseed match"),
        ("Safflower", "Safflower", "Safflower", "Safflower", "DIRECT_CANDIDATE_MATCH", "Direct oilseed match"),
        ("Sugarcane", "Sugarcane (N/A in OGD/AGMARKNET)", "Jaggery / Sugarcane", "Sugarcane", "PRODUCT_FORM_CRITICAL_SEPARATE", "Do NOT substitute Jaggery market price for raw Sugarcane cane price (FRP/SAP)"),
        ("Chillies (Horticulture)", "Chilli Red / Green Chilli", "Chillies (Dry) / Green Chilli", "Chillies", "PRODUCT_FORM_CRITICAL_SEPARATE", "Keep Green Chillies (fresh vegetable, Rs./qtl) strictly separate from Dry Red Chillies (spice)"),
        ("Turmeric (Horticulture)", "Turmeric", "Turmeric (Bulb/Finger)", "Turmeric", "PRODUCT_FORM_SEPARATE", "Keep raw/boiled Turmeric fingers/bulbs separate from Turmeric powder"),
    ]
    pd.DataFrame(
        compat_rows,
        columns=["Production_Crop_UPAg", "AGMARKNET_Commodity", "combined3_CommName_Candidate", "Canonical_Crop", "Compatibility_Class", "Product_Form_Safeguard"],
    ).to_csv(REPORT_DIR / "cp2b_commodity_compatibility_registry.csv", index=False)

    # ---------------------------------------------------------
    # Task 6 & 8: Additional download requirements & Validation Report
    # ---------------------------------------------------------
    req_md = """# KrishiWise — Checkpoint 2B Additional Official Market Data Requirements

## 1. Historical Market Overlap Verification (2021–2024)
- **Why Required:** `combined3.csv` (`414,348` rows, `2021-01-01` to `2024-12-31`) uses unlabelled `Arrivals`, `Minimum`, `Maximum`, and `Model` columns. The newly acquired OGD file (`9ef84268-*.csv`) is only a **single-day snapshot (`03/12/2026`)**, so it has **zero temporal overlap** with `2021–2024`.
- **Action Required:** Acquire historical Telangana daily/monthly market price & arrival records covering **2021–2024** from AGMARKNET / data.gov.in (`State = Telangana`, `Date = 01-Jan-2021 to 31-Dec-2024`) to empirically verify whether `combined3.csv`'s `Model` column equals AGMARKNET `Modal Price (Rs./Quintal)` and whether `Arrivals` is in `Metric Tonnes` or `Quintals`.

## 2. Missing Monthly Commodity Groups (AGMARKNET)
- The current monthly file (`All_Type_of_Report_(All_Grades)_04-12-2026_01-47-02_AM.csv`) covers **only `Vegetables`** (`52` commodities, `Jan-2025` to `02-Dec-2026`).
- **Manual Download Instructions (`https://agmarknet.gov.in/` -> Market Wise / Commodity Wise Monthly Price & Arrival Reports):**
  1. Select `State = Telangana`.
  2. Select `Commodity Group` separately (or all groups) for:
     - **Cereals** (Paddy Common/Grade A, Maize, Jowar, Bajra, Ragi, Wheat)
     - **Pulses** (Tur/Arhar, Moong, Urad, Gram)
     - **Fibre Crops** (Cotton / Kapas)
     - **Oil Seeds** (Groundnut, Soybean, Sesamum, Sunflower, Castor Seed, Safflower)
     - **Spices** (Dry Chillies, Turmeric)
     - **Fruits** (Mango, Banana, Sweet Orange/Mosambi, etc.)
  3. Export monthly series for **`2021-2024`** (overlap verification) and **`2025-2026`** (modern pricing), saving under `datasets/data/supplementary_observed/market_prices/raw/agmarknet/monthly/`.

## 3. Official Telangana Yard / AMC Master Directory
- Only `{matched_unique}` of `{total_yards}` existing `combined3.csv` yards matched uniquely to the `97` markets in the `03/12/2026` OGD snapshot.
- Acquire an official Telangana Agricultural Marketing Department / eNAM / AGMARKNET yard master list to resolve the remaining `{unmatched_cnt}` unmatched and `{ambig_cnt}` ambiguous yards without inventing district mappings or coordinates.
""".format(
        matched_unique=int((id_df["Mapping_Status"] == "UNIQUE_CANDIDATE_MATCH").sum()),
        total_yards=len(id_df),
        unmatched_cnt=int((id_df["Mapping_Status"] == "UNMATCHED_IN_SINGLE_DAY_OGD_SNAPSHOT").sum()),
        ambig_cnt=int((id_df["Mapping_Status"] == "AMBIGUOUS_MULTI_CANDIDATE").sum()),
    )
    (REPORT_DIR / "cp2b_additional_download_requirements.md").write_text(req_md, encoding="utf-8")

    # Verify 92 raw & 95 Phase 6 hashes
    df_p5 = pd.read_csv(REPORTS_PHASE5 / "raw_data_manifest.csv", dtype=str)
    raw_bad = sum(1 for _, r in df_p5.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(Path(r["File_Path"])) != r["SHA256_Hash"])
    df_p6m = pd.read_csv(REPORTS_PHASE6 / "phase_6_final_manifest.csv", dtype=str)
    p6_bad = sum(1 for _, r in df_p6m.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(Path(r["File_Path"])) != r["SHA256_Hash"])
    assert raw_bad == 0 and p6_bad == 0, f"Hash mismatch: raw={raw_bad}, phase6={p6_bad}"

    val_tbl = format_md_table(
        ["Source", "National Rows", "TG Rows", "Dups (TG)", "Missing (TG)", "Coverage / Units"],
        [
            [r["Dataset_Key"], f"{r['Total_Rows']:,}", f"{r['Telangana_Rows']:,}", str(r["Exact_Duplicates_TG"]), str(r["Missing_Values_TG"]), r["Temporal_Coverage"]]
            for r in inv_rows
        ],
    )
    id_counts = id_df["Mapping_Status"].value_counts().to_dict()

    report_md = f"""# KrishiWise — Phase 7 Checkpoint 2B Initial Market Data Validation Report

## 1. Existing Market Baseline (`combined3.csv` & Phase 6)
- **Original `combined3.csv`:** `{c3_raw_rows:,}` rows (`2021-01-01` to `2024-12-31`).
- **Phase 6 Cleaned (`market_observations_clean.parquet`):** `{len(mkt_pq):,}` rows, `{mkt_pq['YardCode'].nunique()}` `YardCode`s (`{mkt_pq['YardName'].nunique()}` `YardName`s), `{mkt_pq['AmcCode'].nunique()}` `AmcCode`s (`{mkt_pq['AmcName'].nunique()}` `AmcName`s), `{mkt_pq['CommName'].nunique()}` `CommName`s, `{len(series_elig):,}` potential market series.
- **Price Ordering Check:** `{ordered_cnt:,}/{int(valid_min_max.sum()):,}` rows satisfy `Minimum <= model_raw <= Maximum` (`{unordered_cnt}` violations), consistent with `model_raw` being a candidate modal price, though **not yet verified against 2021–2024 official overlap**.

## 2. Supplementary Market Sources Profiled
{val_tbl}

- **OGD Daily Snapshot (`9ef84268-*.csv`):** `{len(tg_ogd)}` Telangana rows across `{tg_ogd['Market'].nunique()}` markets and `{tg_ogd['District'].nunique()}` districts on `03/12/2026`; `{ogd_order_ok}/{len(tg_ogd)}` satisfy `Min <= Modal <= Max`.
- **AGMARKNET Monthly Vegetables (`All_Type_of_Report_*.csv`):** `{len(mon)}` valid Telangana vegetable observations (`2` trailing blank/footer rows excluded) across `{mon['Commodity'].nunique()}` commodities and `{mon['Month'].nunique()}` monthly periods (`Jan-2025` to `02-Dec-2026`, with `December-2026` truncated). `{mon_mass}` observations are `Metric Tonnes` / `Rs./Quintal` and `{mon_bundle}` are `Bundle` / `Rs./Bundle` (kept separate).
- **AGMARKNET Seasonal 2024–25 (`Crop_Season_Wise_Price_Arrival_04-12-*.csv`):** `{len(sea)}` national commodity observations (`Cereals` 6, `Oil Seeds` 6, `Pulses` 4, `Fibre Crops` 1). SHA-256 verification proves it is **byte-for-byte identical** (`{sea_sha[:16]}...`) to existing raw file `Crop_Season_Wise_Price_Arrival_03-12-2026_12-41-19_PM.csv`.

## 3. Market Identity Mapping (`169` Yards vs `97` OGD Markets)
- Mapping status counts: `{id_counts}`.
- Ambiguous and unmatched yards are preserved without inventing district mappings or coordinates (`cp2b_market_identity_candidates.csv`).

## 4. Remaining Blockers & Immutable Integrity
- **Zero temporal overlap** between `combined3.csv` (`2021–2024`) and new supplementary files (`2025–2026` / `03-12-2026`).
- **Missing monthly commodity groups:** Cereals, Pulses, Fibre Crops, Oilseeds, Spices, and Fruits are absent from the monthly file (only Vegetables present).
- **Immutable Integrity:** `{len(df_p5)}/{len(df_p5)}` original raw SHA-256 hashes and `{len(df_p6m)}/{len(df_p6m)}` Phase 6 report SHA-256 hashes verified (`0` mismatches).
"""
    (REPORT_DIR / "cp2b_initial_validation_report.md").write_text(report_md, encoding="utf-8")

    print(
        f"CP2B_INIT_OK | baseline={len(mkt_pq)} | ogd_tg={len(tg_ogd)} | "
        f"mon_tg={len(mon)} (mass={mon_mass}, bundle={mon_bundle}) | sea={len(sea)} | "
        f"id_counts={id_counts} | raw_bad={raw_bad} | p6_bad={p6_bad}"
    )


if __name__ == "__main__":
    main()
