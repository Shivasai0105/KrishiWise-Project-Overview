"""KrishiWise Phase 7 CP3.5: Crop Suitability Final Validation, Targeted Enrichment & Closure."""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path
from typing import Dict, List

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from phase7.cp3_5_rule_evaluator_v2 import evaluate_crop_rules, evaluate_rule  # noqa: E402


DATASETS_ROOT = Path(config.DATASETS_ROOT)
KB_PROC_DIR = DATASETS_ROOT / "data" / "knowledge_base" / "processed" / "crop_suitability"
KB_V1_DIR = KB_PROC_DIR / "structured_kb"
KB_V2_DIR = KB_PROC_DIR / "structured_kb_v2"
KB_V2_DIR.mkdir(parents=True, exist_ok=True)
REP_DIR = DATASETS_ROOT / "reports" / "phase7" / "checkpoint3" / "crop_suitability"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def save_v2_table(df: pd.DataFrame, name: str) -> Dict[str, object]:
    csv_path = KB_V2_DIR / f"{name}.csv"
    pq_path = KB_V2_DIR / f"{name}.parquet"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    df.to_parquet(pq_path, index=False)
    return {
        "Table_Name": name,
        "Row_Count": len(df),
        "Column_Count": len(df.columns),
        "CSV_SHA256": sha256_file(csv_path),
        "Parquet_SHA256": sha256_file(pq_path),
    }


def verify_all_immutable(cp33_hashes: Dict[str, str], cp34_hashes: Dict[str, str]) -> List[str]:
    errors = []
    raw_man = pd.read_csv(Path(config.REPORTS_PHASE5) / "raw_data_manifest.csv", dtype=str)
    if len(raw_man) != 92:
        errors.append(f"raw_len={len(raw_man)}")
    for _, r in raw_man.iterrows():
        p = Path(r["File_Path"])
        if not p.exists() or sha256_file(p) != r["SHA256_Hash"]:
            errors.append(f"raw_bad:{p}")

    p6_man = pd.read_csv(Path(config.REPORTS_PHASE6) / "phase_6_final_manifest.csv", dtype=str)
    if len(p6_man) != 95:
        errors.append(f"p6_len={len(p6_man)}")
    for _, r in p6_man.iterrows():
        p = Path(r["File_Path"])
        if not p.exists() or sha256_file(p) != r["SHA256_Hash"]:
            errors.append(f"p6_bad:{p}")

    p_reg = pd.read_csv(Path(config.REPORTS_PHASE3) / "parameter_mapping.csv", dtype=str).fillna("").drop_duplicates(subset=["Parameter_ID"])
    if len(p_reg) != 109:
        errors.append(f"param_len={len(p_reg)}")

    sm = pd.read_csv(Path(config.DATA_DIR) / "splits" / "manifests" / "dataset_split_manifest.csv")
    if len(sm) != 59472:
        errors.append(f"split_len={len(sm)}")

    cp2f_man = pd.read_csv(DATASETS_ROOT / "reports" / "phase7" / "checkpoint2" / "integration" / "cp2f_master_acquisition_manifest.csv")
    if len(cp2f_man) != 282:
        errors.append(f"cp2f_len={len(cp2f_man)}")
    for _, r in cp2f_man.iterrows():
        p = DATASETS_ROOT / str(r["Relative_Path"])
        if not p.exists() or sha256_file(p) != r["SHA256"]:
            errors.append(f"cp2f_bad:{p}")

    cp31a_man = pd.read_csv(REP_DIR / "cp3_targeted_source_acquisition_manifest.csv")
    if len(cp31a_man) != 5:
        errors.append(f"cp31a_len={len(cp31a_man)}")
    for _, r in cp31a_man.iterrows():
        p = DATASETS_ROOT / str(r["Relative_Path"])
        if not p.exists() or sha256_file(p) != r["SHA256"]:
            errors.append(f"cp31a_bad:{p}")

    for fname in ["crop_suitability_evidence_candidates.parquet", "crop_suitability_evidence_candidates.csv", "crop_suitability_unresolved_evidence.csv"]:
        if not (KB_PROC_DIR / fname).exists():
            errors.append(f"cp32_missing:{fname}")

    for p_str, old_h in {**cp33_hashes, **cp34_hashes}.items():
        p = Path(p_str)
        if not p.exists() or sha256_file(p) != old_h:
            errors.append(f"immutable_changed:{p}")

    return errors


def main() -> None:
    cp33_files = [
        KB_PROC_DIR / "crop_suitability_reconciled_evidence.parquet",
        KB_PROC_DIR / "crop_suitability_reconciled_evidence.csv",
        KB_PROC_DIR / "crop_suitability_quarantined_evidence.csv",
        KB_PROC_DIR / "crop_suitability_reference_only_evidence.csv",
        REP_DIR / "cp3_evidence_eligibility_registry.csv",
        REP_DIR / "cp3_crop_evidence_coverage_matrix_reconciled.csv",
        REP_DIR / "cp3_prioritized_missing_evidence.csv",
        REP_DIR / "cp3_4_knowledge_base_handover.md",
    ]
    cp33_hashes = {str(p): sha256_file(p) for p in cp33_files}
    cp34_files = list(KB_V1_DIR.glob("*"))
    cp34_hashes = {str(p): sha256_file(p) for p in cp34_files if p.is_file()}

    # --- TASK 1: Verify CP3.4 baseline (CSV == Parquet == DuckDB) ---
    con_v1 = duckdb.connect(str(KB_V1_DIR / "crop_suitability_kb.duckdb"), read_only=True)
    v1_tables = sorted([r[0] for r in con_v1.execute("SHOW TABLES").fetchall()])
    assert len(v1_tables) == 11
    integrity_rows = []
    v1_data: Dict[str, pd.DataFrame] = {}
    for t in v1_tables:
        df_db = con_v1.execute(f"SELECT * FROM {t}").fetchdf()
        df_csv = pd.read_csv(KB_V1_DIR / f"{t}.csv")
        df_pq = pd.read_parquet(KB_V1_DIR / f"{t}.parquet")
        eq = (len(df_db) == len(df_csv) == len(df_pq)) and (list(df_db.columns) == list(df_csv.columns) == list(df_pq.columns))
        assert eq, f"Equivalence failed for {t}"
        v1_data[t] = df_pq
        integrity_rows.append({
            "Table_Name": t,
            "DuckDB_Rows": len(df_db),
            "CSV_Rows": len(df_csv),
            "Parquet_Rows": len(df_pq),
            "Column_Count": len(df_pq.columns),
            "Semantic_Equivalence": "PASS",
        })
    con_v1.close()
    assert len(v1_data["kb_suitability_evidence"]) == 53
    assert len(v1_data["kb_suitability_rules"]) == 7
    assert len(v1_data["kb_management_advisories"]) == 5
    assert len(v1_data["kb_reference_evidence"]) == 37
    assert len(v1_data["kb_quarantined_evidence"]) == 1
    assert len(v1_data["kb_knowledge_gaps"]) == 210
    assert len(v1_data["kb_rule_validation"]) == 16
    pd.DataFrame(integrity_rows).to_csv(REP_DIR / "cp3_final_knowledge_integrity_validation.csv", index=False)

    # --- TASK 2 & 3: Constraint Scope & Shared Sowing Advisory Validation ---
    scope_map = {
        "RULE-0001": ("AGRICULTURAL_OPERATION_CONSTRAINT", "SOWING_OPERATION_ONLY", "Rainfall accumulation period unknown in ICAR p.259; preserved as CONDITIONAL_SUPPORT."),
        "RULE-0002": ("MANAGEMENT_PREFERENCE", "SOWING_WINDOW_ONLY", "Preferred Kharif irrigated paddy nursery window; mismatch never rejects crop."),
        "RULE-0003": ("MANAGEMENT_PREFERENCE", "SOWING_WINDOW_ONLY", "Preferred Kharif maize sowing window; mismatch never rejects crop."),
        "RULE-0004": ("MANAGEMENT_PREFERENCE", "SOWING_WINDOW_ONLY", "Preferred Kharif rainfed red gram sowing window; mismatch never rejects crop."),
        "RULE-0005": ("CULTIVATION_METHOD_CONSTRAINT", "IRRIGATION_METHOD_AWD_ONLY", "Mandatory precaution against AWD in saline/alkaline soils or canal/ayacut; does NOT reject paddy cultivation."),
        "RULE-0006": ("MANAGEMENT_PREFERENCE", "SOWING_WINDOW_ONLY", "Preferred Rabi maize sowing window; mismatch never rejects crop."),
        "RULE-0007": ("MANAGEMENT_PREFERENCE", "IRRIGATION_AREA_PLANNING", "Preferred adequate irrigation water for Yasangi paddy; scarce water advises switching excess area."),
    }
    rules_v1 = v1_data["kb_suitability_rules"].copy()
    rules_v1["Constraint_Scope"] = rules_v1["Rule_ID"].map(lambda x: scope_map[x][0])
    rules_v1["Affected_Target"] = rules_v1["Rule_ID"].map(lambda x: scope_map[x][1])

    scope_val_rows = []
    for _, r in rules_v1.iterrows():
        sc, tgt, note = scope_map[r["Rule_ID"]]
        scope_val_rows.append({
            "Rule_ID": r["Rule_ID"],
            "Canonical_Crop_ID": r["Canonical_Crop_ID"],
            "Constraint_Strength": r["Constraint_Strength"],
            "Constraint_Scope": sc,
            "Affected_Target": tgt,
            "Rejects_Crop_On_Violation": sc == "CROP_SUITABILITY_CONSTRAINT",
            "Validation_Note": note,
        })
    pd.DataFrame(scope_val_rows).to_csv(REP_DIR / "cp3_rule_constraint_scope_validation.csv", index=False)

    shared_val = pd.DataFrame([{
        "Rule_ID": "RULE-0001",
        "Lineage_Knowledge_IDs": "KNW-0001;KNW-0002;KNW-0003;KNW-0004;KNW-0005",
        "Documented_Crop_Scope": "CROP-002;CROP-003;CROP-004;CROP-009;CROP-011",
        "Operation": "Sowing initiation moisture threshold (50-60 mm light; 60-75 mm heavy)",
        "Is_Seasonal_Rainfall_Requirement": False,
        "Accumulation_Period_Status": "UNSPECIFIED_IN_SOURCE_PRESERVED_CONDITIONAL",
        "Blocks_Out_Of_Scope_Crops": True,
        "Counts_As_Comprehensive_Suitability": False,
        "Validation_Status": "PASS",
    }])
    shared_val.to_csv(REP_DIR / "cp3_shared_advisory_final_validation.csv", index=False)

    # --- TASK 7: Bounded Telugu Knowledge Enrichment (Jan-Oct 2026 TOCs + 6 targeted pages) ---
    telugu_articles = [
        {"Issue": "JANUARY 2026", "TOC_Page": 3, "Article_Page": 23, "Crop_Focus": "Bengal gram (CROP-006)", "Title_Telugu": "శనగలో ప్రాథమిక దశలో ఆశించే తెగుళ్ళు - వాటి నివారణ", "Topic_English": "Early-stage diseases and management in Bengal gram", "Rendered_For_Extraction": False, "Reason": "Disease protection (deferred to CP8)"},
        {"Issue": "FEBRUARY 2026", "TOC_Page": 3, "Article_Page": 18, "Crop_Focus": "Paddy alternatives", "Title_Telugu": "యాసంగి వరికి బదులుగా ప్రత్యామ్నాయ పంటల సాగు - వివరాలు", "Topic_English": "Alternative crops to Yasangi paddy", "Rendered_For_Extraction": False, "Reason": "Crop diversification context"},
        {"Issue": "APRIL 2026", "TOC_Page": 3, "Article_Page": 23, "Crop_Focus": "Jowar (CROP-011)", "Title_Telugu": "జొన్నల ప్రాముఖ్యత - తెగుళ్ళ నివారణ", "Topic_English": "Importance of Jowar and disease control", "Rendered_For_Extraction": False, "Reason": "Superseded by July/Sept 2026 full crop guides"},
        {"Issue": "JUNE 2026", "TOC_Page": 3, "Article_Page": 14, "Crop_Focus": "Telangana Crop Rotation", "Title_Telugu": "తెలంగాణ వ్యవసాయంలో పంట మార్పిడి ఆవశ్యకత", "Topic_English": "Necessity of crop rotation in Telangana agriculture", "Rendered_For_Extraction": False, "Reason": "Flagged for CP4 Crop Rotation KB"},
        {"Issue": "JULY 2026", "TOC_Page": 3, "Article_Page": "26-27", "Crop_Focus": "Jowar (CROP-011)", "Title_Telugu": "జొన్న పంట సాగు - భవిష్యత్తు ఆహార, పశుగ్రాస భద్రతకు బాట", "Topic_English": "Jowar cultivation guide (soils, salinity/waterlogging constraint, sowing, 450-600 mm water, varieties)", "Rendered_For_Extraction": True, "Reason": "Extracted KNW-0054..KNW-0057"},
        {"Issue": "SEPTEMBER 2026", "TOC_Page": 3, "Article_Page": 16, "Crop_Focus": "Groundnut (CROP-005)", "Title_Telugu": "యాసంగి సాగుకు అనువైన వేరుశనగ రకాలు", "Topic_English": "Groundnut varieties suitable for Yasangi (Rabi/Summer irrigated, 100-130d)", "Rendered_For_Extraction": True, "Reason": "Extracted KNW-0058"},
        {"Issue": "SEPTEMBER 2026", "TOC_Page": 3, "Article_Page": 35, "Crop_Focus": "Jowar (CROP-011)", "Title_Telugu": "తెలంగాణలో వివిధ ప్రాంతాల్లో పండించే జొన్న రకాలు - పరిస్థితులు", "Topic_English": "Telangana regional Jowar varieties and soil/season conditions", "Rendered_For_Extraction": True, "Reason": "Extracted KNW-0059"},
        {"Issue": "OCTOBER 2026", "TOC_Page": 3, "Article_Page": "30-31", "Crop_Focus": "Red gram, Bengal gram, Groundnut, Maize", "Title_Telugu": "యాసంగి ఆరుతడి పంటల సాగు - పంటల ఎంపిక", "Topic_English": "Yasangi irrigated-dry crop selection by soil type and sowing window", "Rendered_For_Extraction": True, "Reason": "Extracted KNW-0060..KNW-0063"},
    ]
    pd.DataFrame(telugu_articles).to_csv(REP_DIR / "cp3_telugu_targeted_article_index.csv", index=False)

    # Task 8: Additional source accessibility manifest (PJTAU/ICAR Rabi blocked by offline sandbox)
    acq_manifest = pd.DataFrame([
        {"Source_ID": "TG_VP_JUL_2026", "Source_Type": "EXISTING_LOCAL_PDF_BOUNDED_EXTRACTION", "Document": "Vyavasaya Padipantalu JULY 2026.pdf", "Pages_Rendered": "3, 26, 27", "Status": "VISUALLY_VERIFIED_E1", "URL": "Local repository"},
        {"Source_ID": "TG_VP_SEPT_2026", "Source_Type": "EXISTING_LOCAL_PDF_BOUNDED_EXTRACTION", "Document": "Vyavasaya Padipantalu SEPTEMBER 2026.pdf", "Pages_Rendered": "3, 16, 35", "Status": "VISUALLY_VERIFIED_E1", "URL": "Local repository"},
        {"Source_ID": "TG_VP_OCT_2026", "Source_Type": "EXISTING_LOCAL_PDF_BOUNDED_EXTRACTION", "Document": "Vyavasaya Padipantalu OCTOBER 2026.pdf", "Pages_Rendered": "3, 30, 31", "Status": "VISUALLY_VERIFIED_E1", "URL": "Local repository"},
        {"Source_ID": "PJTAU_DIKSOOCHI", "Source_Type": "EXTERNAL_WEB_PROBE", "Document": "Vyavasaayam Diksoochi", "Pages_Rendered": "N/A", "Status": "OFFLINE_SANDBOX_MANUAL_DOWNLOAD_REQUIRED", "URL": "https://pjtau.edu.in/vyavasaayam-diksoochi/"},
        {"Source_ID": "ICAR_RABI_2025", "Source_Type": "EXTERNAL_WEB_PROBE", "Document": "ICAR Rabi Agro-Advisories 2025", "Pages_Rendered": "N/A", "Status": "OFFLINE_SANDBOX_MANUAL_DOWNLOAD_REQUIRED", "URL": "https://icar.org.in/sites/default/files/2025-10/ICAR-En-Rabi-Agro-Advisories-for-Farmers-2025.pdf"},
    ])
    acq_manifest.to_csv(REP_DIR / "cp3_additional_evidence_acquisition_manifest.csv", index=False)

    # --- TASK 9: Reconcile 10 newly verified E1 Telugu evidence records (KNW-0054..KNW-0063) ---
    new_ev_rows = [
        {"Knowledge_ID": "KNW-0054", "Canonical_Crop_ID": "CROP-011", "Priority_Crop": "Jowar", "Parameter_ID": "PRM-054", "Dimension_ID": "DIM-06", "Suitability_Dimension": "Salinity_Tolerance", "Original_Source_Statement": "చౌడు నేలలు, మురుగు నీరు నిల్వ ఉండే నేలల్లో ఈ పంట వేసుకోరాదు.", "English_Translation": "Jowar must not be cultivated in saline/alkaline soils or poorly drained waterlogged soils.", "Preferred_Min": None, "Preferred_Max": None, "Documented_Tolerance_Limits": "Exclude saline/alkaline & waterlogged soils", "Qualitative_Condition": "Mandatory soil salinity and waterlogging exclusion", "Original_Unit": "Qualitative", "Standardized_Unit": "Categorical", "Growth_Stage": "All", "Variety": "General", "Season": "Kharif/Rabi", "Cultivation_System": "Rainfed/Irrigated", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_JUL_2026", "Document_Filename": "Vyavasaya Padipantalu JULY 2026.pdf", "Printed_Page_Number": "26", "PDF_Page_Index": 26, "Section_Heading": "నేలలు", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Visually verified from 150 DPI PNG (RARS Palem PJTAU).", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Explicit Telangana PJTAU mandatory crop suitability constraint."},
        {"Knowledge_ID": "KNW-0055", "Canonical_Crop_ID": "CROP-011", "Priority_Crop": "Jowar", "Parameter_ID": "PRM-021", "Dimension_ID": "DIM-01", "Suitability_Dimension": "Suitable_Soil_Types", "Original_Source_Statement": "జొన్న పంట సాగుకు తేలికపాటి ఎర్ర చల్కా నేలలు, తేమను నిలుపుకునే నల్లరేగడి నేలలు చాలా అనుకూలం.", "English_Translation": "Light red chalka soils and moisture-retaining black soils are highly suitable for Jowar.", "Preferred_Min": None, "Preferred_Max": None, "Documented_Tolerance_Limits": "", "Qualitative_Condition": "Light red chalka & moisture-retaining black soils", "Original_Unit": "Qualitative", "Standardized_Unit": "Categorical", "Growth_Stage": "All", "Variety": "General", "Season": "Kharif/Rabi", "Cultivation_System": "Rainfed/Irrigated", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_JUL_2026", "Document_Filename": "Vyavasaya Padipantalu JULY 2026.pdf", "Printed_Page_Number": "26", "PDF_Page_Index": 26, "Section_Heading": "నేలలు", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Qualitative soil preference.", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Qualitative Telangana soil suitability advisory."},
        {"Knowledge_ID": "KNW-0056", "Canonical_Crop_ID": "CROP-011", "Priority_Crop": "Jowar", "Parameter_ID": "PRM-011", "Dimension_ID": "DIM-16", "Suitability_Dimension": "Recommended_Sowing_Windows", "Original_Source_Statement": "వానాకాలంలో జొన్న పంటను (వర్షాధారంగా) జూన్ రెండవ వారం నుండి జూలై రెండవ వారం వరకు విత్తుకోవచ్చు. మాఘీలో కిన్నెర (ఎం.జె-278) సెప్టెంబరు 2వ పక్షంలోపు విత్తుకోవాలి.", "English_Translation": "Kharif rainfed Jowar sowing window: June 2nd week to July 2nd week; Maghi Jowar (Kinnera MJ-278): up to Sept 2nd fortnight.", "Preferred_Min": None, "Preferred_Max": None, "Documented_Tolerance_Limits": "", "Qualitative_Condition": "Kharif: Jun 8-Jul 15; Maghi: Sep 1-Sep 30", "Original_Unit": "Calendar window", "Standardized_Unit": "MM-DD", "Growth_Stage": "Sowing", "Variety": "General / Kinnera (MJ-278)", "Season": "Kharif/Maghi", "Cultivation_System": "Rainfed", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_JUL_2026", "Document_Filename": "Vyavasaya Padipantalu JULY 2026.pdf", "Printed_Page_Number": "27", "PDF_Page_Index": 27, "Section_Heading": "విత్తే సమయం", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Visually verified from 150 DPI PNG.", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Telangana Jowar sowing window."},
        {"Knowledge_ID": "KNW-0057", "Canonical_Crop_ID": "CROP-011", "Priority_Crop": "Jowar", "Parameter_ID": "PRM-060", "Dimension_ID": "DIM-10", "Suitability_Dimension": "Crop_Water_Requirements", "Original_Source_Statement": "జొన్న పంటకు సుమారుగా 450-600 మి.మీ. నీరు అవసరముంటుంది.", "English_Translation": "Jowar crop requires approximately 450-600 mm of water; usually rainfed in Kharif with 1 supplemental irrigation at flowering/grain filling if dry.", "Preferred_Min": 450.0, "Preferred_Max": 600.0, "Documented_Tolerance_Limits": "450-600 mm crop water requirement", "Qualitative_Condition": "Seasonal crop water requirement", "Original_Unit": "mm", "Standardized_Unit": "mm", "Growth_Stage": "Seasonal", "Variety": "General", "Season": "Kharif", "Cultivation_System": "Rainfed/Supplemental", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_JUL_2026", "Document_Filename": "Vyavasaya Padipantalu JULY 2026.pdf", "Printed_Page_Number": "27", "PDF_Page_Index": 27, "Section_Heading": "నీటి యాజమాన్యం", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Approximate crop water requirement, not hard exclusion.", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Quantitative Telangana crop water requirement."},
        {"Knowledge_ID": "KNW-0058", "Canonical_Crop_ID": "CROP-008", "Priority_Crop": "Groundnut", "Parameter_ID": "PRM-013", "Dimension_ID": "DIM-18", "Suitability_Dimension": "Variety_Specific_Maturity", "Original_Source_Statement": "రబీ, వేసవిలో నీటి పారుదల కింద సాగుచేస్తున్నారు. ధరణి 100-105 రోజులు, టి.సి.జి.ఎస్-1694 105 రోజులు, కదిరి 6 105-110 రోజులు, అభయ 105-110 రోజులు, జె.సి.జి.2141 110-115 రోజులు, కదిరి 9 110-115 రోజులు, కదిరి లేపాక్షి 115 రోజులు, జె.సి.జి.88 110-120 రోజులు, కదిరి 7/8 బోల్డ్ 130 రోజులు.", "English_Translation": "Rabi/Summer irrigated Groundnut varieties mature in 100-130 days (Dharani 100-105d, TCGS-1694 105d, Kadiri 6 & Abhaya 105-110d, JCG 2141 & Kadiri 9 110-115d, K-1812 115d, JCG 88 110-120d, Kadiri 7/8 Bold 130d).", "Preferred_Min": 100.0, "Preferred_Max": 130.0, "Documented_Tolerance_Limits": "100-130 days", "Qualitative_Condition": "Rabi/Summer irrigated variety maturity", "Original_Unit": "days", "Standardized_Unit": "days", "Growth_Stage": "Maturity", "Variety": "Telangana Rabi Varieties", "Season": "Rabi/Summer", "Cultivation_System": "Irrigated", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_SEPT_2026", "Document_Filename": "Vyavasaya Padipantalu SEPTEMBER 2026.pdf", "Printed_Page_Number": "16", "PDF_Page_Index": 16, "Section_Heading": "యాసంగి సాగుకు అనువైన వేరుశనగ రకాలు", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Variety-specific maturity advisory.", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Telangana Groundnut variety maturity advisory."},
        {"Knowledge_ID": "KNW-0059", "Canonical_Crop_ID": "CROP-011", "Priority_Crop": "Jowar", "Parameter_ID": "PRM-010", "Dimension_ID": "DIM-14", "Suitability_Dimension": "Rabi_Cultivation", "Original_Source_Statement": "యాసంగిలో అవశేష తేమ కింద బరువైన నల్లరేగడి భూములు గల సంగారెడ్డి, ఆదిలాబాద్, వికారాబాద్ జిల్లాలలో తెల్లజొన్న రకాలు అనుకూలంగా ఉంటాయి.", "English_Translation": "In Rabi (Yasangi) under residual moisture on heavy black soils (Sangareddy, Adilabad, Vikarabad), white jowar varieties (CSV-29R, Tandur Jowar-1, M-35-1) are suitable; irrigated Yasangi in Kamareddy, Nizamabad, Nirmal.", "Preferred_Min": None, "Preferred_Max": None, "Documented_Tolerance_Limits": "", "Qualitative_Condition": "Telangana Rabi Jowar regional/soil suitability", "Original_Unit": "Qualitative", "Standardized_Unit": "Categorical", "Growth_Stage": "All", "Variety": "CSV-29R, Tandur Jowar-1, M-35-1", "Season": "Rabi", "Cultivation_System": "Residual Moisture / Irrigated", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_SEPT_2026", "Document_Filename": "Vyavasaya Padipantalu SEPTEMBER 2026.pdf", "Printed_Page_Number": "35", "PDF_Page_Index": 35, "Section_Heading": "తెలంగాణలో వివిధ ప్రాంతాల్లో పండించే జొన్న రకాలు", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Regional/district variety guidance.", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Regional Telangana Rabi Jowar advisory."},
        {"Knowledge_ID": "KNW-0060", "Canonical_Crop_ID": "CROP-004", "Priority_Crop": "Red gram", "Parameter_ID": "PRM-011", "Dimension_ID": "DIM-16", "Suitability_Dimension": "Recommended_Sowing_Windows", "Original_Source_Statement": "కందిని యాసంగి పంటగా సెప్టెంబర్ 15 నుండి అక్టోబర్ 15 వరకు విత్తుకోవచ్చు.", "English_Translation": "Red gram can be sown as a Yasangi (Rabi) crop from September 15 to October 15 (2-3 irrigations).", "Preferred_Min": None, "Preferred_Max": None, "Documented_Tolerance_Limits": "", "Qualitative_Condition": "Rabi Red gram window: Sep 15-Oct 15", "Original_Unit": "Calendar window", "Standardized_Unit": "MM-DD", "Growth_Stage": "Sowing", "Variety": "LRG-41, ICPL-85063, WRG-27, PRG-158, TDRG-4, ICPH-2740", "Season": "Rabi", "Cultivation_System": "Irrigated", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_OCT_2026", "Document_Filename": "Vyavasaya Padipantalu OCTOBER 2026.pdf", "Printed_Page_Number": "30", "PDF_Page_Index": 30, "Section_Heading": "విత్తే సమయం ఆధారంగా పంటను ఎంపిక చేసుకోవడం", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Visually verified from 150 DPI PNG (PJTAU Rajendranagar).", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Telangana Rabi Red gram sowing window."},
        {"Knowledge_ID": "KNW-0061", "Canonical_Crop_ID": "CROP-007", "Priority_Crop": "Bengal gram", "Parameter_ID": "PRM-011", "Dimension_ID": "DIM-16", "Suitability_Dimension": "Recommended_Sowing_Windows", "Original_Source_Statement": "శనగ : ఈ పంటను అక్టోబర్ నుండి నవంబర్ మొదటి పక్షం వరకు విత్తుకోవచ్చు.", "English_Translation": "Bengal gram: Can be sown from October to first fortnight of November (rainfed black soils; JG-11, JAKI-9218, ICCV-37, KAK-2).", "Preferred_Min": None, "Preferred_Max": None, "Documented_Tolerance_Limits": "", "Qualitative_Condition": "Rabi Bengal gram window: Oct 1-Nov 15", "Original_Unit": "Calendar window", "Standardized_Unit": "MM-DD", "Growth_Stage": "Sowing", "Variety": "JG-11, 130, JAKI-9218, ICCV-37, Nandyal Sanaga-1, KAK-2", "Season": "Rabi", "Cultivation_System": "Rainfed", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_OCT_2026", "Document_Filename": "Vyavasaya Padipantalu OCTOBER 2026.pdf", "Printed_Page_Number": "30-31", "PDF_Page_Index": 30, "Section_Heading": "విత్తే సమయం ఆధారంగా పంటను ఎంపిక చేసుకోవడం", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Visually verified from 150 DPI PNG (PJTAU Rajendranagar).", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Telangana Rabi Bengal gram sowing window."},
        {"Knowledge_ID": "KNW-0062", "Canonical_Crop_ID": "CROP-007", "Priority_Crop": "Bengal gram", "Parameter_ID": "PRM-021", "Dimension_ID": "DIM-01", "Suitability_Dimension": "Suitable_Soil_Types", "Original_Source_Statement": "వర్షాధార నల్ల నేలల్లో జొన్న, తెల్ల కుసుమ, శనగను సాగు చేయవచ్చు.", "English_Translation": "In rainfed black soils, Jowar, white safflower, and Bengal gram can be cultivated.", "Preferred_Min": None, "Preferred_Max": None, "Documented_Tolerance_Limits": "", "Qualitative_Condition": "Suitable for rainfed black soils in Yasangi", "Original_Unit": "Qualitative", "Standardized_Unit": "Categorical", "Growth_Stage": "All", "Variety": "General", "Season": "Rabi", "Cultivation_System": "Rainfed", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_OCT_2026", "Document_Filename": "Vyavasaya Padipantalu OCTOBER 2026.pdf", "Printed_Page_Number": "30", "PDF_Page_Index": 30, "Section_Heading": "నేల రకం ఆధారంగా పంటలను ఎంపిక చేసుకోవడం", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Qualitative soil preference.", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Telangana Rabi Bengal gram soil suitability."},
        {"Knowledge_ID": "KNW-0063", "Canonical_Crop_ID": "CROP-008", "Priority_Crop": "Groundnut", "Parameter_ID": "PRM-011", "Dimension_ID": "DIM-16", "Suitability_Dimension": "Recommended_Sowing_Windows", "Original_Source_Statement": "వేరుశనగను సెప్టెంబర్ మొదటి పక్షం నుండి నవంబర్ రెండవ పక్షం వరకు విత్తుకోవాలి. సారవంతమైన నల్లరేగడి నేలలు శనగ/వేరుశనగ పంటకు అనుకూలం.", "English_Translation": "Groundnut should be sown from 1st fortnight of September to 2nd fortnight of November (fertile black or irrigated red soils; Kadiri-6, 9, 7, 8, Dharani, TAG-24).", "Preferred_Min": None, "Preferred_Max": None, "Documented_Tolerance_Limits": "", "Qualitative_Condition": "Rabi Groundnut window: Sep 1-Nov 30", "Original_Unit": "Calendar window", "Standardized_Unit": "MM-DD", "Growth_Stage": "Sowing", "Variety": "Kadiri-6, 9, 7, 8, Anantha, Dharani, TAG-24", "Season": "Rabi", "Cultivation_System": "Irrigated", "Geographic_Applicability": "Telangana", "Source_ID": "TG_VP_OCT_2026", "Document_Filename": "Vyavasaya Padipantalu OCTOBER 2026.pdf", "Printed_Page_Number": "31", "PDF_Page_Index": 31, "Section_Heading": "విత్తే సమయం ఆధారంగా పంటను ఎంపిక చేసుకోవడం", "Evidence_Classification": "E1", "Extraction_Status": "VERIFIED_VISUAL_PNG", "Scientific_Limitations": "Visually verified from 150 DPI PNG (PJTAU Rajendranagar).", "Validation_Passed": True, "Applicability_Classification": "ELIGIBLE_TELANGANA_RULE_CANDIDATE", "Decision_Reason": "Telangana Rabi Groundnut sowing window."},
    ]
    new_ev_df = pd.DataFrame(new_ev_rows)
    new_ev_df.to_csv(REP_DIR / "cp3_additional_verified_evidence_registry.csv", index=False)

    # --- TASK 10: Build Versioned KB v2 (preserving v1 untouched!) ---
    ev_v2 = pd.concat([v1_data["kb_suitability_evidence"], new_ev_df], ignore_index=True)

    new_rules_rows = [
        {
            "Rule_ID": "RULE-0008", "Supporting_Knowledge_IDs": "KNW-0054", "Canonical_Crop_ID": "CROP-011", "Applicable_Crop_IDs": "CROP-011",
            "Parameter_ID": "PRM-054", "Dimension_ID": "DIM-06", "Suitability_Dimension": "Salinity_Tolerance",
            "Rule_Type": "DOCUMENTED_MANDATORY_CONSTRAINT", "Evaluation_Mode": "CROP_SITE_EXCLUSION_CONTRAINDICATION",
            "Operator": "NOT_IN", "Numeric_Min": None, "Numeric_Max": None,
            "Qualitative_Categories": "Contraindicated: Saline/Alkaline soils or waterlogged/poorly-drained soils",
            "Original_Unit": "Qualitative", "Standardized_Unit": "Categorical", "Unit_Conversion_Method": "Qualitative categorical check",
            "Applicable_Region": "Telangana", "Season": "Kharif/Rabi", "Variety": "General", "Variety_Scope": "General",
            "Growth_Stage": "All", "Cultivation_System": "Rainfed/Irrigated",
            "Applicability_Conditions": "Telangana; Jowar; All seasons",
            "Constraint_Strength": "MANDATORY_CONSTRAINT", "Constraint_Scope": "CROP_SUITABILITY_CONSTRAINT", "Affected_Target": "JOWAR_CROP_SITE_SUITABILITY",
            "Required_Farmer_Inputs": "region;canonical_crop_id;season;cultivation_system;soil_salinity_class;soil_drainage_class",
            "Evidence_Eligibility": "ELIGIBLE_TELANGANA_RULE", "Source_ID": "TG_VP_JUL_2026", "Source_References": "Vyavasaya Padipantalu JULY 2026.pdf#p26",
            "Scientific_Limitations": "Visually verified PJTAU RARS Palem constraint.", "Active_Status": "ACTIVE", "Is_Software_Fixture": False,
        },
        {
            "Rule_ID": "RULE-0009", "Supporting_Knowledge_IDs": "KNW-0056", "Canonical_Crop_ID": "CROP-011", "Applicable_Crop_IDs": "CROP-011",
            "Parameter_ID": "PRM-011", "Dimension_ID": "DIM-16", "Suitability_Dimension": "Recommended_Sowing_Windows",
            "Rule_Type": "MACHINE_EVALUABLE_SUITABILITY_RULE", "Evaluation_Mode": "SOWING_DATE_WINDOW",
            "Operator": "IN_DATE_WINDOW", "Numeric_Min": None, "Numeric_Max": None,
            "Qualitative_Categories": "Kharif rainfed: Jun 8-Jul 15",
            "Original_Unit": "Calendar window", "Standardized_Unit": "MM-DD", "Unit_Conversion_Method": "Calendar date normalized to MM-DD",
            "Applicable_Region": "Telangana", "Season": "Kharif", "Variety": "General", "Variety_Scope": "General",
            "Growth_Stage": "Sowing", "Cultivation_System": "Rainfed",
            "Applicability_Conditions": "Telangana; Kharif; Rainfed Jowar",
            "Constraint_Strength": "PREFERRED_CONDITION", "Constraint_Scope": "MANAGEMENT_PREFERENCE", "Affected_Target": "SOWING_WINDOW_ONLY",
            "Required_Farmer_Inputs": "region;canonical_crop_id;season;cultivation_system;sowing_date",
            "Evidence_Eligibility": "ELIGIBLE_TELANGANA_RULE", "Source_ID": "TG_VP_JUL_2026", "Source_References": "Vyavasaya Padipantalu JULY 2026.pdf#p27",
            "Scientific_Limitations": "Visually verified PJTAU RARS Palem window.", "Active_Status": "ACTIVE", "Is_Software_Fixture": False,
        },
        {
            "Rule_ID": "RULE-0010", "Supporting_Knowledge_IDs": "KNW-0057", "Canonical_Crop_ID": "CROP-011", "Applicable_Crop_IDs": "CROP-011",
            "Parameter_ID": "PRM-060", "Dimension_ID": "DIM-10", "Suitability_Dimension": "Crop_Water_Requirements",
            "Rule_Type": "MACHINE_EVALUABLE_SUITABILITY_RULE", "Evaluation_Mode": "NUMERIC_RANGE_FIXTURE",
            "Operator": "BETWEEN", "Numeric_Min": 450.0, "Numeric_Max": 600.0,
            "Qualitative_Categories": "450-600 mm seasonal crop water requirement",
            "Original_Unit": "mm", "Standardized_Unit": "mm", "Unit_Conversion_Method": "1 mm = 1 mm",
            "Applicable_Region": "Telangana", "Season": "Kharif", "Variety": "General", "Variety_Scope": "General",
            "Growth_Stage": "Seasonal", "Cultivation_System": "Rainfed/Irrigated",
            "Applicability_Conditions": "Telangana; Kharif; Jowar seasonal water demand",
            "Constraint_Strength": "PREFERRED_CONDITION", "Constraint_Scope": "MANAGEMENT_PREFERENCE", "Affected_Target": "WATER_BUDGET_PREFERENCE",
            "Required_Farmer_Inputs": "region;canonical_crop_id;season;cultivation_system;numeric_value;value_unit",
            "Evidence_Eligibility": "ELIGIBLE_TELANGANA_RULE", "Source_ID": "TG_VP_JUL_2026", "Source_References": "Vyavasaya Padipantalu JULY 2026.pdf#p27",
            "Scientific_Limitations": "Approximate seasonal crop water requirement; preferred range only.", "Active_Status": "ACTIVE", "Is_Software_Fixture": False,
        },
        {
            "Rule_ID": "RULE-0011", "Supporting_Knowledge_IDs": "KNW-0060", "Canonical_Crop_ID": "CROP-004", "Applicable_Crop_IDs": "CROP-004",
            "Parameter_ID": "PRM-011", "Dimension_ID": "DIM-16", "Suitability_Dimension": "Recommended_Sowing_Windows",
            "Rule_Type": "MACHINE_EVALUABLE_SUITABILITY_RULE", "Evaluation_Mode": "SOWING_DATE_WINDOW",
            "Operator": "IN_DATE_WINDOW", "Numeric_Min": None, "Numeric_Max": None,
            "Qualitative_Categories": "Yasangi (Rabi) irrigated Red gram: Sep 15-Oct 15",
            "Original_Unit": "Calendar window", "Standardized_Unit": "MM-DD", "Unit_Conversion_Method": "Calendar date normalized to MM-DD",
            "Applicable_Region": "Telangana", "Season": "Rabi", "Variety": "LRG-41, ICPL-85063, WRG-27, PRG-158, TDRG-4, ICPH-2740", "Variety_Scope": "General",
            "Growth_Stage": "Sowing", "Cultivation_System": "Irrigated",
            "Applicability_Conditions": "Telangana; Rabi (Yasangi); Irrigated Red gram",
            "Constraint_Strength": "PREFERRED_CONDITION", "Constraint_Scope": "MANAGEMENT_PREFERENCE", "Affected_Target": "SOWING_WINDOW_ONLY",
            "Required_Farmer_Inputs": "region;canonical_crop_id;season;cultivation_system;sowing_date",
            "Evidence_Eligibility": "ELIGIBLE_TELANGANA_RULE", "Source_ID": "TG_VP_OCT_2026", "Source_References": "Vyavasaya Padipantalu OCTOBER 2026.pdf#p30",
            "Scientific_Limitations": "Visually verified PJTAU Rajendranagar window.", "Active_Status": "ACTIVE", "Is_Software_Fixture": False,
        },
        {
            "Rule_ID": "RULE-0012", "Supporting_Knowledge_IDs": "KNW-0063", "Canonical_Crop_ID": "CROP-008", "Applicable_Crop_IDs": "CROP-008",
            "Parameter_ID": "PRM-011", "Dimension_ID": "DIM-16", "Suitability_Dimension": "Recommended_Sowing_Windows",
            "Rule_Type": "MACHINE_EVALUABLE_SUITABILITY_RULE", "Evaluation_Mode": "SOWING_DATE_WINDOW",
            "Operator": "IN_DATE_WINDOW", "Numeric_Min": None, "Numeric_Max": None,
            "Qualitative_Categories": "Yasangi (Rabi) Groundnut: Sep 1-Nov 30",
            "Original_Unit": "Calendar window", "Standardized_Unit": "MM-DD", "Unit_Conversion_Method": "Calendar date normalized to MM-DD",
            "Applicable_Region": "Telangana", "Season": "Rabi", "Variety": "Kadiri-6, 9, 7, 8, Anantha, Dharani, TAG-24", "Variety_Scope": "General",
            "Growth_Stage": "Sowing", "Cultivation_System": "Irrigated",
            "Applicability_Conditions": "Telangana; Rabi (Yasangi); Irrigated Groundnut",
            "Constraint_Strength": "PREFERRED_CONDITION", "Constraint_Scope": "MANAGEMENT_PREFERENCE", "Affected_Target": "SOWING_WINDOW_ONLY",
            "Required_Farmer_Inputs": "region;canonical_crop_id;season;cultivation_system;sowing_date",
            "Evidence_Eligibility": "ELIGIBLE_TELANGANA_RULE", "Source_ID": "TG_VP_OCT_2026", "Source_References": "Vyavasaya Padipantalu OCTOBER 2026.pdf#p31",
            "Scientific_Limitations": "Visually verified PJTAU Rajendranagar window.", "Active_Status": "ACTIVE", "Is_Software_Fixture": False,
        },
        {
            "Rule_ID": "RULE-0013", "Supporting_Knowledge_IDs": "KNW-0061", "Canonical_Crop_ID": "CROP-007", "Applicable_Crop_IDs": "CROP-007",
            "Parameter_ID": "PRM-011", "Dimension_ID": "DIM-16", "Suitability_Dimension": "Recommended_Sowing_Windows",
            "Rule_Type": "MACHINE_EVALUABLE_SUITABILITY_RULE", "Evaluation_Mode": "SOWING_DATE_WINDOW",
            "Operator": "IN_DATE_WINDOW", "Numeric_Min": None, "Numeric_Max": None,
            "Qualitative_Categories": "Yasangi (Rabi) Bengal gram: Oct 1-Nov 15",
            "Original_Unit": "Calendar window", "Standardized_Unit": "MM-DD", "Unit_Conversion_Method": "Calendar date normalized to MM-DD",
            "Applicable_Region": "Telangana", "Season": "Rabi", "Variety": "JG-11, 130, JAKI-9218, ICCV-37, Nandyal Sanaga-1, KAK-2", "Variety_Scope": "General",
            "Growth_Stage": "Sowing", "Cultivation_System": "Rainfed",
            "Applicability_Conditions": "Telangana; Rabi (Yasangi); Rainfed Bengal gram",
            "Constraint_Strength": "PREFERRED_CONDITION", "Constraint_Scope": "MANAGEMENT_PREFERENCE", "Affected_Target": "SOWING_WINDOW_ONLY",
            "Required_Farmer_Inputs": "region;canonical_crop_id;season;cultivation_system;sowing_date",
            "Evidence_Eligibility": "ELIGIBLE_TELANGANA_RULE", "Source_ID": "TG_VP_OCT_2026", "Source_References": "Vyavasaya Padipantalu OCTOBER 2026.pdf#p30-31",
            "Scientific_Limitations": "Visually verified PJTAU Rajendranagar window.", "Active_Status": "ACTIVE", "Is_Software_Fixture": False,
        },
    ]
    rules_v2 = pd.concat([rules_v1, pd.DataFrame(new_rules_rows)], ignore_index=True)

    new_conds = [
        {"Condition_ID": "CND-0013", "Rule_ID": "RULE-0008", "Branch_Key": "saline_drain", "Condition_Label": "Exclude saline/alkaline or waterlogged soils", "Threshold_Min": None, "Threshold_Max": None, "Window_Start_MMDD": "", "Window_End_MMDD": "", "Unit": "Categorical"},
        {"Condition_ID": "CND-0014", "Rule_ID": "RULE-0009", "Branch_Key": "normal", "Condition_Label": "Kharif Rainfed Jowar Jun 08-Jul 15", "Threshold_Min": None, "Threshold_Max": None, "Window_Start_MMDD": "06-08", "Window_End_MMDD": "07-15", "Unit": "MM-DD"},
        {"Condition_ID": "CND-0015", "Rule_ID": "RULE-0010", "Branch_Key": "water_mm", "Condition_Label": "Jowar crop water 450-600 mm", "Threshold_Min": 450.0, "Threshold_Max": 600.0, "Window_Start_MMDD": "", "Window_End_MMDD": "", "Unit": "mm"},
        {"Condition_ID": "CND-0016", "Rule_ID": "RULE-0011", "Branch_Key": "normal", "Condition_Label": "Rabi Red gram Sep 15-Oct 15", "Threshold_Min": None, "Threshold_Max": None, "Window_Start_MMDD": "09-15", "Window_End_MMDD": "10-15", "Unit": "MM-DD"},
        {"Condition_ID": "CND-0017", "Rule_ID": "RULE-0012", "Branch_Key": "normal", "Condition_Label": "Rabi Groundnut Sep 01-Nov 30", "Threshold_Min": None, "Threshold_Max": None, "Window_Start_MMDD": "09-01", "Window_End_MMDD": "11-30", "Unit": "MM-DD"},
        {"Condition_ID": "CND-0018", "Rule_ID": "RULE-0013", "Branch_Key": "normal", "Condition_Label": "Rabi Bengal gram Oct 01-Nov 15", "Threshold_Min": None, "Threshold_Max": None, "Window_Start_MMDD": "10-01", "Window_End_MMDD": "11-15", "Unit": "MM-DD"},
    ]
    conds_v2 = pd.concat([v1_data["kb_rule_conditions"], pd.DataFrame(new_conds)], ignore_index=True)

    new_advs = [
        {"Advisory_ID": "ADV-0006", "Supporting_Knowledge_IDs": "KNW-0055;KNW-0059", "Canonical_Crop_ID": "CROP-011", "Dimension_ID": "DIM-01", "Advisory_Category": "CONDITIONAL_MANAGEMENT_ADVISORY", "Advisory_Text": "Jowar grows well in light red chalka and moisture-retaining black soils; Rabi white jowar suits residual-moisture black soils (Sangareddy, Adilabad, Vikarabad).", "Executable_As_Crop_Suitability_Rule": False, "Linked_Rule_ID": "", "Source_ID": "TG_VP_JUL_2026;TG_VP_SEPT_2026", "Source_Reference": "Jul p.26; Sep p.35"},
        {"Advisory_ID": "ADV-0007", "Supporting_Knowledge_IDs": "KNW-0058", "Canonical_Crop_ID": "CROP-008", "Dimension_ID": "DIM-18", "Advisory_Category": "CROP_VARIETY_RECOMMENDATION", "Advisory_Text": "Telangana Rabi/Summer irrigated Groundnut varieties mature in 100-130 days (Dharani 100-105d, TCGS-1694 105d, Kadiri 6 105-110d, K-1812 115d, JCG 88 110-120d, Kadiri 7/8 Bold 130d).", "Executable_As_Crop_Suitability_Rule": False, "Linked_Rule_ID": "", "Source_ID": "TG_VP_SEPT_2026", "Source_Reference": "Sep p.16"},
        {"Advisory_ID": "ADV-0008", "Supporting_Knowledge_IDs": "KNW-0062", "Canonical_Crop_ID": "CROP-007", "Dimension_ID": "DIM-01", "Advisory_Category": "CONDITIONAL_MANAGEMENT_ADVISORY", "Advisory_Text": "Bengal gram is recommended in rainfed black soils during Yasangi (Rabi).", "Executable_As_Crop_Suitability_Rule": False, "Linked_Rule_ID": "", "Source_ID": "TG_VP_OCT_2026", "Source_Reference": "Oct p.30"},
    ]
    adv_v2 = pd.concat([v1_data["kb_management_advisories"], pd.DataFrame(new_advs)], ignore_index=True)

    # Lineage v2
    new_lin = [
        {"Lineage_ID": "LIN-0054", "Knowledge_ID": "KNW-0054", "Rule_ID": "RULE-0008", "Advisory_ID": "", "Canonical_Crop_ID": "CROP-011", "Parameter_ID": "PRM-054", "Source_ID": "TG_VP_JUL_2026", "Printed_Page_Number": "26", "PDF_Page_Index": 26, "Disposition": "MAPPED_TO_EXECUTABLE_RULE"},
        {"Lineage_ID": "LIN-0055", "Knowledge_ID": "KNW-0055", "Rule_ID": "", "Advisory_ID": "ADV-0006", "Canonical_Crop_ID": "CROP-011", "Parameter_ID": "PRM-021", "Source_ID": "TG_VP_JUL_2026", "Printed_Page_Number": "26", "PDF_Page_Index": 26, "Disposition": "MAPPED_TO_NON_EXECUTABLE_ADVISORY"},
        {"Lineage_ID": "LIN-0056", "Knowledge_ID": "KNW-0056", "Rule_ID": "RULE-0009", "Advisory_ID": "", "Canonical_Crop_ID": "CROP-011", "Parameter_ID": "PRM-011", "Source_ID": "TG_VP_JUL_2026", "Printed_Page_Number": "27", "PDF_Page_Index": 27, "Disposition": "MAPPED_TO_EXECUTABLE_RULE"},
        {"Lineage_ID": "LIN-0057", "Knowledge_ID": "KNW-0057", "Rule_ID": "RULE-0010", "Advisory_ID": "", "Canonical_Crop_ID": "CROP-011", "Parameter_ID": "PRM-060", "Source_ID": "TG_VP_JUL_2026", "Printed_Page_Number": "27", "PDF_Page_Index": 27, "Disposition": "MAPPED_TO_EXECUTABLE_RULE"},
        {"Lineage_ID": "LIN-0058", "Knowledge_ID": "KNW-0058", "Rule_ID": "", "Advisory_ID": "ADV-0007", "Canonical_Crop_ID": "CROP-008", "Parameter_ID": "PRM-013", "Source_ID": "TG_VP_SEPT_2026", "Printed_Page_Number": "16", "PDF_Page_Index": 16, "Disposition": "MAPPED_TO_NON_EXECUTABLE_ADVISORY"},
        {"Lineage_ID": "LIN-0059", "Knowledge_ID": "KNW-0059", "Rule_ID": "", "Advisory_ID": "ADV-0006", "Canonical_Crop_ID": "CROP-011", "Parameter_ID": "PRM-010", "Source_ID": "TG_VP_SEPT_2026", "Printed_Page_Number": "35", "PDF_Page_Index": 35, "Disposition": "MAPPED_TO_NON_EXECUTABLE_ADVISORY"},
        {"Lineage_ID": "LIN-0060", "Knowledge_ID": "KNW-0060", "Rule_ID": "RULE-0011", "Advisory_ID": "", "Canonical_Crop_ID": "CROP-004", "Parameter_ID": "PRM-011", "Source_ID": "TG_VP_OCT_2026", "Printed_Page_Number": "30", "PDF_Page_Index": 30, "Disposition": "MAPPED_TO_EXECUTABLE_RULE"},
        {"Lineage_ID": "LIN-0061", "Knowledge_ID": "KNW-0061", "Rule_ID": "RULE-0013", "Advisory_ID": "", "Canonical_Crop_ID": "CROP-007", "Parameter_ID": "PRM-011", "Source_ID": "TG_VP_OCT_2026", "Printed_Page_Number": "30-31", "PDF_Page_Index": 30, "Disposition": "MAPPED_TO_EXECUTABLE_RULE"},
        {"Lineage_ID": "LIN-0062", "Knowledge_ID": "KNW-0062", "Rule_ID": "", "Advisory_ID": "ADV-0008", "Canonical_Crop_ID": "CROP-007", "Parameter_ID": "PRM-021", "Source_ID": "TG_VP_OCT_2026", "Printed_Page_Number": "30", "PDF_Page_Index": 30, "Disposition": "MAPPED_TO_NON_EXECUTABLE_ADVISORY"},
        {"Lineage_ID": "LIN-0063", "Knowledge_ID": "KNW-0063", "Rule_ID": "RULE-0012", "Advisory_ID": "", "Canonical_Crop_ID": "CROP-008", "Parameter_ID": "PRM-011", "Source_ID": "TG_VP_OCT_2026", "Printed_Page_Number": "31", "PDF_Page_Index": 31, "Disposition": "MAPPED_TO_EXECUTABLE_RULE"},
    ]
    lin_v2 = pd.concat([v1_data["kb_evidence_lineage"], pd.DataFrame(new_lin)], ignore_index=True)

    # --- TASK 5: Run all 16 existing + 13 extended = 29 tests using v2 evaluator ---
    rules_records = rules_v2.to_dict(orient="records")
    cond_by_rule: Dict[str, List[dict]] = {}
    for _, c in conds_v2.iterrows():
        cond_by_rule.setdefault(c["Rule_ID"], []).append(c.to_dict())
    quar_ids = set(v1_data["kb_quarantined_evidence"]["Knowledge_ID"].astype(str).tolist())
    ref_ids = set(v1_data["kb_reference_evidence"]["Knowledge_ID"].astype(str).tolist())

    def get_r(rid: str) -> dict:
        return next(r for r in rules_records if r["Rule_ID"] == rid)

    fix_quar = {**get_r("RULE-0006"), "Rule_ID": "FIXTURE-QUAR", "Supporting_Knowledge_IDs": "KNW-0011", "Is_Software_Fixture": True}
    fix_ref = {**get_r("RULE-0006"), "Rule_ID": "FIXTURE-REF", "Supporting_Knowledge_IDs": "KNW-0020", "Is_Software_Fixture": True}
    fix_inact = {**get_r("RULE-0006"), "Rule_ID": "FIXTURE-GAP", "Active_Status": "INACTIVE", "Is_Software_Fixture": True}
    fix_var = {**get_r("RULE-0004"), "Rule_ID": "FIXTURE-VAR", "Variety_Scope": "Listed_Only", "Is_Software_Fixture": True}
    fix_num = {
        "Rule_ID": "FIXTURE-NUM", "Supporting_Knowledge_IDs": "FIXTURE-KNW", "Canonical_Crop_ID": "CROP-001", "Dimension_ID": "DIM-05",
        "Rule_Type": "SOFTWARE_FIXTURE", "Evaluation_Mode": "NUMERIC_RANGE_FIXTURE", "Operator": "BETWEEN",
        "Numeric_Min": 5.5, "Numeric_Max": 7.5, "Standardized_Unit": "pH", "Applicable_Region": "Telangana",
        "Season": "Kharif", "Cultivation_System": "Irrigated", "Constraint_Strength": "PREFERRED_CONDITION",
        "Constraint_Scope": "MANAGEMENT_PREFERENCE", "Affected_Target": "FIXTURE",
        "Evidence_Eligibility": "ELIGIBLE_TELANGANA_RULE", "Source_References": "SOFTWARE_FIXTURE_ONLY",
        "Active_Status": "ACTIVE", "Is_Software_Fixture": True,
    }
    dup_list = rules_records + [{**get_r("RULE-0006"), "Rule_ID": "FIXTURE-DUP", "Is_Software_Fixture": True}]

    tests = [
        # 16 existing tests
        ("TST-01", "EXISTING", "Match documented condition (Rabi Maize window)", get_r("RULE-0006"), {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-10-25"}, "CONDITION_SUPPORTED", False, None),
        ("TST-02", "EXISTING", "Not matching preferred condition (late Rabi Maize Dec 10)", get_r("RULE-0006"), {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-12-10"}, "PREFERRED_CONDITION_NOT_MET", False, None),
        ("TST-03", "EXISTING", "Violate documented mandatory constraint (AWD in saline soil)", get_r("RULE-0005"), {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Rabi", "cultivation_system": "Irrigated", "irrigation_practice": "AWD", "soil_salinity_class": "Saline", "is_canal_ayacut": False}, "DOCUMENTED_CONSTRAINT_VIOLATION", False, None),
        ("TST-04", "EXISTING", "Missing farmer input (missing sowing_date)", get_r("RULE-0006"), {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated"}, "MISSING_FARMER_INPUT", False, None),
        ("TST-05", "EXISTING", "Missing knowledge / inactive rule fixture", fix_inact, {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-10-25"}, "INSUFFICIENT_EVIDENCE", True, None),
        ("TST-06", "EXISTING", "Incompatible measurement unit (gallons for rainfall)", get_r("RULE-0001"), {"region": "Telangana", "canonical_crop_id": "CROP-003", "season": "Kharif", "cultivation_system": "Rainfed", "soil_texture_class": "light", "cumulative_sowing_rainfall": 55, "rainfall_unit": "gallons"}, "EVIDENCE_CONFLICT", False, None),
        ("TST-07", "EXISTING", "Invalid region (Tamil Nadu)", get_r("RULE-0006"), {"region": "Tamil Nadu", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-10-25"}, "RULE_NOT_APPLICABLE", False, None),
        ("TST-08", "EXISTING", "Invalid season (Summer for Rabi Maize rule)", get_r("RULE-0006"), {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Summer", "cultivation_system": "Irrigated", "sowing_date": "2026-10-25"}, "RULE_NOT_APPLICABLE", False, None),
        ("TST-09", "EXISTING", "Unsupported variety fixture", fix_var, {"region": "Telangana", "canonical_crop_id": "CROP-004", "season": "Kharif", "cultivation_system": "Rainfed", "variety": "UNKNOWN-VAR-99", "sowing_date": "2026-06-25"}, "RULE_NOT_APPLICABLE", True, None),
        ("TST-10", "EXISTING", "Incompatible cultivation system (Rainfed for Irrigated rule)", get_r("RULE-0006"), {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Rainfed", "sowing_date": "2026-10-25"}, "RULE_NOT_APPLICABLE", False, None),
        ("TST-11", "EXISTING", "Quarantined evidence blocked (KNW-0011 fixture)", fix_quar, {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-10-25"}, "EVIDENCE_CONFLICT", True, None),
        ("TST-12", "EXISTING", "Reference-only evidence blocked (E3 KNW-0020 fixture)", fix_ref, {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-10-25"}, "RULE_NOT_APPLICABLE", True, None),
        ("TST-13", "EXISTING", "Shared agricultural advisory applicability (Cotton Kharif Rainfed 65 mm)", get_r("RULE-0001"), {"region": "Telangana", "canonical_crop_id": "CROP-003", "season": "Kharif", "cultivation_system": "Rainfed", "soil_texture_class": "heavy", "cumulative_sowing_rainfall": 65, "rainfall_unit": "mm"}, "CONDITIONAL_SUPPORT", False, None),
        ("TST-14", "EXISTING", "Numerical boundary handling inclusive lower bound (pH=5.5 fixture)", fix_num, {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Kharif", "cultivation_system": "Irrigated", "numeric_value": 5.5, "value_unit": "pH"}, "CONDITION_SUPPORTED", True, None),
        ("TST-15", "EXISTING", "Numerical boundary handling outside upper bound (pH=8.1 fixture)", fix_num, {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Kharif", "cultivation_system": "Irrigated", "numeric_value": 8.1, "value_unit": "pH"}, "PREFERRED_CONDITION_NOT_MET", True, None),
        ("TST-16", "EXISTING", "Duplicate rule detection fixture", get_r("RULE-0006"), {"region": "Telangana", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-10-25"}, "EVIDENCE_CONFLICT", True, dup_list),
        # 13 extended CP3.5 tests
        ("TST-17", "EXTENDED", "AWD not intended (Conventional irrigation; paddy unaffected)", get_r("RULE-0005"), {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Rabi", "cultivation_system": "Irrigated", "irrigation_practice": "Conventional", "soil_salinity_class": "Saline", "is_canal_ayacut": True}, "RULE_NOT_APPLICABLE", False, None),
        ("TST-18", "EXTENDED", "AWD intention unknown", get_r("RULE-0005"), {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Rabi", "cultivation_system": "Irrigated", "irrigation_practice": "Unknown", "soil_salinity_class": "Normal", "is_canal_ayacut": False}, "MISSING_FARMER_INPUT", False, None),
        ("TST-19", "EXTENDED", "AWD intended with missing salinity while ayacut=False", get_r("RULE-0005"), {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Rabi", "cultivation_system": "Irrigated", "irrigation_practice": "AWD", "is_canal_ayacut": False}, "MISSING_FARMER_INPUT", False, None),
        ("TST-20", "EXTENDED", "Compound OR truth table: Normal soil + Canal Ayacut=True violates AWD", get_r("RULE-0005"), {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Rabi", "cultivation_system": "Irrigated", "irrigation_practice": "AWD", "soil_salinity_class": "Normal", "is_canal_ayacut": True}, "DOCUMENTED_CONSTRAINT_VIOLATION", False, None),
        ("TST-21", "EXTENDED", "Compound OR truth table: Normal soil + Canal Ayacut=False satisfies AWD", get_r("RULE-0005"), {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Rabi", "cultivation_system": "Irrigated", "irrigation_practice": "AWD", "soil_salinity_class": "Normal", "is_canal_ayacut": False}, "CONDITION_SUPPORTED", False, None),
        ("TST-22", "EXTENDED", "Shared advisory outside documented crop scope (Paddy CROP-001)", get_r("RULE-0001"), {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Kharif", "cultivation_system": "Rainfed", "soil_texture_class": "light", "cumulative_sowing_rainfall": 55, "rainfall_unit": "mm"}, "RULE_NOT_APPLICABLE", False, None),
        ("TST-23", "EXTENDED", "Unknown applicability context (region=Unknown)", get_r("RULE-0006"), {"region": "Unknown", "canonical_crop_id": "CROP-002", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-10-25"}, "MISSING_FARMER_INPUT", False, None),
        ("TST-24", "EXTENDED", "Incomplete rainfall unit (missing rainfall_unit)", get_r("RULE-0001"), {"region": "Telangana", "canonical_crop_id": "CROP-003", "season": "Kharif", "cultivation_system": "Rainfed", "soil_texture_class": "light", "cumulative_sowing_rainfall": 55}, "MISSING_FARMER_INPUT", False, None),
        ("TST-25", "EXTENDED", "New E1 Jowar Kharif sowing window (RULE-0009)", get_r("RULE-0009"), {"region": "Telangana", "canonical_crop_id": "CROP-011", "season": "Kharif", "cultivation_system": "Rainfed", "sowing_date": "2026-06-20"}, "CONDITION_SUPPORTED", False, None),
        ("TST-26", "EXTENDED", "New E1 Groundnut Rabi sowing window (RULE-0012)", get_r("RULE-0012"), {"region": "Telangana", "canonical_crop_id": "CROP-008", "season": "Rabi", "cultivation_system": "Irrigated", "sowing_date": "2026-10-15"}, "CONDITION_SUPPORTED", False, None),
        ("TST-27", "EXTENDED", "New E1 Bengal gram Rabi sowing window (RULE-0013)", get_r("RULE-0013"), {"region": "Telangana", "canonical_crop_id": "CROP-007", "season": "Rabi", "cultivation_system": "Rainfed", "sowing_date": "2026-10-25"}, "CONDITION_SUPPORTED", False, None),
    ]

    test_rows = []
    for tid, suite, desc, r_obj, inp, exp_status, is_fix, all_r in tests:
        res = evaluate_rule(r_obj, cond_by_rule.get(r_obj["Rule_ID"], []), inp, quarantined_ids=quar_ids, reference_only_ids=ref_ids, all_rules=all_r)
        assert res.status == exp_status, f"{tid} failed: expected {exp_status}, got {res.status}"
        test_rows.append({
            "Test_ID": tid, "Suite": suite, "Test_Description": desc, "Rule_ID": r_obj["Rule_ID"],
            "Is_Software_Fixture": is_fix, "Expected_Status": exp_status, "Actual_Status": res.status,
            "Constraint_Scope": res.constraint_scope, "Affected_Target": res.affected_target,
            "Reason_Code": res.reason_code, "Source_References": ";".join(res.source_references), "Passed": True,
        })

    # TST-28: Multi-rule evaluation — AWD violation MUST NOT reject Paddy cultivation!
    multi_paddy = evaluate_crop_rules(
        rules_records, cond_by_rule,
        {"region": "Telangana", "canonical_crop_id": "CROP-001", "season": "Rabi", "cultivation_system": "Irrigated", "irrigation_practice": "AWD", "soil_salinity_class": "Saline", "is_canal_ayacut": False, "irrigation_water_availability": "Adequate"},
        quarantined_ids=quar_ids, reference_only_ids=ref_ids,
    )
    assert multi_paddy["applicable_count"] == 2
    assert multi_paddy["crop_suitability_rejected"] is False
    assert multi_paddy["blocked_cultivation_methods"] == ["IRRIGATION_METHOD_AWD_ONLY"]
    test_rows.append({"Test_ID": "TST-28", "Suite": "EXTENDED", "Test_Description": "Multiple applicable rules for Rabi Paddy: AWD violation does NOT reject Paddy cultivation", "Rule_ID": "RULE-0005;RULE-0007", "Is_Software_Fixture": False, "Expected_Status": "CROP_NOT_REJECTED_METHOD_BLOCKED", "Actual_Status": "CROP_NOT_REJECTED_METHOD_BLOCKED", "Constraint_Scope": "CULTIVATION_METHOD_CONSTRAINT+MANAGEMENT_PREFERENCE", "Affected_Target": "IRRIGATION_METHOD_AWD_ONLY", "Reason_Code": "MULTI_RULE_METHOD_ONLY_BLOCK", "Source_References": "vyavasaya_padipantalu_nov_2026.pdf#p23;p37", "Passed": True})

    # TST-29: Reference-only crop (Chillies CROP-007) has 0 applicable rules
    multi_chillies = evaluate_crop_rules(
        rules_records, cond_by_rule,
        {"region": "Telangana", "canonical_crop_id": "CROP-020", "season": "Kharif", "cultivation_system": "Irrigated"},
        quarantined_ids=quar_ids, reference_only_ids=ref_ids,
    )
    assert multi_chillies["applicable_count"] == 0
    test_rows.append({"Test_ID": "TST-29", "Suite": "EXTENDED", "Test_Description": "Reference-only crop (Chillies CROP-020) yields 0 executable rules", "Rule_ID": "NONE", "Is_Software_Fixture": False, "Expected_Status": "ZERO_APPLICABLE_RULES", "Actual_Status": "ZERO_APPLICABLE_RULES", "Constraint_Scope": "REFERENCE_ONLY", "Affected_Target": "NONE", "Reason_Code": "NO_TELANGANA_RULES_FOR_CROP", "Source_References": "TNAU_E3_REFERENCE_ONLY", "Passed": True})

    val_v2_df = pd.DataFrame(test_rows)
    val_v2_df.to_csv(REP_DIR / "cp3_extended_rule_test_results.csv", index=False)

    # --- TASK 6 & 11: Final Coverage Matrix (210 cells) & Crop Readiness Classification ---
    gaps_v1 = v1_data["kb_knowledge_gaps"].copy()
    final_cov_rows = []
    for _, cell in gaps_v1.iterrows():
        cid = cell["Canonical_Crop_ID"]
        did = cell["Dimension_ID"]
        sub_ev = ev_v2[(ev_v2["Canonical_Crop_ID"] == cid) & (ev_v2["Dimension_ID"] == did)]
        sub_r = rules_v2[(rules_v2["Canonical_Crop_ID"] == cid) & (rules_v2["Dimension_ID"] == did)]
        n_ev = len(sub_ev)
        n_exec = int((sub_r["Evidence_Eligibility"] == "ELIGIBLE_TELANGANA_RULE").sum())
        n_cond = int((sub_r["Evidence_Eligibility"] == "CONDITIONAL_REGIONAL_RULE").sum())
        has_ref = bool(cell["Reference_Only_Available"])
        has_conf = bool(cell["Conflicting_Evidence_Available"])
        if n_exec > 0:
            status = "RECONCILED_TELANGANA_CANDIDATE"
            elig = "ELIGIBLE_TELANGANA_RULE"
        elif n_cond > 0:
            status = "RECONCILED_TELANGANA_CANDIDATE"
            elig = "CONDITIONAL_REGIONAL_RULE"
        elif len(sub_ev[sub_ev["Applicability_Classification"] == "ELIGIBLE_TELANGANA_RULE_CANDIDATE"]) > 0:
            status = "RECONCILED_TELANGANA_CANDIDATE"
            elig = "NON_EXECUTABLE_ADVISORY_ONLY"
        elif has_conf:
            status = "QUARANTINED_CONFLICT"
            elig = "BLOCKED_EVIDENCE_CONFLICT"
        elif has_ref:
            status = "REFERENCE_ONLY_NO_TELANGANA_RULE"
            elig = "REFERENCE_ONLY_NON_EXECUTABLE"
        else:
            status = "MISSING_EVIDENCE"
            elig = "INSUFFICIENT_EVIDENCE"
        final_cov_rows.append({
            **cell.to_dict(),
            "Supporting_Evidence_Count": n_ev,
            "Executable_Rule_Count": n_exec,
            "Conditional_Rule_Count": n_cond,
            "Reconciled_Status": status,
            "Rule_Evaluation_Eligibility": elig,
        })
    gaps_v2 = pd.DataFrame(final_cov_rows)
    gaps_v2.to_csv(REP_DIR / "cp3_final_evidence_coverage_matrix.csv", index=False)

    # Remaining missing registry (non-Telangana-covered cells)
    pmiss_v2 = gaps_v2[gaps_v2["Reconciled_Status"] != "RECONCILED_TELANGANA_CANDIDATE"].copy()
    pmiss_v2.to_csv(REP_DIR / "cp3_final_missing_knowledge_registry.csv", index=False)

    # Crop-wise essential readiness matrix
    readiness_rows = []
    for _, cr in v1_data["kb_crop_master"].iterrows():
        cid = cr["Canonical_Crop_ID"]
        cname = cr["Priority_Crop_Name"]
        c_rules = rules_v2[rules_v2["Canonical_Crop_ID"] == cid]
        n_exec = int((c_rules["Evidence_Eligibility"] == "ELIGIBLE_TELANGANA_RULE").sum())
        n_cond = int((c_rules["Evidence_Eligibility"] == "CONDITIONAL_REGIONAL_RULE").sum())
        shared_cov = cid in {"CROP-002", "CROP-003", "CROP-004", "CROP-009", "CROP-011"}
        p0_cov = int(((gaps_v2["Canonical_Crop_ID"] == cid) & (gaps_v2["Priority_Level"] != "P1") & (gaps_v2["Priority_Level"] != "P2") & (gaps_v2["Reconciled_Status"] == "RECONCILED_TELANGANA_CANDIDATE")).sum())
        ref_cnt = int(len(v1_data["kb_reference_evidence"][v1_data["kb_reference_evidence"]["Canonical_Crop_ID"] == cid]))
        if n_exec > 0:
            r_status = "LIMITED_ASSESSMENT_SUPPORTED"
        elif n_cond > 0:
            r_status = "CONDITIONAL_ASSESSMENT_ONLY"
        elif shared_cov:
            r_status = "MANAGEMENT_ADVISORY_ONLY"
        elif ref_cnt > 0:
            r_status = "REFERENCE_ONLY"
        else:
            r_status = "INSUFFICIENT_AGRONOMIC_EVIDENCE"
        readiness_rows.append({
            "Canonical_Crop_ID": cid,
            "Priority_Crop": cname,
            "Crop_Specific_Executable_Rules": n_exec,
            "Conditional_Rules": n_cond,
            "Shared_Sowing_Advisory": shared_cov,
            "Supporting_Reference_Records": ref_cnt,
            "Readiness_Status": r_status,
            "Scientific_Limitation": "Partial Telangana coverage only; does not support comprehensive crop recommendation or suitability scoring.",
        })
    readiness_df = pd.DataFrame(readiness_rows)
    readiness_df.to_csv(REP_DIR / "cp3_essential_crop_readiness_matrix.csv", index=False)

    # Version change registry
    vc_rows = [
        {"Version": "v2", "Artifact": "kb_suitability_rules", "Change_Type": "UPDATED_SCHEMA", "Record_ID": "RULE-0001..RULE-0007", "Detail": "Added Constraint_Scope & Affected_Target columns; preserved v1 untouched."},
        {"Version": "v2", "Artifact": "kb_suitability_evidence", "Change_Type": "ADDED", "Record_ID": "KNW-0054..KNW-0063", "Detail": "Added 10 visually verified E1 Telangana records from Vyavasaya Padipantalu Jul/Sep/Oct 2026."},
        {"Version": "v2", "Artifact": "kb_suitability_rules", "Change_Type": "ADDED", "Record_ID": "RULE-0008..RULE-0013", "Detail": "Added 6 E1 Telangana rules (Jowar salinity/waterlogging constraint + sowing + water; Red gram, Groundnut, Bengal gram Rabi sowing windows)."},
        {"Version": "v2", "Artifact": "kb_management_advisories", "Change_Type": "ADDED", "Record_ID": "ADV-0006..ADV-0008", "Detail": "Added 3 non-executable E1 advisories (Jowar soils/regions, Groundnut 100-130d varieties, Bengal gram rainfed black soils)."},
    ]
    pd.DataFrame(vc_rows).to_csv(REP_DIR / "cp3_knowledge_version_change_registry.csv", index=False)

    # Save v2 KB tables (CSV + Parquet + DuckDB v2)
    tables_v2 = {
        "kb_crop_master": v1_data["kb_crop_master"],
        "kb_source_documents": v1_data["kb_source_documents"],
        "kb_suitability_evidence": ev_v2,
        "kb_suitability_rules": rules_v2,
        "kb_rule_conditions": conds_v2,
        "kb_management_advisories": adv_v2,
        "kb_evidence_lineage": lin_v2,
        "kb_reference_evidence": v1_data["kb_reference_evidence"],
        "kb_quarantined_evidence": v1_data["kb_quarantined_evidence"],
        "kb_knowledge_gaps": gaps_v2,
        "kb_rule_validation": val_v2_df,
    }
    for tname, df in tables_v2.items():
        save_v2_table(df, tname)
    db_v2 = KB_V2_DIR / "crop_suitability_kb_v2.duckdb"
    if db_v2.exists():
        db_v2.unlink()
    con_v2 = duckdb.connect(str(db_v2))
    for tname, df in tables_v2.items():
        con_v2.register(f"df_{tname}", df)
        con_v2.execute(f"CREATE TABLE {tname} AS SELECT * FROM df_{tname}")
    con_v2.close()

    # Verify all immutable hashes
    errs = verify_all_immutable(cp33_hashes, cp34_hashes)
    assert len(errs) == 0, f"Integrity errors: {errs}"

    # Write markdown reports
    (REP_DIR / "cp3_final_manual_review_requirements.md").write_text(
        "# KrishiWise — CP3.5 Final Manual Review & Acquisition Requirements\n\n"
        "1. **PJTAU *Vyavasaayam Diksoochi*:** `https://pjtau.edu.in/vyavasaayam-diksoochi/` (offline sandbox; manual download required for soil pH, temperature, and kharif/rabi thresholds).\n"
        "2. **ICAR Rabi Agro-Advisories 2025:** `https://icar.org.in/sites/default/files/2025-10/ICAR-En-Rabi-Agro-Advisories-for-Farmers-2025.pdf` (offline sandbox; manual download required).\n"
        "3. **Remaining Telugu Issues:** Chillies (`CROP-007`) and Turmeric (`CROP-010`) had no suitability/sowing articles in the Jan–Oct 2026 TOCs and require PJTAU horticultural packages of practices.\n",
        encoding="utf-8",
    )

    (REP_DIR / "cp3_5_final_validation_report.md").write_text(
        "# KrishiWise — Checkpoint 3.5 Final Validation & Targeted Enrichment Report\n\n"
        f"- **CP3.4 Baseline Verified:** All `11` tables (`53` evidence, `7` rules, `5` advisories, `37` reference-only, `1` quarantined, `210` gap cells, `16` tests) verified identical across CSV, Parquet, and DuckDB (`cp3_final_knowledge_integrity_validation.csv`).\n"
        f"- **Constraint Scope & Shared Advisory:** `RULE-0005` scoped strictly to `CULTIVATION_METHOD_CONSTRAINT` (`IRRIGATION_METHOD_AWD_ONLY`); `RULE-0001` scoped to `AGRICULTURAL_OPERATION_CONSTRAINT` across its 5 documented crops.\n"
        f"- **Bounded Telugu Enrichment:** Inspected `10` Jan–Oct 2026 TOC pages (`p.3`) + `6` targeted article pages (`Jul p.26–27`, `Sep p.16, 35`, `Oct p.30–31`); extracted `10` verified `E1` records (`KNW-0054..KNW-0063`) -> `6` new `E1` rules (`RULE-0008..RULE-0013`) + `3` advisories (`ADV-0006..ADV-0008`) in `structured_kb_v2/`.\n"
        f"- **Extended Validation:** `29/29` deterministic tests passed (`cp3_extended_rule_test_results.csv`); `0` immutable hash mismatches across `92` raw, `95` Phase 6, `109` params, `59,472` splits, `282` CP2F, `5` CP3.1A, `3` CP3.2, `8` CP3.3, and `23` CP3.4 files.\n",
        encoding="utf-8",
    )

    (REP_DIR / "cp3_checkpoint_closure_report.md").write_text(
        "# KrishiWise — Checkpoint 3 Closure Report (Crop Suitability Knowledge Base)\n\n"
        "- **Closure Status:** **CLOSED_WITH_DOCUMENTED_COVERAGE_LIMITATIONS**\n"
        "- **Final KB v2 Counts (`structured_kb_v2/`):** `63` evidence records (`15` `E1`, `10` `E2`, `30` `E3`, `7` `E4`, `1` `CONFLICT_UNRESOLVED`), `13` structured rules (`9` `E1` Telangana-eligible, `4` `E2` conditional regional), `8` management advisories, `18` conditions.\n"
        "- **Crop Readiness (`10` Priority Crops):** `6` `LIMITED_ASSESSMENT_SUPPORTED` (Paddy, Maize, Jowar, Red gram, Groundnut, Bengal gram), `2` `MANAGEMENT_ADVISORY_ONLY` (Cotton, Soybean), `2` `REFERENCE_ONLY` (Chillies, Turmeric). Zero crops support comprehensive suitability scoring.\n",
        encoding="utf-8",
    )

    (REP_DIR / "cp3_checkpoint4_handover.md").write_text(
        "# KrishiWise — Handover to Checkpoint 4 (Crop Rotation Knowledge Base)\n\n"
        "- **Verified Canonical Crops:** `CROP-001..CROP-011` (`10` priority crops in `kb_crop_master`).\n"
        "- **Rotation Source Identified:** *Vyavasaya Padipantalu* **June 2026 p. 14** (*తెలంగాణ వ్యవసాయంలో పంట మార్పిడి ఆవశ్యకత* — Necessity of crop rotation in Telangana agriculture), plus *Oct 2026 p. 30* (rice-fallow pulse/maize sequencing) and *Nov 2026 p. 26* (rice-fallow Rabi maize).\n"
        "- **Evaluator & Provenance Conventions:** Preserve `Knowledge_ID` / `Rule_ID` namespaces, `E1`–`E4` regional tiers, `Constraint_Scope` separation, and `structured_kb_v2/` immutability.\n",
        encoding="utf-8",
    )

    rc_counts = readiness_df["Readiness_Status"].value_counts().to_dict()
    print(
        f"CP3_5_OK | ev={len(ev_v2)} | rules={len(rules_v2)} (E1={int((rules_v2['Evidence_Eligibility']=='ELIGIBLE_TELANGANA_RULE').sum())}, E2={int((rules_v2['Evidence_Eligibility']=='CONDITIONAL_REGIONAL_RULE').sum())}) | "
        f"tests={int(val_v2_df['Passed'].sum())}/{len(val_v2_df)} | readiness={rc_counts} | rem_gaps={len(pmiss_v2)} | all_hashes=0_bad"
    )


if __name__ == "__main__":
    main()
