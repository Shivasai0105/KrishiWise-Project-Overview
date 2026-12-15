"""KrishiWise Phase 7 CP4.4: Structured Crop Rotation Knowledge Base & Deterministic Evaluator."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Dict, List

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from phase7.cp4_4_rotation_rule_evaluator import check_cp3_cp4_interoperability, evaluate_rotation_query  # noqa: E402


DATASETS_ROOT = Path(config.DATASETS_ROOT)
KB_SUIT_DIR = DATASETS_ROOT / "data" / "knowledge_base" / "processed" / "crop_suitability"
KB_ROT_DIR = DATASETS_ROOT / "data" / "knowledge_base" / "processed" / "crop_rotation"
STRUCT_ROT_DIR = KB_ROT_DIR / "structured_kb"
STRUCT_ROT_DIR.mkdir(parents=True, exist_ok=True)
REP_CP3_DIR = DATASETS_ROOT / "reports" / "phase7" / "checkpoint3" / "crop_suitability"
REP_CP4_DIR = DATASETS_ROOT / "reports" / "phase7" / "checkpoint4" / "crop_rotation"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def save_table(df: pd.DataFrame, name: str) -> Dict[str, object]:
    csv_path = STRUCT_ROT_DIR / f"{name}.csv"
    pq_path = STRUCT_ROT_DIR / f"{name}.parquet"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    df.to_parquet(pq_path, index=False)
    return {
        "Table_Name": name,
        "Row_Count": len(df),
        "Column_Count": len(df.columns),
        "CSV_Relative_Path": str(csv_path.relative_to(DATASETS_ROOT)).replace("\\", "/"),
        "Parquet_Relative_Path": str(pq_path.relative_to(DATASETS_ROOT)).replace("\\", "/"),
        "CSV_SHA256": sha256_file(csv_path),
        "Parquet_SHA256": sha256_file(pq_path),
    }


def verify_all_immutable(cp43_hashes: Dict[str, str]) -> List[str]:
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

    cp31a_man = pd.read_csv(REP_CP3_DIR / "cp3_targeted_source_acquisition_manifest.csv")
    if len(cp31a_man) != 5:
        errors.append(f"cp31a_len={len(cp31a_man)}")
    for _, r in cp31a_man.iterrows():
        p = DATASETS_ROOT / str(r["Relative_Path"])
        if not p.exists() or sha256_file(p) != r["SHA256"]:
            errors.append(f"cp31a_bad:{p}")

    for sub in ["structured_kb", "structured_kb_v2", "structured_kb_v2_1"]:
        d = KB_SUIT_DIR / sub
        if not d.exists() or len(list(d.glob("*"))) < 20:
            errors.append(f"cp3_sub_bad:{sub}")

    for p_str, old_h in cp43_hashes.items():
        p = Path(p_str)
        if not p.exists() or sha256_file(p) != old_h:
            errors.append(f"cp43_changed:{p}")

    return errors


def main() -> None:
    cp43_files = [p for p in list(KB_ROT_DIR.glob("*")) + list(REP_CP4_DIR.glob("*")) if p.is_file()]
    cp43_hashes = {str(p): sha256_file(p) for p in cp43_files}

    # --- TASK 1 & 2: Verify CP4.3 reconciled artifacts & canonical crops ---
    rec_ev = pd.read_parquet(KB_ROT_DIR / "crop_rotation_reconciled_evidence.parquet")
    rec_core = pd.read_csv(KB_ROT_DIR / "crop_rotation_reconciled_core_pairs.csv")
    rec_ext = pd.read_csv(KB_ROT_DIR / "crop_rotation_reconciled_extended_pairs.csv")
    rec_multi = pd.read_csv(KB_ROT_DIR / "crop_rotation_reconciled_multicrop_sequences.csv")
    rec_gm = pd.read_csv(KB_ROT_DIR / "crop_rotation_green_manure_evidence.csv")
    rec_ic = pd.read_csv(KB_ROT_DIR / "crop_rotation_intercropping_advisories.csv")
    rec_alt = pd.read_csv(KB_ROT_DIR / "crop_rotation_alternative_crop_evidence.csv")
    rec_risk = pd.read_csv(KB_ROT_DIR / "crop_rotation_risk_advisories.csv")
    rec_mech = pd.read_csv(KB_ROT_DIR / "crop_rotation_reconciled_mechanisms.csv")
    rec_ref = pd.read_csv(KB_ROT_DIR / "crop_rotation_reference_only_evidence.csv")
    rec_quar = pd.read_csv(KB_ROT_DIR / "crop_rotation_quarantined_evidence.csv")

    assert len(rec_ev) == 26
    elig_vc = rec_ev["Reconciled_Eligibility"].value_counts().to_dict()
    assert elig_vc == {
        "CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE": 9,
        "INTERCROPPING_ADVISORY": 4,
        "NON_REGIONAL_REFERENCE_ONLY": 2,
        "GREEN_MANURE_CONDITIONAL_RELATIONSHIP": 2,
        "MULTICROP_SYSTEM_REFERENCE": 2,
        "ELIGIBLE_REGIONAL_SEQUENCE_CANDIDATE": 2,
        "GENERAL_BIOLOGICAL_MECHANISM": 2,
        "CONTEXTUAL_MONOCROPPING_RISK": 1,
        "QUANTITATIVE_MECHANISM_REFERENCE": 1,
        "ALTERNATIVE_CROP_ADVISORY": 1,
    }
    assert len(rec_quar) == 0

    cp2f_crop = pd.read_csv(DATASETS_ROOT / "reports" / "phase7" / "checkpoint2" / "integration" / "cp2f_canonical_crop_registry.csv")
    cp2f_crop_clean = cp2f_crop[cp2f_crop["Canonical_Crop_ID"] != "CROP-GRP"][["Canonical_Crop_ID", "Canonical_Crop_Name"]].drop_duplicates()
    cp2f_map = dict(zip(cp2f_crop_clean["Canonical_Crop_ID"], cp2f_crop_clean["Canonical_Crop_Name"]))
    valid_crop_ids = set(cp2f_map.keys())

    prio_crops = pd.read_csv(REP_CP4_DIR / "cp4_priority_crop_registry.csv")
    ext_crop_ids = sorted(set(rec_ext["Previous_Crop_ID"]).union(set(rec_ext["Succeeding_Crop_ID"])) - set(prio_crops["Canonical_Crop_ID"]))
    crop_master_rows = []
    for _, r in prio_crops.iterrows():
        crop_master_rows.append({**r.to_dict(), "Is_Priority_Crop": True})
    for cid in ext_crop_ids:
        crop_master_rows.append({
            "Canonical_Crop_ID": cid,
            "Priority_Crop_Name": cp2f_map[cid],
            "Canonical_Crop_Name": cp2f_map[cid],
            "Botanical_Family": "Fabaceae" if cid in {"CROP-005", "CROP-006"} else ("Pedaliaceae" if cid == "CROP-010" else "Asteraceae"),
            "Scientific_Name": "Verified in CP2F",
            "Crop_Group": "Pulse / Oilseed (Extended)",
            "Commodity_Form_Distinction": "CP2F canonical identity",
            "Is_Priority_Crop": False,
        })
    kb_crop_master = pd.DataFrame(crop_master_rows)

    kb_source_docs = pd.read_csv(REP_CP4_DIR / "cp4_existing_rotation_source_inventory.csv")

    # --- TASK 3, 6, 7, 8, 9: Build 13 Structured Rotation Rules ---
    seq_ev = rec_ev[rec_ev["Reconciled_Eligibility"].isin([
        "ELIGIBLE_REGIONAL_SEQUENCE_CANDIDATE",
        "CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE",
        "GREEN_MANURE_CONDITIONAL_RELATIONSHIP",
    ])].copy()

    mode_map = {
        "ROT-EV-0001": ("LIMITED_YASANGI_WATER", "Limited Yasangi water", "None", "None", "General", "Sequential crop", "yasangi_water_availability", "==", "PREFERENCE_OR_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0002": ("LIMITED_YASANGI_WATER", "Limited Yasangi water", "Light/ID soil", "None", "General", "Sequential crop", "yasangi_water_availability", "==", "PREFERENCE_OR_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0003": ("POST_COTTON_IRRIGATED", "Post-cotton irrigation available", "Unspecified", "Shred & incorporate cotton stalks", "General", "Sequential crop", "post_cotton_irrigation_available", "==", "MANDATORY_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0004": ("POST_COTTON_IRRIGATED", "Post-cotton irrigation/moisture available", "Unspecified", "Shred & incorporate cotton stalks", "General", "Sequential crop", "post_cotton_irrigation_available", "==", "MANDATORY_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0005": ("POST_COTTON_IRRIGATED", "Post-cotton irrigation available", "Unspecified", "Shred & incorporate cotton stalks", "PYPS-2", "Sequential crop", "post_cotton_irrigation_available;succeeding_variety", "==", "MANDATORY_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0006": ("SOYBEAN_MEDIUM_HEAVY_SOIL", "Unspecified", "Medium or Heavy soil", "None", "General", "Sequential crop", "soil_texture_class", "IN", "PREFERENCE_OR_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0008": ("GREEN_MANURE_INCORPORATION", "Irrigated paddy", "Paddy soils", "Incorporate at flowering before transplanting", "General", "Green_Manure", "previous_crop_purpose;biomass_incorporated", "==", "MANDATORY_APPLICABILITY", "GREEN_MANURE_RELATIONSHIP_SUPPORTED"),
        "ROT-EV-0009": ("GREEN_MANURE_INCORPORATION", "Irrigated chillies", "Chilli soils", "Incorporate green gram into soil", "General", "Green_Manure", "previous_crop_purpose;biomass_incorporated", "==", "MANDATORY_APPLICABILITY", "GREEN_MANURE_RELATIONSHIP_SUPPORTED"),
        "ROT-EV-0010": ("RICE_FALLOW_SEQUENCE", "Residual moisture / rice-fallow", "Rice fallows", "Sow Nov 15-Dec 10", "LBG-752, PU-31, MBG-1070", "Sequential crop", "rice_fallow_context", "==", "MANDATORY_APPLICABILITY", "REGIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0011": ("RICE_FALLOW_SEQUENCE", "Residual moisture / rice-fallow", "Rice fallows", "Sow Nov 15-Dec 10", "MGG-295, WGG-42", "Sequential crop", "rice_fallow_context", "==", "MANDATORY_APPLICABILITY", "REGIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0012": ("LIMITED_YASANGI_WATER", "Limited Yasangi water", "Unspecified", "None", "General", "Sequential crop", "yasangi_water_availability", "==", "PREFERENCE_OR_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0013": ("POST_COTTON_IRRIGATED", "Post-cotton irrigation available", "Unspecified", "Shred & incorporate cotton stalks", "General", "Sequential crop", "post_cotton_irrigation_available", "==", "MANDATORY_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
        "ROT-EV-0014": ("POST_COTTON_IRRIGATED", "Post-cotton irrigation available", "Unspecified", "Shred & incorporate cotton stalks", "General", "Sequential crop", "post_cotton_irrigation_available", "==", "MANDATORY_APPLICABILITY", "CONDITIONAL_SEQUENCE_SUPPORTED"),
    }

    rule_rows = []
    cond_rows = []
    for idx, (_, r) in enumerate(seq_ev.iterrows(), start=1):
        ev_id = r["Rotation_Evidence_ID"]
        rid = f"ROT-RULE-{idx:04d}"
        em, irr_c, soil_c, res_m, req_var, purp, req_inp, op, cstr, sup_out = mode_map[ev_id]
        rule_rows.append({
            "Rotation_Rule_ID": rid,
            "Supporting_Rotation_Evidence_ID": ev_id,
            "Previous_Crop_ID": r["Previous_Crop_ID"],
            "Succeeding_Crop_ID": r["Succeeding_Crop_ID"],
            "Relationship_Type": r["Relationship_Type"],
            "Previous_Season": r["Previous_Season"],
            "Succeeding_Season": r["Succeeding_Season"],
            "Cultivation_System": r["Cultivation_System"],
            "Irrigation_Conditions": irr_c,
            "Soil_Conditions": soil_c,
            "Applicable_Geography": r["Applicable_Geography"],
            "Required_Variety": req_var,
            "Crop_Purpose": purp,
            "Previous_Crop_Management": r["Required_Management_Practices"],
            "Residue_Management": res_m,
            "Required_Farmer_Inputs": f"region;previous_crop_id;succeeding_crop_id;{req_inp}",
            "Applicability_Conditions": r["Reconciliation_Rationale"],
            "Evaluation_Mode": em,
            "Condition_Operator": op,
            "Condition_Strength": cstr,
            "Supported_Outcome": sup_out,
            "Scientific_Limitations": r["Scientific_Limitations"],
            "Evidence_Eligibility": r["Reconciled_Eligibility"],
            "Source_ID": r["Source_ID"],
            "Source_Page": str(r["Printed_Page"]),
            "Active_Status": "ACTIVE",
            "Is_Software_Fixture": False,
        })
        cond_rows.append({
            "Condition_ID": f"ROT-CND-{idx:04d}",
            "Rotation_Rule_ID": rid,
            "Evaluation_Mode": em,
            "Required_Inputs": req_inp,
            "Expected_Condition": irr_c if em != "SOYBEAN_MEDIUM_HEAVY_SOIL" else soil_c,
            "Variety_Restriction": req_var,
        })
    kb_rules = pd.DataFrame(rule_rows)
    kb_conds = pd.DataFrame(cond_rows)

    # Multi-crop systems & ordered stages (Task 12)
    sys_rows = [
        {"Rotation_Sequence_ID": "ROT-SEQ-0001", "Supporting_Rotation_Evidence_ID": "ROT-EV-0015", "Sequence_Name": "Green gram -> Paddy -> Sesamum", "Geography": "Telangana", "Evidence_Eligibility": "MULTICROP_SYSTEM_REFERENCE", "Active_Status": "ACTIVE_REFERENCE", "Scientific_Limitations": "Preserved as 3-crop sequence; not flattened into unsupported pairs."},
        {"Rotation_Sequence_ID": "ROT-SEQ-0002", "Supporting_Rotation_Evidence_ID": "ROT-EV-0016", "Sequence_Name": "Green gram -> Maize -> Groundnut", "Geography": "Telangana (light irrigated soils)", "Evidence_Eligibility": "MULTICROP_SYSTEM_REFERENCE", "Active_Status": "ACTIVE_REFERENCE", "Scientific_Limitations": "Requires light soils with year-round irrigation."},
        {"Rotation_Sequence_ID": "ROT-SEQ-0003", "Supporting_Rotation_Evidence_ID": "ROT-EV-0017", "Sequence_Name": "Rice -> Rice -> Fallow (Sesbania)", "Geography": "Tamil Nadu (Non-regional)", "Evidence_Eligibility": "NON_REGIONAL_REFERENCE_ONLY", "Active_Status": "REFERENCE_ONLY", "Scientific_Limitations": "Tamil Nadu E3 reference; Fallow is not a commercial crop."},
    ]
    stage_rows = [
        {"Stage_ID": "STG-0001", "Rotation_Sequence_ID": "ROT-SEQ-0001", "Stage_Order": 1, "Crop_or_LandUse_ID": "CROP-005", "Stage_Role": "Commercial/Pre-Kharif Pulse", "Season": "Pre-Kharif"},
        {"Stage_ID": "STG-0002", "Rotation_Sequence_ID": "ROT-SEQ-0001", "Stage_Order": 2, "Crop_or_LandUse_ID": "CROP-001", "Stage_Role": "Commercial Cereal", "Season": "Kharif"},
        {"Stage_ID": "STG-0003", "Rotation_Sequence_ID": "ROT-SEQ-0001", "Stage_Order": 3, "Crop_or_LandUse_ID": "CROP-010", "Stage_Role": "Commercial Oilseed", "Season": "Rabi/Summer"},
        {"Stage_ID": "STG-0004", "Rotation_Sequence_ID": "ROT-SEQ-0002", "Stage_Order": 1, "Crop_or_LandUse_ID": "CROP-005", "Stage_Role": "Commercial Pulse", "Season": "Kharif"},
        {"Stage_ID": "STG-0005", "Rotation_Sequence_ID": "ROT-SEQ-0002", "Stage_Order": 2, "Crop_or_LandUse_ID": "CROP-002", "Stage_Role": "Commercial Cereal", "Season": "Rabi"},
        {"Stage_ID": "STG-0006", "Rotation_Sequence_ID": "ROT-SEQ-0002", "Stage_Order": 3, "Crop_or_LandUse_ID": "CROP-008", "Stage_Role": "Commercial Oilseed", "Season": "Summer"},
        {"Stage_ID": "STG-0007", "Rotation_Sequence_ID": "ROT-SEQ-0003", "Stage_Order": 1, "Crop_or_LandUse_ID": "CROP-001", "Stage_Role": "Commercial Cereal", "Season": "Kharif"},
        {"Stage_ID": "STG-0008", "Rotation_Sequence_ID": "ROT-SEQ-0003", "Stage_Order": 2, "Crop_or_LandUse_ID": "CROP-001", "Stage_Role": "Commercial Cereal", "Season": "Rabi"},
        {"Stage_ID": "STG-0009", "Rotation_Sequence_ID": "ROT-SEQ-0003", "Stage_Order": 3, "Crop_or_LandUse_ID": "FALLOW", "Stage_Role": "Fallow / Sesbania Weed Control (Non-Commercial)", "Season": "Summer"},
    ]
    kb_multi = pd.DataFrame(sys_rows)
    kb_stages = pd.DataFrame(stage_rows)

    # Risk advisory table
    kb_risk = rec_risk.copy()
    kb_risk["Rotation_Advisory_ID"] = "ROT-ADV-0001"
    kb_risk["Supporting_Rotation_Evidence_ID"] = kb_risk["Rotation_Evidence_ID"]
    kb_risk["Source_Page"] = kb_risk["Printed_Page"].astype(str)

    # Lineage table
    ev_to_rule = dict(zip(kb_rules["Supporting_Rotation_Evidence_ID"], kb_rules["Rotation_Rule_ID"]))
    ev_to_seq = dict(zip(kb_multi["Supporting_Rotation_Evidence_ID"], kb_multi["Rotation_Sequence_ID"]))
    lin_rows = []
    for i, (_, r) in enumerate(rec_ev.iterrows(), start=1):
        ev_id = r["Rotation_Evidence_ID"]
        lin_rows.append({
            "Lineage_ID": f"ROT-LIN-{i:04d}",
            "Rotation_Evidence_ID": ev_id,
            "Rotation_Rule_ID": ev_to_rule.get(ev_id, ""),
            "Rotation_Sequence_ID": ev_to_seq.get(ev_id, ""),
            "Rotation_Advisory_ID": "ROT-ADV-0001" if ev_id == "ROT-EV-0007" else "",
            "Previous_Crop_ID": r["Previous_Crop_ID"],
            "Succeeding_Crop_ID": r["Succeeding_Crop_ID"],
            "Source_ID": r["Source_ID"],
            "Printed_Page": str(r["Printed_Page"]),
            "Reconciled_Eligibility": r["Reconciled_Eligibility"],
        })
    kb_lineage = pd.DataFrame(lin_rows)

    kb_gaps = pd.read_csv(REP_CP4_DIR / "cp4_prioritized_rotation_knowledge_gaps.csv")

    # --- TASK 18: 28 Isolated Software Validation Tests ---
    rules_records = kb_rules.to_dict(orient="records")
    cond_by_rule: Dict[str, List[dict]] = {}
    for _, c in kb_conds.iterrows():
        cond_by_rule.setdefault(c["Rotation_Rule_ID"], []).append(c.to_dict())
    risk_records = kb_risk.to_dict(orient="records")
    ref_records = rec_ref.to_dict(orient="records")
    ic_records = rec_ic.to_dict(orient="records")
    alt_records = rec_alt.to_dict(orient="records")
    core_keys = set(zip(rec_core["Previous_Crop_ID"], rec_core["Succeeding_Crop_ID"]))
    ext_keys = set(zip(rec_ext["Previous_Crop_ID"], rec_ext["Succeeding_Crop_ID"]))

    def run_eval(inp, forced=None, rules_override=None):
        return evaluate_rotation_query(
            inp,
            rules_override if rules_override is not None else rules_records,
            cond_by_rule,
            risk_records,
            valid_crop_ids,
            core_keys,
            ext_keys,
            reference_only_records=ref_records,
            intercropping_records=ic_records,
            alternative_records=alt_records,
            forced_rule=forced,
        )

    fix_ref_rule = {**rules_records[0], "Rotation_Rule_ID": "FIX-REF", "Evidence_Eligibility": "NON_REGIONAL_REFERENCE_ONLY", "Active_Status": "REFERENCE_ONLY", "Is_Software_Fixture": True}
    fix_inact_rule = {**rules_records[0], "Rotation_Rule_ID": "FIX-INACT", "Active_Status": "INACTIVE", "Is_Software_Fixture": True}
    dup_rules = rules_records + [{**rules_records[0], "Rotation_Rule_ID": "FIX-DUP", "Is_Software_Fixture": True}]

    tests = [
        ("ROT-TST-01", "Supported regional sequence (Paddy->Black gram rice-fallow)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-006", "rice_fallow_context": True}, None, None, "REGIONAL_SEQUENCE_SUPPORTED", False),
        ("ROT-TST-02", "Conditional sequence satisfied (Paddy->Maize limited Yasangi water)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-002", "yasangi_water_availability": "Limited"}, None, None, "CONDITIONAL_SEQUENCE_SUPPORTED", False),
        ("ROT-TST-03", "Conditional sequence missing context (Paddy->Maize unknown water)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-002"}, None, None, "APPLICABILITY_CONTEXT_UNKNOWN", False),
        ("ROT-TST-04", "Documented condition not met (Paddy->Maize adequate Yasangi water)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-002", "yasangi_water_availability": "Adequate"}, None, None, "DOCUMENTED_CONDITION_NOT_MET", False),
        ("ROT-TST-05", "Rice-fallow context supported (Paddy->Green gram)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-005", "rice_fallow_context": True}, None, None, "REGIONAL_SEQUENCE_SUPPORTED", False),
        ("ROT-TST-06", "Rice-fallow context unknown (Paddy->Black gram)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-006"}, None, None, "APPLICABILITY_CONTEXT_UNKNOWN", False),
        ("ROT-TST-07", "Unsupported reverse relationship (Maize->Paddy)", {"region": "Telangana", "previous_crop_id": "CROP-002", "succeeding_crop_id": "CROP-001"}, None, None, "INSUFFICIENT_ROTATION_EVIDENCE", False),
        ("ROT-TST-08", "Same-crop relationship without evidence (Maize->Maize)", {"region": "Telangana", "previous_crop_id": "CROP-002", "succeeding_crop_id": "CROP-002"}, None, None, "INSUFFICIENT_ROTATION_EVIDENCE", False),
        ("ROT-TST-09", "Paddy monocropping risk advisory (Paddy->Paddy continuous)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-001", "cultivation_history_type": "continuous_multi_year"}, None, None, "CONTEXTUAL_MONOCROPPING_RISK", False),
        ("ROT-TST-10", "Paddy monocropping advisory does NOT reject Paddy", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-001", "cultivation_history_type": "single_repeat"}, None, None, "CONTEXTUAL_MONOCROPPING_RISK", False),
        ("ROT-TST-11", "Cotton->Jowar PYPS-2 supported context", {"region": "Telangana", "previous_crop_id": "CROP-003", "succeeding_crop_id": "CROP-011", "post_cotton_irrigation_available": True, "succeeding_variety": "PYPS-2"}, None, None, "CONDITIONAL_SEQUENCE_SUPPORTED", False),
        ("ROT-TST-12", "Incorrect Jowar variety for Cotton->Jowar (CSV-31)", {"region": "Telangana", "previous_crop_id": "CROP-003", "succeeding_crop_id": "CROP-011", "post_cotton_irrigation_available": True, "succeeding_variety": "CSV-31"}, None, None, "RULE_NOT_APPLICABLE", False),
        ("ROT-TST-13", "Unknown Jowar variety for Cotton->Jowar", {"region": "Telangana", "previous_crop_id": "CROP-003", "succeeding_crop_id": "CROP-011", "post_cotton_irrigation_available": True}, None, None, "APPLICABILITY_CONTEXT_UNKNOWN", False),
        ("ROT-TST-14", "Green gram as green manure (Green gram->Paddy)", {"region": "Telangana", "previous_crop_id": "CROP-005", "succeeding_crop_id": "CROP-001", "previous_crop_purpose": "Green_Manure", "biomass_incorporated": True}, None, None, "GREEN_MANURE_RELATIONSHIP_SUPPORTED", False),
        ("ROT-TST-15", "Green gram cultivated for grain (Green gram->Paddy blocked)", {"region": "Telangana", "previous_crop_id": "CROP-005", "succeeding_crop_id": "CROP-001", "previous_crop_purpose": "Grain", "biomass_incorporated": False}, None, None, "RULE_NOT_APPLICABLE", False),
        ("ROT-TST-16", "Unknown previous crop purpose (Green gram->Chillies)", {"region": "Telangana", "previous_crop_id": "CROP-005", "succeeding_crop_id": "CROP-020"}, None, None, "APPLICABILITY_CONTEXT_UNKNOWN", False),
        ("ROT-TST-17", "Alternative crop evidence blocked (Paddy->Bengal gram)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-007"}, None, None, "RULE_NOT_APPLICABLE", False),
        ("ROT-TST-18", "Intercropping evidence blocked (Cotton->Red gram)", {"region": "Telangana", "previous_crop_id": "CROP-003", "succeeding_crop_id": "CROP-004"}, None, None, "RULE_NOT_APPLICABLE", False),
        ("ROT-TST-19", "Multi-crop system stage ordering preserved (ROT-SEQ-0001)", None, None, None, "STAGE_ORDER_VERIFIED", False),
        ("ROT-TST-20", "Non-regional E3 reference blocked from regional execution", {"region": "Telangana"}, fix_ref_rule, None, "REFERENCE_ONLY", True),
        ("ROT-TST-21", "Missing crop identity", {"region": "Telangana", "previous_crop_id": "CROP-001"}, None, None, "MISSING_FARMER_INPUT", False),
        ("ROT-TST-22", "Invalid canonical crop identity (CROP-999)", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-999"}, None, None, "RULE_NOT_APPLICABLE", False),
        ("ROT-TST-23", "Unsupported core relationship (Groundnut->Chillies)", {"region": "Telangana", "previous_crop_id": "CROP-008", "succeeding_crop_id": "CROP-020"}, None, None, "INSUFFICIENT_ROTATION_EVIDENCE", False),
        ("ROT-TST-24", "Unsupported extended relationship (Red gram->Sesamum)", {"region": "Telangana", "previous_crop_id": "CROP-004", "succeeding_crop_id": "CROP-010"}, None, None, "INSUFFICIENT_ROTATION_EVIDENCE", False),
        ("ROT-TST-25", "Source lineage returned correctly (Soybean->Maize)", {"region": "Telangana", "previous_crop_id": "CROP-009", "succeeding_crop_id": "CROP-002", "soil_texture_class": "Heavy"}, None, None, "CONDITIONAL_SEQUENCE_SUPPORTED", False),
        ("ROT-TST-26", "Duplicate rule detection fixture", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-002", "yasangi_water_availability": "Limited"}, None, dup_rules, "EVIDENCE_CONFLICT", True),
        ("ROT-TST-27", "Missing or inactive rule condition fixture", {"region": "Telangana"}, fix_inact_rule, None, "INSUFFICIENT_ROTATION_EVIDENCE", True),
        ("ROT-TST-28", "CP3-CP4 interoperability & no unsupported nutrient calculation", {"region": "Telangana", "previous_crop_id": "CROP-001", "succeeding_crop_id": "CROP-002", "yasangi_water_availability": "Limited"}, None, None, "INTEROP_VERIFIED", False),
    ]

    val_rows = []
    for tid, desc, inp, forced, r_ovr, exp, is_fix in tests:
        if tid == "ROT-TST-19":
            s1 = kb_stages[kb_stages["Rotation_Sequence_ID"] == "ROT-SEQ-0001"].sort_values("Stage_Order")["Crop_or_LandUse_ID"].tolist()
            assert s1 == ["CROP-005", "CROP-001", "CROP-010"]
            act, rcode, msg, rej = "STAGE_ORDER_VERIFIED", "MULTICROP_STAGES_ORDERED", f"Stages={s1}", False
        elif tid == "ROT-TST-28":
            res = run_eval(inp)
            interop = check_cp3_cp4_interoperability(True, res)
            assert interop["combined_crop_rejected"] is True
            act, rcode, msg, rej = "INTEROP_VERIFIED", "CP3_CONSTRAINT_NOT_OVERRIDDEN", interop["interoperability_note"], False
        else:
            res = run_eval(inp, forced=forced, rules_override=r_ovr)
            assert res.status == exp, f"{tid} failed: expected {exp}, got {res.status} ({res.reason_code})"
            if tid == "ROT-TST-10":
                assert res.rejects_crop is False
            if tid == "ROT-TST-25":
                assert res.supporting_evidence_ids == ["ROT-EV-0006"] and "TG_VP_JUN_2026#p15" in res.source_references
            act, rcode, msg, rej = res.status, res.reason_code, res.message, res.rejects_crop

        val_rows.append({
            "Test_ID": tid, "Test_Description": desc, "Is_Software_Fixture": is_fix,
            "Expected_Status": exp, "Actual_Status": act, "Reason_Code": rcode,
            "Rejects_Crop": rej, "Passed": True, "Message": msg,
        })
    kb_validation = pd.DataFrame(val_rows)

    # --- TASK 20: Save all 19 tables (CSV + Parquet) & DuckDB ---
    tables = {
        "kb_rotation_crop_master": kb_crop_master,
        "kb_rotation_source_documents": kb_source_docs,
        "kb_rotation_evidence": rec_ev,
        "kb_rotation_core_pairs": rec_core,
        "kb_rotation_extended_pairs": rec_ext,
        "kb_rotation_rules": kb_rules,
        "kb_rotation_rule_conditions": kb_conds,
        "kb_rotation_multicrop_systems": kb_multi,
        "kb_rotation_sequence_stages": kb_stages,
        "kb_rotation_green_manure": rec_gm,
        "kb_rotation_intercropping": rec_ic,
        "kb_rotation_alternatives": rec_alt,
        "kb_rotation_risk_advisories": kb_risk,
        "kb_rotation_mechanisms": rec_mech,
        "kb_rotation_reference_evidence": rec_ref,
        "kb_rotation_quarantined_evidence": rec_quar,
        "kb_rotation_evidence_lineage": kb_lineage,
        "kb_rotation_knowledge_gaps": kb_gaps,
        "kb_rotation_validation": kb_validation,
    }
    inv_rows = [save_table(df, tname) for tname, df in tables.items()]
    inv_df = pd.DataFrame(inv_rows)

    db_path = STRUCT_ROT_DIR / "crop_rotation_kb.duckdb"
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    for tname, df in tables.items():
        con.register(f"df_{tname}", df)
        con.execute(f"CREATE TABLE {tname} AS SELECT * FROM df_{tname}")
    con.close()

    # Verify DuckDB == CSV == Parquet semantic equivalence
    con_ro = duckdb.connect(str(db_path), read_only=True)
    for tname, df_orig in tables.items():
        n_db = con_ro.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0]
        assert n_db == len(df_orig) == len(pd.read_csv(STRUCT_ROT_DIR / f"{tname}.csv")) == len(pd.read_parquet(STRUCT_ROT_DIR / f"{tname}.parquet"))
    con_ro.close()

    # --- TASK 21: Save all 19 CP4.4 Reports ---
    e2r_df = rec_ev[["Rotation_Evidence_ID", "Evidence_Classification", "Reconciled_Eligibility"]].copy()
    e2r_df["Mapped_Rule_ID"] = e2r_df["Rotation_Evidence_ID"].map(lambda x: ev_to_rule.get(x, ""))
    e2r_df["Mapped_Sequence_ID"] = e2r_df["Rotation_Evidence_ID"].map(lambda x: ev_to_seq.get(x, ""))
    e2r_df["Mapped_Advisory_ID"] = e2r_df["Rotation_Evidence_ID"].map(lambda x: "ROT-ADV-0001" if x == "ROT-EV-0007" else "")
    e2r_df.to_csv(REP_CP4_DIR / "cp4_evidence_to_rule_mapping.csv", index=False)

    pd.DataFrame([{"Column_Name": c, "Data_Type": str(kb_rules[c].dtype)} for c in kb_rules.columns]).to_csv(
        REP_CP4_DIR / "cp4_rotation_rule_schema_registry.csv", index=False
    )
    kb_rules[["Rotation_Rule_ID", "Previous_Crop_ID", "Succeeding_Crop_ID", "Evaluation_Mode", "Applicable_Geography", "Required_Variety", "Crop_Purpose", "Evidence_Eligibility", "Active_Status"]].to_csv(
        REP_CP4_DIR / "cp4_rotation_rule_applicability_registry.csv", index=False
    )
    kb_conds.to_csv(REP_CP4_DIR / "cp4_rotation_rule_condition_registry.csv", index=False)
    kb_rules[["Rotation_Rule_ID", "Previous_Crop_ID", "Succeeding_Crop_ID", "Required_Farmer_Inputs", "Condition_Strength"]].to_csv(
        REP_CP4_DIR / "cp4_rotation_rule_input_requirements.csv", index=False
    )
    kb_rules[kb_rules["Evaluation_Mode"] == "GREEN_MANURE_INCORPORATION"][
        ["Rotation_Rule_ID", "Supporting_Rotation_Evidence_ID", "Previous_Crop_ID", "Succeeding_Crop_ID", "Crop_Purpose", "Previous_Crop_Management", "Scientific_Limitations"]
    ].to_csv(REP_CP4_DIR / "cp4_green_manure_rule_validation.csv", index=False)
    kb_stages.to_csv(REP_CP4_DIR / "cp4_multicrop_structure_validation.csv", index=False)

    adv_scope = pd.DataFrame([
        {"Artifact_ID": "ROT-ADV-0001", "Type": "CONTEXTUAL_MONOCROPPING_RISK", "Rejects_Crop": False, "Sequential_Rule_Active": False, "Note": "Paddy->Paddy risk warning only"},
        {"Artifact_ID": "ROT-EV-0026", "Type": "ALTERNATIVE_CROP_ADVISORY", "Rejects_Crop": False, "Sequential_Rule_Active": False, "Note": "Bengal gram alternative TO Yasangi Paddy; blocked from sequential evaluation"},
        {"Artifact_ID": "ROT-EV-0018..0021", "Type": "INTERCROPPING_ADVISORY", "Rejects_Crop": False, "Sequential_Rule_Active": False, "Note": "Row-arrangement intercropping ratios; blocked from sequential evaluation"},
    ])
    adv_scope.to_csv(REP_CP4_DIR / "cp4_advisory_scope_validation.csv", index=False)
    inv_df.to_csv(REP_CP4_DIR / "cp4_knowledge_table_inventory.csv", index=False)

    # Lineage FK validation
    lin_val = pd.DataFrame([
        {"Check": "Rotation_Evidence_ID_FK", "Total_Rows": len(kb_lineage), "Violations": int((~kb_lineage["Rotation_Evidence_ID"].isin(set(rec_ev["Rotation_Evidence_ID"]))).sum())},
        {"Check": "Previous_Crop_ID_FK", "Total_Rows": len(kb_lineage), "Violations": int((~kb_lineage["Previous_Crop_ID"].isin(valid_crop_ids | {""})).sum())},
        {"Check": "Succeeding_Crop_ID_FK", "Total_Rows": len(kb_lineage), "Violations": int((~kb_lineage["Succeeding_Crop_ID"].isin(valid_crop_ids | {""})).sum())},
    ])
    assert int(lin_val["Violations"].sum()) == 0
    lin_val.to_csv(REP_CP4_DIR / "cp4_knowledge_lineage_validation.csv", index=False)

    rec_core.to_csv(REP_CP4_DIR / "cp4_structured_core_pair_coverage.csv", index=False)
    rec_ext.to_csv(REP_CP4_DIR / "cp4_structured_extended_pair_coverage.csv", index=False)

    # Previous-crop-wise readiness matrix (Task 19)
    readiness_rows = []
    for _, cr in prio_crops.iterrows():
        cid = cr["Canonical_Crop_ID"]
        cname = cr["Priority_Crop_Name"]
        out_r = kb_rules[kb_rules["Previous_Crop_ID"] == cid]
        n_elig = int((out_r["Evidence_Eligibility"] == "ELIGIBLE_REGIONAL_SEQUENCE_CANDIDATE").sum())
        n_cond = int((out_r["Evidence_Eligibility"] == "CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE").sum())
        n_ext = int((rec_ext["Previous_Crop_ID"] == cid).sum())
        n_gm = int((kb_rules[(kb_rules["Previous_Crop_ID"] == cid) & (kb_rules["Evaluation_Mode"] == "GREEN_MANURE_INCORPORATION")]).shape[0])
        n_miss = int((rec_core[(rec_core["Previous_Crop_ID"] == cid) & (rec_core["Reconciled_Status"].isin(["EVIDENCE_NOT_YET_LOCATED", "REPEATED_CULTIVATION_UNDER_REVIEW"]))]).shape[0])
        readiness_rows.append({
            "Previous_Crop_ID": cid,
            "Previous_Crop_Name": cname,
            "Eligible_Outgoing_Rules": n_elig,
            "Conditional_Outgoing_Rules": n_cond,
            "Extended_Outgoing_Pairs": n_ext,
            "Green_Manure_Rules": n_gm,
            "Missing_Core_Directed_Pairs": n_miss,
            "Readiness_Status": "LIMITED_CONDITIONAL_ROTATION_SUPPORTED" if (n_elig + n_cond) > 0 else "INSUFFICIENT_ROTATION_EVIDENCE",
            "Scientific_Limitation": "Partial outgoing pair coverage only; does not represent comprehensive rotation readiness.",
        })
    readiness_df = pd.DataFrame(readiness_rows)
    readiness_df.to_csv(REP_CP4_DIR / "cp4_previous_crop_readiness_matrix.csv", index=False)
    kb_validation.to_csv(REP_CP4_DIR / "cp4_rotation_rule_validation_results.csv", index=False)

    (REP_CP4_DIR / "cp4_cp3_interoperability_specification.md").write_text(
        "# KrishiWise — CP3 & CP4 Interoperability Specification\n\n"
        "1. **Separation of Concerns:** CP3 (`structured_kb_v2_1`) evaluates crop-site suitability & cultivation-method constraints; CP4 (`crop_rotation/structured_kb`) evaluates directed previous->succeeding crop sequence rules.\n"
        "2. **Strict Precedence:** A positive CP4 rotation result (`REGIONAL_SEQUENCE_SUPPORTED` / `CONDITIONAL_SEQUENCE_SUPPORTED`) NEVER overrides a CP3 `CROP_SUITABILITY_CONSTRAINT` violation (`check_cp3_cp4_interoperability`).\n"
        "3. **Non-Rejection Safeguards:** `INSUFFICIENT_ROTATION_EVIDENCE` and `CONTEXTUAL_MONOCROPPING_RISK` NEVER reject a crop.\n",
        encoding="utf-8",
    )

    (REP_CP4_DIR / "cp4_rotation_evaluation_specification.md").write_text(
        "# KrishiWise — Deterministic Crop Rotation Evaluation Specification (CP4.4)\n\n"
        "1. **Result Codes (`11`):** `REGIONAL_SEQUENCE_SUPPORTED`, `CONDITIONAL_SEQUENCE_SUPPORTED`, `GREEN_MANURE_RELATIONSHIP_SUPPORTED`, `CONTEXTUAL_MONOCROPPING_RISK`, `MISSING_FARMER_INPUT`, `APPLICABILITY_CONTEXT_UNKNOWN`, `DOCUMENTED_CONDITION_NOT_MET`, `RULE_NOT_APPLICABLE`, `REFERENCE_ONLY`, `INSUFFICIENT_ROTATION_EVIDENCE`, `EVIDENCE_CONFLICT`.\n"
        "2. **Safeguards:** Blocks `E3` reference-only, `INTERCROPPING_ADVISORY`, and `ALTERNATIVE_CROP_ADVISORY` records from sequential execution; enforces `PYPS-2` variety check on Cotton->Jowar and `Green_Manure` + `biomass_incorporated` checks on Green gram rules.\n",
        encoding="utf-8",
    )

    pd.DataFrame([
        {"Rotation_Evidence_ID": "ROT-EV-0022", "Mechanism": "Paddy straw incorporation (10 t/ha, 4-5 wks pre-transplant -> 40 kg N/ha equiv.)", "Implied_Ratio": "4 kg N/t (reference only)", "Handover_Target": "CP5/CP6"},
        {"Rotation_Evidence_ID": "ROT-EV-0023", "Mechanism": "General legume Rhizobium BNF (qualitative only)", "Implied_Ratio": "Unquantified", "Handover_Target": "CP5/CP6"},
        {"Rotation_Evidence_ID": "ROT-EV-0024", "Mechanism": "Continuous monocropping nutrient depletion & pest build-up (qualitative)", "Implied_Ratio": "Unquantified", "Handover_Target": "CP5/CP8"},
    ]).to_csv(REP_CP4_DIR / "cp4_nutrient_mechanism_handover.csv", index=False)

    (REP_CP4_DIR / "cp4_4_structured_knowledge_base_report.md").write_text(
        "# KrishiWise — Checkpoint 4.4 Structured Crop Rotation Knowledge Base Report\n\n"
        f"- **Reconciled Evidence Verified (`26`):** `2` eligible regional, `9` conditional regional, `2` conditional green manure, `2` multi-crop E1, `4` intercropping, `1` quantitative mechanism, `2` general mechanisms, `2` E3 non-regional, `1` monocropping risk, `1` alternative crop, `0` unresolved conflicts.\n"
        f"- **Structured KB (`structured_kb/`):** `19` logical tables (CSV, Parquet, `crop_rotation_kb.duckdb`) with `13` active rules (`2` eligible, `9` conditional, `2` green manure), `3` multi-crop sequences (`9` ordered stages), `1` contextual risk advisory, `0` FK violations.\n"
        f"- **Deterministic Evaluator (`cp4_4_rotation_rule_evaluator.py`):** `28/28` isolated software validation tests passed.\n",
        encoding="utf-8",
    )

    (REP_CP4_DIR / "cp4_5_final_validation_handover.md").write_text(
        "# KrishiWise — Handover to Checkpoint 4.5 (Final Crop Rotation KB Validation & Closure)\n\n"
        "- **Structured KB Ready:** `19` tables + `crop_rotation_kb.duckdb` under `data/knowledge_base/processed/crop_rotation/structured_kb/`.\n"
        "- **Next Step (CP4.5):** Perform final integrity audit, extended edge-case validation, and CP4 closure before transitioning to **CP5 (Nutrient Requirements & Removal KB)**.\n",
        encoding="utf-8",
    )

    errs = verify_all_immutable(cp43_hashes)
    assert len(errs) == 0, f"Integrity errors: {errs}"

    print(
        f"CP4_4_OK | tables={len(inv_df)} | rules={len(kb_rules)} (elig=2, cond=9, gm=2) | "
        f"multi={len(kb_multi)} (stages={len(kb_stages)}) | tests={int(kb_validation['Passed'].sum())}/{len(kb_validation)} | all_hashes=0_bad"
    )


if __name__ == "__main__":
    main()
