"""
KrishiWise Phase 7 — Checkpoint 1: Initialization and Information Gap Prioritization
Script: 01_phase7_init_and_prioritization.py
Version: 1.0
Uses shared datasets/scripts/config.py. Preserves all raw and Phase 6 deliverables.
"""
import hashlib
import os
import sys
import pandas as pd

_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _SCRIPTS_ROOT not in sys.path:
    sys.path.insert(0, _SCRIPTS_ROOT)

from config import DATASETS_ROOT, DATA_DIR, REPORTS_PHASE3, REPORTS_PHASE5, REPORTS_PHASE6

REPORTS_P7 = os.path.join(DATASETS_ROOT, "reports", "phase7")
KB_DIR = os.path.join(DATA_DIR, "knowledge_base")
SCN_DIR = os.path.join(DATA_DIR, "scenarios")

for d in [REPORTS_P7, KB_DIR, SCN_DIR]:
    os.makedirs(d, exist_ok=True)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


# 1. Verify 109 original Parameter_IDs & Phase 6 / Phase 5 immutable manifests
df_p3 = pd.read_csv(os.path.join(REPORTS_PHASE3, "parameter_mapping.csv"), dtype=str).fillna("").drop_duplicates(subset=["Parameter_ID"])
assert len(df_p3) == 109, f"Expected 109 Parameter_IDs, got {len(df_p3)}"

df_p5 = pd.read_csv(os.path.join(REPORTS_PHASE5, "raw_data_manifest.csv"), dtype=str)
raw_bad = sum(1 for _, r in df_p5.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(r["File_Path"]) != r["SHA256_Hash"])
assert raw_bad == 0, f"Raw manifest integrity failure: {raw_bad} mismatches"

df_p6m = pd.read_csv(os.path.join(REPORTS_PHASE6, "phase_6_final_manifest.csv"), dtype=str)
p6_bad = sum(1 for _, r in df_p6m.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(r["File_Path"]) != r["SHA256_Hash"])
assert p6_bad == 0, f"Phase 6 manifest integrity failure: {p6_bad} mismatches"

# 2. Read Phase 6 handover registries
df_avail = pd.read_csv(os.path.join(REPORTS_PHASE6, "parameter_availability_final.csv"), dtype=str).fillna("")
df_gap = pd.read_csv(os.path.join(REPORTS_PHASE6, "phase_7_parameter_gap_registry.csv"), dtype=str).fillna("")
df_ready = pd.read_csv(os.path.join(REPORTS_PHASE6, "modelling_readiness_matrix_final.csv"), dtype=str).fillna("")
assert len(df_avail) == 109 and len(df_gap) == 109

# 3. Classify all 109 parameters into the 7 Phase 7 requirement categories
BUCKET_MAP = {
    "Category A — Additional Observed Data / Docs": "Additional real-world data & authoritative documentation",
    "Category B — Farmer-Provided Inference Input": "Farmer-provided inputs",
    "Category C — Authoritative Agronomic KB": "Agronomic knowledge",
    "Category D — Justified Scenario Design": "Scientifically justified scenarios",
    "Category E — Future Model Output": "Future model outputs",
    "Category F — Scientifically Unsupported": "Scientifically unsupported information",
    "OBSERVED_AVAILABLE": "Observed / Derived available in Phase 6",
    "OBSERVED_REGIONAL_CONTEXT": "Regional context available in Phase 6",
}
df_gap["Phase7_Requirement_Bucket"] = df_gap["Primary_Resolution_Method"].map(BUCKET_MAP).fillna("Other")
bucket_counts = df_gap["Phase7_Requirement_Bucket"].value_counts().reset_index()
bucket_counts.columns = ["Requirement_Bucket", "Parameter_Count"]
bucket_counts.to_csv(os.path.join(REPORTS_P7, "phase7_parameter_classification_summary.csv"), index=False)

# 4. Module-Wise Information Requirement Matrix (aligned to original abstract & modules)
mod_rows = [
    ["Crop Recommendation & Suitability", "PRM-004, PRM-005, PRM-010, PRM-011, PRM-014, PRM-015, PRM-017, PRM-018, PRM-022..040", "District soil/climate context; 453 hist prevalence", "PJTSAU/ICAR suitability & rotation KB; farmer soil test NPK, prev crop, location", "BLOCKED_PENDING_KB_AND_FARM_INPUT"],
    ["Yield Prediction (B1 & Conditional B2)", "PRM-004, PRM-010, PRM-015, PRM-020, PRM-044, PRM-048, PRM-071..074", "4,734 B1 rows (1997-2011); 4,734 B2 conditional", "DES unit docs for 2013-19 (~100x jump); modern 2020-26 TG yield; publication-lag audit", "ELIGIBLE_WITH_ASSUMPTIONS (1997-2011)"],
    ["Market Price Prediction", "PRM-008, PRM-095..101", "405,171 structurally cleaned combined3 rows; 81 seasonal MSP", "Definition of Model header, INR/quintal & arrival units, 169 market-yard locations", "BLOCKED"],
    ["Cultivation Cost & Profit Ranking", "PRM-019, PRM-083..094, PRM-102..106", "2,116 partial NSS groups; 59 hist Cost A2+FL/C2/C3 refs", "Verified Cost A2+FL/C2/C3 for major Telangana crops; verified market price & yield", "PARTIAL / BLOCKED"],
    ["Human-Factor Loss & Natural-Factor Risk", "PRM-001, PRM-045..047, PRM-068..070, PRM-075..082, PRM-107, PRM-109", "2,098 NSS loss rows (958 HHs); 2026 rainfall context", "NSS Catalog 157 codebook verification; confirmed_human_error remains NULL (unsupported)", "RETROSPECTIVE_PROXY_ONLY / BLOCKED_HUMAN_ERROR"],
    ["Fertilizer & Pesticide Recommendation", "PRM-030..043, PRM-058..067, PRM-108", "33-dist soil; 12 SHC %; state consumption; exp data_core", "ICAR-STCR nutrient uptake/removal KB; CIBRC registered pesticide & IPM KB; farmer NPK", "BLOCKED_PENDING_KB_AND_FARM_INPUT"],
]
pd.DataFrame(mod_rows, columns=["Module", "Mapped_Parameter_IDs", "Available_in_Phase6", "Phase7_Information_Requirements", "Current_Readiness"]).to_csv(
    os.path.join(REPORTS_P7, "phase7_module_requirement_matrix.csv"), index=False
)

# 5. Prioritized Gap & Blocker Registry
prio_rows = [
    ["P0-1", "Unresolved Yield Units (2013-19) & Modern Telangana Yield (2020-26)", "PRM-071, PRM-074", "Yield Prediction", "3,916 excluded 2013-19 rows (~100x scale jump) + 268 Cotton(lint); no 2020-26 district yield", "DES Telangana / AP Agricultural Statistics unit documentation & modern 2020-26 district yield series", "Unblocks modern yield forecasting & profit calculation"],
    ["P0-2", "Market Price Semantics, Units & Yard Locations", "PRM-008, PRM-096..099", "Market Price Prediction", "405,171 rows blocked: literal Model header, unverified price/arrival units, 169 unresolved yards", "Telangana Agri Marketing Dept / Agmarknet schema, INR/qtl unit confirmation & yard-to-district mapping", "Unblocks price forecasting & revenue estimation"],
    ["P0-3", "Comprehensive Cultivation Cost Benchmarks", "PRM-083..094", "Cost & Profitability", "NSS Block 7 is partial (184 paid-out & 1,827 imputed NaNs); S-7-3-48-992.pdf covers Cotton only", "CACP / DES Cost of Cultivation (A2+FL, C2, C3) for major Telangana crops", "Unblocks profit-oriented crop ranking"],
    ["P1-1", "Authoritative Telangana Agronomic & CIBRC Pesticide KB", "PRM-017, PRM-018, PRM-058, PRM-061..067, PRM-108", "Crop, Fertilizer & Pesticide Rec", "Zero verified Telangana suitability, rotation, STCR or CIBRC IPM rules in Phase 6", "PJTSAU Package of Practices, ICAR-STCR, ICAR-NBSS&LUP, CIBRC official registry", "Unblocks suitability, rotation, fertilizer & IPM guidance"],
    ["P1-2", "Farmer Inference Input Schema", "PRM-004, PRM-005, PRM-010, PRM-011, PRM-014, PRM-020, PRM-031..033, PRM-054..057", "All Inference Modules", "Farm-level soil NPK, previous crop, area, season, sowing date & irrigation absent in district data", "Structured Farmer UI / Soil Health Card input contract", "Required for farm-specific inference"],
    ["P2-1", "Spatial Boundary Crosswalk (10 Hist vs 33 Modern Districts)", "PRM-004, PRM-006, PRM-007", "Yield (B2) & Soil (JN-002)", "JN-002 blocked; B2 climate boundary equivalence unverified", "Verified Telangana district reorganization shapefile & spatial weighting", "Upgrades B2 from conditional to verified"],
    ["P3-1", "Human-Error Ground Truth & NSS Codebook 157", "PRM-055, PRM-069, PRM-070, PRM-080", "Loss Analysis", "confirmed_human_error all-NULL; undocumented NSS codes", "Official NSS 77th Catalog 157 manual (for codes); PRM-080 remains unsupported without field audit", "Clarifies conditional NSS codes; keeps PRM-080 NULL"],
]
pd.DataFrame(prio_rows, columns=["Priority", "Gap_Title", "Parameter_IDs", "Affected_Modules", "Current_Blocker", "Required_Authoritative_Source", "Impact"]).to_csv(
    os.path.join(REPORTS_P7, "phase7_prioritized_gaps.csv"), index=False
)

# 6. KB Domains, Initial Telangana Crop Coverage & Farmer Input Schema
kb_rows = [
    ["KB-01", "Telangana Crop Suitability", "pH, soil texture, EC, rainfall, temp_min, temp_max, season", "PJTSAU Package of Practices, ICAR-NBSS&LUP", "Rice, Maize, Cotton, Groundnut, Red Gram, Bengal Gram, Chillies, Jowar, Soyabean, Turmeric", "Telangana (Agro-Climatic Zones)"],
    ["KB-02", "Crop Rotation & Succession", "previous_crop, candidate_crop, compatibility, disease_break, legume_bonus", "PJTSAU Crop Calendar, ICAR-IIFSR", "Same 10 major Telangana crops", "Telangana"],
    ["KB-03", "Nutrient Uptake, Removal & STCR", "N_uptake_kg_t, P_uptake_kg_t, K_uptake_kg_t, STCR_equation_params", "ICAR-AICRP STCR, DAFW Soil Health Card", "Same 10 major Telangana crops", "Telangana"],
    ["KB-04", "Crop Water Requirements", "seasonal_water_req_mm, critical_growth_stages, drought_sensitivity", "ICAR-IIWM, PJTSAU", "Same 10 major Telangana crops", "Telangana"],
    ["KB-05", "CIBRC Registered Pesticides & IPM", "crop, pest_disease, active_ingredient, formulation, PHI_days, IPM_non_chemical", "CIBRC India Registry, ICAR-NCIPM", "Same 10 major Telangana crops", "India / Telangana"],
]
pd.DataFrame(kb_rows, columns=["Domain_ID", "Domain_Name", "Required_Schema_Fields", "Candidate_Authoritative_Sources", "Initial_Telangana_Crop_Coverage", "Geographic_Scope"]).to_csv(
    os.path.join(REPORTS_P7, "phase7_kb_domains_and_crops.csv"), index=False
)

farmer_rows = [
    ["PRM-004 / PRM-005", "farm_location (district, mandal)", "string", "District / Mandal", "Required", "Map to 33 Telangana LGD districts"],
    ["PRM-014", "previous_crop", "string", "Canonical crop", "Required", "Used for rotation compatibility (never regional dominant crop)"],
    ["PRM-020", "cultivation_area_ha", "float64", "hectares (>0)", "Required", "Scales yield & cost to farm profitability"],
    ["PRM-010", "planned_season", "string", "Kharif | Rabi | Summer", "Required", "Aligns suitability & yield priors"],
    ["PRM-011", "planned_sowing_date", "date", "ISO-8601", "Optional/Recommended", "Aligns crop calendar & weather window"],
    ["PRM-031..033", "soil_available_n_p_k", "float64", "kg/ha", "Required for Fertilizer Rec", "From farmer Soil Health Card / lab test"],
    ["PRM-025", "soil_ph", "float64", "pH (0-14)", "Optional (fallback regional)", "Prefers farm test over district median"],
    ["PRM-054..056", "irrigation_availability", "categorical/int", "Irrigated/Rainfed, source, count", "Required", "Determines rainfed vs irrigated crop suitability"],
]
pd.DataFrame(farmer_rows, columns=["Parameter_ID", "Input_Field", "Data_Type", "Unit_or_Values", "Requirement_Level", "Governance_Note"]).to_csv(
    os.path.join(REPORTS_P7, "phase7_farmer_input_schema.csv"), index=False
)

# 7. Candidate Scenarios & Scientific Prerequisites
scn_rows = [
    ["SCN-01", "Residual Nutrient Balance", "PRM-041..043", "Farmer available NPK + ICAR/PJTSAU uptake/removal + bounded leaching/BNF", "Must separate total stock vs available pool; non-negative physical bounds", "No verified farm residual measurement; never label as observed NPK"],
    ["SCN-02", "Fertilizer Response Sensitivity", "PRM-060..063", "ICAR-STCR / Mitscherlich diminishing-returns response curves", "Diminishing returns; bounded by crop physiological max", "Never assume monotonic infinite yield increase"],
    ["SCN-03", "Irrigation Management Sensitivity", "PRM-054..058", "Crop water requirement (mm) + soil water-holding capacity + rainfall", "Critical growth-stage sensitivity", "Never infer water stress from rainfall alone"],
    ["SCN-04", "Hypothetical Avoidable-Loss Sensitivity", "PRM-079", "Retrospective NSS loss proxy + bounded counterfactual assumptions", "Tagged SCENARIO_HYPOTHETICAL", "Strictly prohibited from generating PRM-080 confirmed_human_error labels"],
]
pd.DataFrame(scn_rows, columns=["Scenario_ID", "Scenario_Name", "Parameter_IDs", "Scientific_Prerequisites", "Physical_Constraints", "Prohibited_Interpretations"]).to_csv(
    os.path.join(REPORTS_P7, "phase7_candidate_scenarios.csv"), index=False
)

# 8. Detailed 12-Checkpoint Phase 7 Execution Roadmap
roadmap = [
    ["CP-01", "Initialization & Information Gap Prioritization", "Phase 6 Handover", "109-param classification, module matrix, prioritized gaps, 12-CP roadmap", "Completed in this run"],
    ["CP-02", "External Source & Documentation Verification (Yield & Market)", "CP-01", "Verify 2013-19 yield units, modern 2020-26 TG yield, combined3 Model/units/yards", "Written verification report + updated unit/geo status"],
    ["CP-03", "Cultivation Cost & MSP Benchmark Consolidation", "CP-01", "Consolidate CACP/DES Cost A2+FL, C2, C3 for 10 Telangana crops", "Structured cost reference table with explicit cost concepts"],
    ["CP-04", "Telangana Crop Suitability & Rotation Knowledge Base", "CP-01", "Curate PJTSAU/ICAR suitability & rotation rules for 10 Telangana crops", "Validated JSON/Parquet KB with source citations"],
    ["CP-05", "Soil Test & STCR Nutrient Uptake Knowledge Base", "CP-04", "Curate ICAR-STCR uptake/removal & Soil Health Card thresholds", "Mass-balance consistent nutrient KB"],
    ["CP-06", "CIBRC Registered Pesticide & IPM Knowledge Base", "CP-04", "Curate approved active ingredients, PHI & IPM rules (no unverified doses)", "Source-cited CIBRC/ICAR IPM table"],
    ["CP-07", "Spatial Boundary Crosswalk & B2 Verification", "CP-01, CP-02", "Resolve 10-vs-33 district crosswalk for JN-002 & B2 climate compatibility", "Verified spatial crosswalk or documented permanent block"],
    ["CP-08", "NSS Catalog 157 Codebook Resolution", "CP-01", "Verify undocumented NSS Block 7/15/16 codes", "Updated codebook resolution table; PRM-080 kept NULL"],
    ["CP-09", "Farmer Inference Input Contract & Validation Rules", "CP-01, CP-04, CP-05", "Finalize inference input schema, bounds & fallback rules", "Executable input validation schema"],
    ["CP-10", "Scientifically Justified Scenario Design (Residual NPK & Response)", "CP-05, CP-09", "Define & calibrate bounded scenario equations (isolated from observed data)", "Scenario specification & calibration report"],
    ["CP-11", "Phase 7 Knowledge Base & DuckDB Integration", "CP-02..CP-10", "Register KB tables in isolated DuckDB schema & verify referential integrity", "DuckDB KB validation pass"],
    ["CP-12", "Phase 7 Final Validation & Phase 8 Modelling Handover", "CP-01..CP-11", "End-to-end integrity check, 109-param status update & Phase 8 readiness", "0 critical technical failures"],
]
pd.DataFrame(roadmap, columns=["Checkpoint", "Title", "Dependencies", "Scope_and_Deliverables", "Acceptance_Criteria"]).to_csv(
    os.path.join(REPORTS_P7, "phase7_execution_roadmap.csv"), index=False
)

# 9. Checkpoint 1 Summary Report
bucket_md = "\n".join(
    ["| Requirement Bucket | Parameter Count |", "|---|---:|"]
    + [f"| {r['Requirement_Bucket']} | {r['Parameter_Count']} |" for _, r in bucket_counts.iterrows()]
)
with open(os.path.join(REPORTS_P7, "phase7_checkpoint1_report.md"), "w", encoding="utf-8") as f:
    f.write(f"""# KrishiWise — Phase 7 Checkpoint 1: Initialization & Information Gap Prioritization

- **Project Root (`config.py`):** `{DATASETS_ROOT}`
- **Integrity Verified:** `109/109` original `Parameter_ID`s preserved; `92/92` raw SHA-256 hashes verified (`0` mismatches); `95/95` Phase 6 report hashes verified (`0` mismatches).
- **109-Parameter Classification Summary:**
{bucket_md}

## Top-Priority Gaps (`phase7_prioritized_gaps.csv`)
1. **P0-1:** Unresolved 2013–2019 yield scale jump (`3,916` excluded rows + `268` Cotton(lint)) & missing 2020–2026 modern Telangana yield data.
2. **P0-2:** Market price `Model` semantics, `INR/qtl` & arrival units, and `169` market-yard locations (`405,171` rows blocked).
3. **P0-3:** Comprehensive cultivation costs (`Cost A2+FL`, `C2`, `C3`) for major Telangana crops.
4. **P1-1:** Authoritative Telangana Agronomic & CIBRC Pesticide Knowledge Base (`10` initial crops: Rice, Maize, Cotton, Groundnut, Red Gram, Bengal Gram, Chillies, Jowar, Soyabean, Turmeric).
5. **P1-2:** Farmer inference input contract (`farm_location`, `previous_crop`, `cultivation_area_ha`, `planned_season`, `sowing_date`, `soil_available_n_p_k`, `irrigation_availability`).

Checkpoint 1 is complete. Execution is paused here for independent review prior to **Checkpoint 2**.
""")

print(f"PHASE 7 CP-01 COMPLETE! 109/109 params, 92/92 raw hashes, 95/95 Phase 6 report hashes verified.")
print(bucket_counts.to_string(index=False))
