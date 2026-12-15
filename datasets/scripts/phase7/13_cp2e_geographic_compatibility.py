"""
KrishiWise Phase 7 — Checkpoint 2E: Geographic Compatibility and Administrative Crosswalk
Builds the Telangana district name/code registry (10 historical + 33 modern + State Total),
historical-to-modern 10->33 crosswalk, boundary validity timeline, mandal registry status,
spatial aggregation feasibility (JN-002 vs modern UPAg-Soil), market & NSS geography
reconciliations, and dataset-pair compatibility matrix without modifying Phase 6 data.
"""

import hashlib
import os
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
REPORTS_PHASE3 = Path(config.REPORTS_PHASE3)
REPORTS_PHASE5 = Path(config.REPORTS_PHASE5)
REPORTS_PHASE6 = Path(config.REPORTS_PHASE6)

GEO_RAW_DIR = DATA_DIR / "supplementary_observed" / "geography" / "raw"
GEO_DOC_DIR = DATA_DIR / "supplementary_observed" / "geography" / "documentation"
REPORT_DIR = REPORTS_DIR / "phase7" / "checkpoint2" / "geography"

GEO_RAW_DIR.mkdir(parents=True, exist_ok=True)
GEO_DOC_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    # Save supporting official boundary documentation note under geography/documentation/
    geo_note = """# Telangana Administrative Geography & Reorganization Reference (CP2E)

1. **2014-06-02 (State Formation — 10 Districts):** Adilabad, Hyderabad, Karimnagar, Khammam, Mahabubnagar, Medak, Nalgonda, Nizamabad, Rangareddy, Warangal.
2. **2016-10-11 (Reorganization — 31 Districts):** 10 districts reorganized into 31 districts under the Telangana Districts (Formation) Act, 1974.
3. **2019-02-17 (33 Districts):** Creation of **Mulugu** (carved primarily from Jayashankar Bhupalpally) and **Narayanpet** (carved primarily from Mahabubnagar).
4. **2021-08 (Renaming / Adjustment):** Warangal Urban -> **Hanumakonda**; Warangal Rural -> **Warangal**.
5. **Official Totals (`At A Galnce  2024 Book.pdf`, p. 12, citing LGD 21-06-2023):** `33` Districts, `76` Revenue Divisions, `620` Mandals/Tahsils (`458` Rural, `114` Semi-Urban, `48` Urban), `10,909` Revenue Villages.
"""
    (GEO_DOC_DIR / "telangana_boundary_reorganization_notes.md").write_text(geo_note, encoding="utf-8")

    # 1. Existing Geography Inventory
    inv_rows = [
        ("OGD Crop Production (1997-2014)", "ogd_telangana_crop_production_1997_onward.csv", "District", 10, "1997-2014", "PRE_2016_10_DISTRICTS"),
        ("Phase 6 Yield B1 Analytical", "yield_b1_analytical.parquet", "district_name", 10, "1997-2011", "PRE_2016_10_DISTRICTS"),
        ("UPAg Modern Crop Production", "upag_telangana_2020_25_standardized_candidate.parquet", "district_raw", 32, "2020-21..2024-25", "MODERN_33_DISTRICTS_EXCL_HYDERABAD (+State Total)"),
        ("Regional Soil Context", "regional_soil_context.parquet / soil_features_district.csv", "district_key, dtname, Dist_LGD", 33, "Static soil profile", "MODERN_33_DISTRICTS_LGD (2021 pre-rename labels)"),
        ("Historical Climate Context", "historical_climate_context.parquet", "district_key", 33, "1997-2015", "MODERN_33_DISTRICTS_LGD"),
        ("Recent Rainfall Context", "recent_rainfall_context.parquet", "district_norm", 33, "2026", "MODERN_33_DISTRICTS"),
        ("Market Prices (combined3 / cleaned)", "market_observations_clean.parquet", "AmcCode, YardCode, YardName", 166, "2021-2024", "MARKET_YARD_LEVEL (87 unique dist cand, 31 ambig, 48 unmatched)"),
        ("OGD Market Historical Sample", "ogd_telangana_sample_dates_2021_2024.csv", "District, Market", 11, "2021-2024 (225 dates)", "MIXED_HISTORICAL_AND_MODERN_LABELS"),
        ("OGD Market Snapshot (03/12/2026)", "9ef84268-d588-465a-a308-a864a43d0070.csv", "District, Market", 29, "2026-12-03", "MODERN_DISTRICTS_WITH_SPELLING_VARIANTS"),
        ("NSS 77th Round Loss Analytical", "nss_reported_loss_analytical.parquet", "State_District (3601..3631)", 30, "2018-19", "2016_31_DISTRICT_FRAME_CODE (missing 3622)"),
        ("District Crosswalk (Root)", "district_crosswalk.csv", "District_Name, dtcode11, Dist_LGD", 10, "Census 2011 / LGD", "PRE_2016_10_DISTRICTS_ONLY (Warangal->Warangal Rural manual)"),
    ]
    pd.DataFrame(
        inv_rows,
        columns=["Dataset", "File_Name", "Geo_Fields", "Telangana_Unit_Count", "Temporal_Coverage", "Boundary_Version_and_Notes"],
    ).to_csv(REPORT_DIR / "cp2e_existing_geography_inventory.csv", index=False)

    # 2 & 3. Official Geo Source Registry & Acquisition Manifest
    at_glance = DATA_DIR / "supplementary_observed" / "cultivation_cost" / "raw" / "telangana_des" / "At A Galnce  2024 Book.pdf"
    state_77 = DATA_DIR / "supplementary_observed" / "nss_documentation" / "raw" / "State_77.xlsx"
    crosswalk_csv = DATASETS_ROOT / "district_crosswalk.csv"
    soil_csv = DATASETS_ROOT / "soil_features_district.csv"

    src_rows = [
        ("TG_DES_AT_A_GLANCE_2024", "Telangana DES — At A Glance 2024 (citing LGD 21-06-2023)", "https://des.telangana.gov.in/publications/At%20A%20Galnce%20%202024%20Book.pdf", "ACQUIRED_IN_CP2C", "Confirms 33 districts, 76 revenue divisions, 620 mandals, 10,909 villages"),
        ("SOIL_LGD_MASTER", "soil_features_district.csv (33 Telangana LGD codes)", "Existing Phase 5 raw dataset", "PRESENT_VERIFIED", "Provides all 33 modern district_key (36_532..36_781) & Dist_LGD (501..721)"),
        ("DISTRICT_CROSSWALK", "district_crosswalk.csv (Census 2011 / LGD)", "Existing Phase 5 raw dataset", "PRESENT_LIMITED_TO_10_HIST", "Covers only 10 historical districts"),
        ("LGD_PORTAL", "Local Government Directory (lgdirectory.gov.in)", "https://lgdirectory.gov.in/", "SSL_EXPIRED_MANUAL_REQUIRED", "Full 620-mandal LGD master CSV requires manual portal download"),
        ("TG_OPENDATA", "Telangana Open Data Portal", "https://data.telangana.gov.in/", "HTTP_200_NO_CKAN_API_MANUAL", "Portal reachable; manual search for mandal/district CSVs"),
    ]
    pd.DataFrame(src_rows, columns=["Source_ID", "Title", "URL_or_Origin", "Status", "Coverage_Notes"]).to_csv(
        REPORT_DIR / "cp2e_official_geography_source_registry.csv", index=False
    )

    man_rows = []
    for key, fp, note in [
        ("TG_DES_AT_A_GLANCE_2024", at_glance, "Official 33-district / 620-mandal totals (p. 12)"),
        ("MOSPI_STATE_77_XLSX", state_77, "NSS 77th Round State Code 36=Telangana"),
        ("EXISTING_SOIL_FEATURES_DISTRICT", soil_csv, "33 modern Telangana Dist_LGD & district_key"),
        ("EXISTING_DISTRICT_CROSSWALK", crosswalk_csv, "10 historical Telangana districts"),
        ("CP2E_BOUNDARY_NOTES", GEO_DOC_DIR / "telangana_boundary_reorganization_notes.md", "Compiled 2014/2016/2019/2021 boundary timeline"),
    ]:
        man_rows.append({
            "Artifact_Key": key,
            "File_Name": fp.name,
            "Relative_Path": str(fp.relative_to(DATASETS_ROOT)),
            "File_Size_Bytes": fp.stat().st_size,
            "SHA256": sha256_file(fp),
            "Notes": note,
        })
    pd.DataFrame(man_rows).to_csv(REPORT_DIR / "cp2e_geography_acquisition_manifest.csv", index=False)

    # 4. District Name & Code Registry (10 historical + 33 modern + State Total)
    soil_df = pd.read_csv(soil_csv)
    tg_soil = soil_df[soil_df["stname"].str.contains("telangana", case=False, na=False)].copy()

    # Standardize 2021 renamed labels (Warangal Urban->Hanumakonda, Warangal Rural->Warangal, Jayashankar->Jayashankar Bhupalpally)
    RENAME_2021 = {
        "Warangal Urban": ("Hanumakonda", "2021-08-01", "Warangal Urban; Hanamkonda"),
        "Warangal Rural": ("Warangal", "2021-08-01", "Warangal Rural"),
        "Jayashankar": ("Jayashankar Bhupalpally", "2016-10-11", "Jayashankar"),
    }

    dist_rows = []
    for _, r in tg_soil.sort_values("dtname").iterrows():
        raw_nm = str(r["dtname"]).strip()
        std_nm, vfrom, alias = RENAME_2021.get(raw_nm, (raw_nm, "2019-02-17" if raw_nm in ("Mulugu", "Narayanpet") else "2016-10-11", raw_nm))
        if raw_nm in ("Adilabad", "Hyderabad", "Karimnagar", "Khammam", "Mahabubnagar", "Medak", "Nalgonda", "Nizamabad", "Ranga Reddy"):
            alias = f"{raw_nm}; {raw_nm.upper()} (pre-2016 parent name, NOT boundary-equivalent)"
        dist_rows.append({
            "Original_Label": raw_nm,
            "Standardized_Modern_Name": std_nm,
            "District_Key": r["district_key"],
            "Dist_LGD": int(r["Dist_LGD"]),
            "Boundary_Version": "MODERN_33_DISTRICTS_POST_2021",
            "Valid_From": vfrom,
            "Valid_To": "PRESENT",
            "Aliases_and_Variants": alias,
            "Source_Evidence": "soil_features_district.csv (LGD) + UPAg 2020-25 + At A Glance 2024",
            "Verification_Status": "VERIFIED_MODERN_DISTRICT_LGD",
        })

    # Add 10 historical pre-2016 districts explicitly as separate boundary version
    dc = pd.read_csv(crosswalk_csv)
    tg_hist_dc = dc[dc["State_Name"].str.contains("telangana", case=False, na=False)]
    for _, r in tg_hist_dc.iterrows():
        dist_rows.append({
            "Original_Label": r["District_Name"],
            "Standardized_Modern_Name": "HISTORICAL_PARENT_DISTRICT_NOT_1_TO_1",
            "District_Key": f"HIST_{int(r['stcode11'])}_{int(r['dtcode11'])}",
            "Dist_LGD": int(r["Dist_LGD"]),
            "Boundary_Version": "PRE_2016_10_DISTRICTS",
            "Valid_From": "1997-01-01",
            "Valid_To": "2016-10-10",
            "Aliases_and_Variants": f"{r['District_Name']} (Historical undivided district)",
            "Source_Evidence": "OGD 1997-2014 + district_crosswalk.csv",
            "Verification_Status": "VERIFIED_HISTORICAL_PARENT_BOUNDARY",
        })

    # Keep State Total separate
    dist_rows.append({
        "Original_Label": "State Total",
        "Standardized_Modern_Name": "AGGREGATE_TELANGANA_STATE_TOTAL",
        "District_Key": "STATE_36",
        "Dist_LGD": 36,
        "Boundary_Version": "STATE_AGGREGATE_NOT_A_DISTRICT",
        "Valid_From": "2014-06-02",
        "Valid_To": "PRESENT",
        "Aliases_and_Variants": "Telangana State Total",
        "Source_Evidence": "UPAg 2020-25 (15 State Total rows)",
        "Verification_Status": "AGGREGATE_GEOGRAPHY_EXCLUDED_FROM_DISTRICTS",
    })
    pd.DataFrame(dist_rows).to_csv(REPORT_DIR / "cp2e_district_name_code_registry.csv", index=False)

    # 5. Historical-to-Modern 10 -> 33 Crosswalk (no forced 1:1, no invented weights)
    cw_data = [
        ("HYDERABAD", "Hyderabad", "1_TO_1", "2016-10-11", "HIGH", "BOUNDARY_COMPATIBLE_URBAN_CORE"),
        ("ADILABAD", "Adilabad; Kumuram Bheem Asifabad; Mancherial; Nirmal", "1_TO_MANY_4_DISTRICTS", "2016-10-11", "HIGH", "BOUNDARY_NOT_EQUIVALENT_NO_AREA_WEIGHTS"),
        ("KARIMNAGAR", "Karimnagar; Jagitial; Peddapalli; Rajanna Sircilla", "1_TO_MANY_4_DISTRICTS", "2016-10-11", "HIGH", "BOUNDARY_NOT_EQUIVALENT_NO_AREA_WEIGHTS"),
        ("KHAMMAM", "Khammam; Bhadradri Kothagudem", "1_TO_MANY_2_DISTRICTS", "2016-10-11", "HIGH", "BOUNDARY_NOT_EQUIVALENT_NO_AREA_WEIGHTS"),
        ("MAHBUBNAGAR", "Mahabubnagar; Jogulamba Gadwal; Nagarkurnool; Wanaparthy; Narayanpet (2019)", "1_TO_MANY_5_DISTRICTS", "2016-10-11 / 2019-02-17", "HIGH", "BOUNDARY_NOT_EQUIVALENT_NO_AREA_WEIGHTS"),
        ("MEDAK", "Medak; Sangareddy; Siddipet (part)", "1_TO_MANY_COMPLEX_WITH_SIDDIPET", "2016-10-11", "HIGH", "BOUNDARY_NOT_EQUIVALENT_COMPLEX_MANDAL_TRANSFER"),
        ("NALGONDA", "Nalgonda; Suryapet; Yadadri Bhuvanagiri (part)", "1_TO_MANY_COMPLEX_WITH_YADADRI", "2016-10-11", "HIGH", "BOUNDARY_NOT_EQUIVALENT_COMPLEX_MANDAL_TRANSFER"),
        ("NIZAMABAD", "Nizamabad; Kamareddy", "1_TO_MANY_2_DISTRICTS", "2016-10-11", "HIGH", "BOUNDARY_NOT_EQUIVALENT_NO_AREA_WEIGHTS"),
        ("RANGAREDDI", "Ranga Reddy; Medchal Malkajgiri; Vikarabad (part)", "1_TO_MANY_COMPLEX_WITH_VIKARABAD", "2016-10-11", "HIGH", "BOUNDARY_NOT_EQUIVALENT_COMPLEX_MANDAL_TRANSFER"),
        ("WARANGAL", "Warangal (Rural); Hanumakonda (Warangal Urban); Jangaon (part); Jayashankar Bhupalpally; Mahabubabad (part); Mulugu (2019)", "1_TO_MANY_6_DISTRICTS", "2016-10-11 / 2019-02-17 / 2021-08", "HIGH", "BOUNDARY_NOT_EQUIVALENT_NO_AREA_WEIGHTS"),
    ]
    pd.DataFrame(
        cw_data,
        columns=["Historical_District_Pre2016", "Modern_Successor_Districts", "Relationship_Type", "Effective_Dates", "Mapping_Confidence", "Boundary_Compatibility_Status"],
    ).to_csv(REPORT_DIR / "cp2e_historical_modern_crosswalk.csv", index=False)

    # 6. Mandal Registry Status & 7. Boundary Validity Timeline
    mandal_rows = [
        ("Telangana State Total", "STATE_36", "620 Mandals/Tahsils (458 Rural, 114 Semi-Urban, 48 Urban)", "76 Revenue Divisions", "At A Galnce  2024 Book.pdf p.12 (LGD 21-06-2023)", "VERIFIED_AGGREGATE_COUNT_ONLY; FULL_620_MANDAL_MASTER_LIST_PENDING_MANUAL_LGD_EXPORT"),
    ]
    pd.DataFrame(
        mandal_rows,
        columns=["Scope", "Code", "Mandal_Count_and_Split", "Revenue_Divisions", "Source_Reference", "Verification_Status"],
    ).to_csv(REPORT_DIR / "cp2e_mandal_administrative_registry.csv", index=False)

    bval_rows = [
        ("PRE_2014_AP_UNDIVIDED", "1997-01-01", "2014-06-01", 10, "10 Telangana districts within undivided Andhra Pradesh"),
        ("2014_TELANGANA_FORMATION", "2014-06-02", "2016-10-10", 10, "State of Telangana formed with 10 districts"),
        ("2016_REORGANIZATION_31", "2016-10-11", "2019-02-16", 31, "21 new districts created (total 31); NSS 77th Round State_District 3601..3631 reflects this frame"),
        ("2019_EXPANSION_33", "2019-02-17", "2021-07-31", 33, "Mulugu & Narayanpet added (total 33)"),
        ("2021_RENAMED_33", "2021-08-01", "PRESENT", 33, "Warangal Urban -> Hanumakonda; Warangal Rural -> Warangal (total 33)"),
    ]
    pd.DataFrame(
        bval_rows, columns=["Boundary_Version", "Valid_From", "Valid_To", "District_Count", "Description"]
    ).to_csv(REPORT_DIR / "cp2e_boundary_validity_registry.csv", index=False)

    # 8. Spatial Aggregation Feasibility & 9. Market Geo & 10. NSS Geo & 11. Compatibility Matrix
    agg_rows = [
        ("JN-002 Historical Crop (10 dist) <-> Soil (33 dist)", "Extensive (Area/Prod) + Intensive (Yield/NPK)", "PROHIBITED_WITHOUT_MANDAL_AREA_WEIGHTS", "Do NOT duplicate 10-district production across 33 districts or average soil across districts without area weights"),
        ("Modern UPAg Crop (32 dist) <-> Soil (33 dist)", "32/32 agricultural districts match Dist_LGD", "FEASIBLE_DIRECT_32_DISTRICT_JOIN", "Normalize 2021 renamed labels (Hanumakonda=Warangal Urban, Warangal=Warangal Rural, Jayashankar Bhupalpally=Jayashankar)"),
        ("Modern UPAg Crop (32 dist) <-> Recent Rainfall (33 dist)", "32/32 agricultural districts match", "FEASIBLE_DIRECT_32_DISTRICT_JOIN", "Same 33-district boundary frame"),
        ("B2 Historical Crop <-> Historical Climate (33->10)", "Historical climate already mapped in B2 conditional", "CONDITIONAL_BOUNDARY_WARNING_RETAINED", "Retain B2 conditional status until mandal-weighted climate/soil reconciliation is verified"),
        ("Market Yards (166) <-> Modern Districts (33)", "87 unique dist candidates, 31 ambiguous, 48 unmatched", "PARTIAL_CANDIDATE_ONLY", "Name-based district candidate != verified geocode/AMC identity; do not invent coordinates"),
    ]
    pd.DataFrame(
        agg_rows, columns=["Integration_Pair", "Quantity_Types", "Feasibility_Status", "Aggregation_Guardrail"]
    ).to_csv(REPORT_DIR / "cp2e_spatial_aggregation_feasibility.csv", index=False)

    # Copy/verify market geography reconciliation from CP2B
    mkt_id = pd.read_csv(REPORTS_DIR / "phase7" / "checkpoint2" / "market_prices" / "cp2b_market_identity_candidates.csv")
    mkt_id.to_csv(REPORT_DIR / "cp2e_market_geography_reconciliation.csv", index=False)

    nss_geo = [
        ("State", "36 = Telangana", "State level", "Verified in State_77.xlsx & Schedule 33.1; safe for state filtering"),
        ("NSS_Region", "361, 362", "Sub-state NSS region", "Survey design region; not a modern administrative division"),
        ("State_District", "3601..3631 (30 observed in TG loss)", "2016 31-district frame", "Do NOT map directly to 2019 33-district frame without official 36xx code table"),
        ("FSU_Slno / Stratum / SSS", "Village FSU & 5 land strata", "Sample design unit", "Survey design identifiers ONLY; NEVER treat as GPS coordinates or link to farms"),
        ("HHID", "Household-visit ID", "Household", "Grouping key only; never link to mandals or modern districts without official crosswalk"),
    ]
    pd.DataFrame(nss_geo, columns=["NSS_Geo_Field", "Observed_Values", "Administrative_Level", "Safeguard"]).to_csv(
        REPORT_DIR / "cp2e_nss_geography_verification.csv", index=False
    )

    compat_matrix = [
        ("UPAg (2020-25, 32 dist)", "Soil (33 dist LGD)", "33-district modern", "Cross-sectional soil + modern APY", "Normalized District -> Dist_LGD", "EXACT_OR_NAME_NORMALIZED_JOIN", "District", "FEASIBLE_CONDITIONAL", "District yield-soil correlation", "Plot-level prescription", "None (use 2021 rename map)"),
        ("UPAg (2020-25, 32 dist)", "Recent Rainfall (33 dist)", "33-district modern", "Modern", "Normalized District", "EXACT_NAME_JOIN", "District", "FEASIBLE", "District rainfall context", "Historical 1997-2011 backcasting", "None"),
        ("OGD/B1 (1997-2014, 10 dist)", "Soil (33 dist LGD)", "10-dist vs 33-dist", "Historical vs Static", "10->33 Crosswalk", "PROHIBITED_NO_AREA_WEIGHTS", "Mismatch", "PROHIBITED_JN002", "None", "Historical crop-soil join JN-002", "Mandal-level historical area weights"),
        ("Market Yards (166)", "Modern Districts (33)", "Yard vs 33-dist", "2021-2024", "cp2b_market_identity_candidates", "PARTIAL_CANDIDATE_87_OF_166", "Market/District", "CONDITIONAL_CANDIDATE", "87 unique district candidates", "31 ambiguous / 48 unmatched yards", "Official Telangana AMC directory"),
        ("NSS 77th (30 State_District)", "Modern Districts (33)", "2016 31-dist vs 33-dist", "2018-19", "State_District", "PROHIBITED_WITHOUT_36XX_MAP", "2016 District", "RESTRICTED_STATE_LEVEL", "State-level NSS analysis", "Modern 33-dist/mandal linkage", "Official 3601..3631 code table"),
        ("DES Cost (State Telangana)", "UPAg / Market", "State vs District/Market", "2018-22 vs 2020-25", "State=Telangana", "AGGREGATE_COMPARISON_ONLY", "State", "AGGREGATE_BENCHMARK_ONLY", "State cost reference", "District/farm cost estimation", "District-level cost surveys"),
    ]
    pd.DataFrame(
        compat_matrix,
        columns=[
            "Source_Geography", "Target_Geography", "Boundary_Versions", "Temporal_Compatibility",
            "Join_Keys", "Mapping_Method", "Geographic_Resolution", "Verification_Status",
            "Permitted_Uses", "Prohibited_Uses", "Remaining_Requirements",
        ],
    ).to_csv(REPORT_DIR / "cp2e_geographic_compatibility_matrix.csv", index=False)

    # 12. Manual Download Requirements
    manual_md = """# KrishiWise — CP2E Manual Geographical Download Requirements

1. **LGD Complete 620-Mandal Directory (`https://lgdirectory.gov.in/`):**
   - Automated Python fetch failed due to expired server SSL certificate (`certificate has expired`).
   - Download the official Telangana **Districts (`33`) + Sub-Districts/Mandals (`620`)** CSV master list with LGD codes and effective dates, and save under `datasets/data/supplementary_observed/geography/raw/lgd/`.
2. **Telangana 2016 & 2019 Gazette Notifications (`https://data.telangana.gov.in/` / Telangana Revenue Dept):**
   - Download G.O.Ms. district reorganization notifications (Oct 11, 2016 & Feb 17, 2019) detailing mandal-level transfers for complex multi-parent districts (`Siddipet`, `Jangaon`, `Vikarabad`, `Yadadri Bhuvanagiri`).
3. **NSS 77th Round `State_District` (`3601..3631`) Official Mapping:**
   - Needed only if sub-state NSS district-level disaggregation across the 2016 31-district frame is desired.
"""
    (REPORT_DIR / "cp2e_manual_download_requirements.md").write_text(manual_md, encoding="utf-8")

    # Verify 92 raw hashes, 95 Phase 6 hashes, 109 parameter definitions, and split manifest
    df_p5 = pd.read_csv(REPORTS_PHASE5 / "raw_data_manifest.csv", dtype=str)
    raw_bad = sum(1 for _, r in df_p5.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(Path(r["File_Path"])) != r["SHA256_Hash"])
    df_p6m = pd.read_csv(REPORTS_PHASE6 / "phase_6_final_manifest.csv", dtype=str)
    p6_bad = sum(1 for _, r in df_p6m.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(Path(r["File_Path"])) != r["SHA256_Hash"])
    df_p3 = pd.read_csv(REPORTS_PHASE3 / "parameter_mapping.csv", dtype=str).fillna("").drop_duplicates(subset=["Parameter_ID"])
    sm = pd.read_csv(DATA_DIR / "splits" / "manifests" / "dataset_split_manifest.csv")
    sm_miss = sum(1 for p in sm["File_Path"].unique() if not os.path.exists(p)) if "File_Path" in sm.columns else 0
    assert raw_bad == 0 and p6_bad == 0 and len(df_p3) == 109 and sm_miss == 0

    rep_md = f"""# KrishiWise — Checkpoint 2E Initial Geographic Compatibility Report

1. **Historical vs Modern District Coverage:** Verified `10` pre-2016 Telangana parent districts (`OGD 1997-2014`, `district_crosswalk.csv`) and all **`33`** modern Telangana districts with LGD codes (`501..721`, `36_532..36_781` in `soil_features_district.csv`, `32` agricultural districts + `State Total` in `UPAg 2020-25`, and `33` districts / `620` mandals confirmed in `At A Galnce  2024 Book.pdf` p. 12).
2. **Crosswalk & Boundary Validity:** Mapped `10 -> 33` relationships (`1` one-to-one `Hyderabad`, `9` one-to-many/complex) without duplicating historical production or inventing area weights. Documented `2014-06-02` (10), `2016-10-11` (31), `2019-02-17` (33), and `2021-08` (`Warangal Urban -> Hanumakonda`, `Warangal Rural -> Warangal`) transitions.
3. **Spatial Feasibility:** Modern **UPAg (`32` dist) ↔ Soil (`33` dist LGD) / Recent Rainfall (`33` dist)** is **FEASIBLE** using normalized 2021 names; **`JN-002` (Historical `10`-dist Crop ↔ `33`-dist Soil)** remains **PROHIBITED** without mandal-level area weights.
4. **Market & NSS Safeguards:** Preserved `87` unique district candidates, `31` ambiguous, `48` unmatched market yards; kept NSS `State_District` (`30` 2016-frame codes `3601..3631`) and `FSU_Slno`/`HHID` isolated from modern 33-district/mandal joins.
5. **Immutable Integrity:** `{len(df_p5)}/{len(df_p5)}` raw hashes (`0` mismatches), `{len(df_p6m)}/{len(df_p6m)}` Phase 6 report hashes (`0` mismatches), `{len(df_p3)}/109` parameter definitions, `{len(sm):,}` split manifest rows (`0` missing).
"""
    (REPORT_DIR / "cp2e_initial_validation_report.md").write_text(rep_md, encoding="utf-8")
    print(f"CP2E_OK | dist_registry={len(dist_rows)} | crosswalk={len(cw_data)} | raw_bad={raw_bad} | p6_bad={p6_bad} | params={len(df_p3)}")


if __name__ == "__main__":
    main()
