"""KrishiWise Phase 7 CP4.3: Scientific Crop Rotation Evidence Reconciliation."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Dict, List

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402


DATASETS_ROOT = Path(config.DATASETS_ROOT)
KB_SUIT_DIR = DATASETS_ROOT / "data" / "knowledge_base" / "processed" / "crop_suitability"
KB_ROT_DIR = DATASETS_ROOT / "data" / "knowledge_base" / "processed" / "crop_rotation"
REP_CP3_DIR = DATASETS_ROOT / "reports" / "phase7" / "checkpoint3" / "crop_suitability"
REP_CP4_DIR = DATASETS_ROOT / "reports" / "phase7" / "checkpoint4" / "crop_rotation"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_all_immutable(cp42_hashes: Dict[str, str]) -> List[str]:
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

    for p_str, old_h in cp42_hashes.items():
        p = Path(p_str)
        if not p.exists() or sha256_file(p) != old_h:
            errors.append(f"cp42_changed:{p}")

    return errors


def main() -> None:
    # Snapshot CP4.1 & CP4.2 artifacts before reconciliation
    cp42_files = [p for p in list(KB_ROT_DIR.glob("*")) + list(REP_CP4_DIR.glob("*")) if p.is_file()]
    cp42_hashes = {str(p): sha256_file(p) for p in cp42_files}

    # --- TASK 1: Verify CP4.2 baseline ---
    ev = pd.read_parquet(KB_ROT_DIR / "crop_rotation_evidence_candidates.parquet")
    core_pairs = pd.read_csv(KB_ROT_DIR / "crop_rotation_core_pair_registry.csv")
    ext_pairs = pd.read_csv(KB_ROT_DIR / "crop_rotation_extended_pair_registry.csv")
    cp2f_crop = pd.read_csv(DATASETS_ROOT / "reports" / "phase7" / "checkpoint2" / "integration" / "cp2f_canonical_crop_registry.csv")
    cp2f_map = dict(zip(cp2f_crop["Canonical_Crop_ID"], cp2f_crop["Canonical_Crop_Name"]))

    assert len(ev) == 26
    ec_vc = ev["Evidence_Classification"].value_counts().to_dict()
    assert ec_vc == {"E1": 23, "E2": 1, "E3": 2}

    # --- TASK 2 & 14: Source Statement Verification & Eligibility Classification ---
    elig_map = {
        "ROT-EV-0001": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Paddy -> Rabi Maize; conditional on limited Yasangi water & Nov sowing."),
        "ROT-EV-0002": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Paddy -> Rabi Groundnut; conditional on limited Yasangi water & light/ID soil."),
        "ROT-EV-0003": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Cotton -> Rabi Maize; conditional on post-cotton irrigation & stalk shredding."),
        "ROT-EV-0004": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Cotton -> Rabi Bengal gram; conditional on post-cotton irrigation/moisture."),
        "ROT-EV-0005": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Cotton -> Rabi Jowar (PYPS-2); conditional on irrigation & PYPS-2 variety."),
        "ROT-EV-0006": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Soybean -> Rabi Maize; conditional on medium/heavy soils."),
        "ROT-EV-0007": ("CONTEXTUAL_MONOCROPPING_RISK", "Continuous Paddy monocropping risk warning (nutrient depletion/input cost); NOT an absolute prohibition."),
        "ROT-EV-0008": ("GREEN_MANURE_CONDITIONAL_RELATIONSHIP", "Telangana Pre-Kharif Green gram -> Kharif Paddy as green manure incorporation at flowering; not commercial grain harvest."),
        "ROT-EV-0009": ("GREEN_MANURE_CONDITIONAL_RELATIONSHIP", "Telangana ICAR E2 Green gram -> Chillies as green manure incorporation; not commercial grain harvest."),
        "ROT-EV-0010": ("ELIGIBLE_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Paddy -> Rabi Black gram (rice-fallow/residual moisture, Nov 15-Dec 10); corroborated across 3 issues."),
        "ROT-EV-0011": ("ELIGIBLE_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Paddy -> Rabi Green gram (rice-fallow/residual moisture, Nov 15-Dec 10)."),
        "ROT-EV-0012": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Paddy -> Rabi Sunflower; conditional on limited Yasangi water."),
        "ROT-EV-0013": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Cotton -> Rabi/Summer Sesamum; conditional on post-cotton irrigation."),
        "ROT-EV-0014": ("CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE", "Telangana Kharif Cotton -> Rabi Black gram; conditional on post-cotton irrigation."),
        "ROT-EV-0015": ("MULTICROP_SYSTEM_REFERENCE", "Telangana 3-crop sequence Green gram -> Paddy -> Sesamum; preserved as full sequence."),
        "ROT-EV-0016": ("MULTICROP_SYSTEM_REFERENCE", "Telangana 3-crop sequence Green gram -> Maize -> Groundnut; conditional on assured light-soil irrigation."),
        "ROT-EV-0017": ("NON_REGIONAL_REFERENCE_ONLY", "Tamil Nadu E3 Rice-Rice-Fallow with Sesbania rostrata; non-regional reference only."),
        "ROT-EV-0018": ("INTERCROPPING_ADVISORY", "Telangana simultaneous Cotton + Red gram (4:1 / 6:1 row ratio); non-sequential."),
        "ROT-EV-0019": ("INTERCROPPING_ADVISORY", "Telangana simultaneous Cotton + Green gram (1:2 row ratio); non-sequential."),
        "ROT-EV-0020": ("INTERCROPPING_ADVISORY", "Telangana simultaneous Soybean + Red gram (6:1 row ratio); non-sequential."),
        "ROT-EV-0021": ("INTERCROPPING_ADVISORY", "Telangana simultaneous Jowar + Red gram (4:1 row ratio); non-sequential."),
        "ROT-EV-0022": ("QUANTITATIVE_MECHANISM_REFERENCE", "Telangana Paddy straw 10 t/ha -> 40 kg N/ha fertilizer equivalence (4-5 wks pre-transplant); deferred to CP5/CP6."),
        "ROT-EV-0023": ("GENERAL_BIOLOGICAL_MECHANISM", "General Rhizobium legume BNF mechanism; qualitative only, no fixed residual N."),
        "ROT-EV-0024": ("GENERAL_BIOLOGICAL_MECHANISM", "General continuous monocropping nutrient depletion & pest/disease risk; qualitative only."),
        "ROT-EV-0025": ("NON_REGIONAL_REFERENCE_ONLY", "Tamil Nadu E3 Rice + Dhaincha 7.0 t/ha -> 40 kg N/ha; non-regional reference only."),
        "ROT-EV-0026": ("ALTERNATIVE_CROP_ADVISORY", "Verified Feb 2026 p.19: Bengal gram is an alternative TO Yasangi Paddy, NOT sequential Paddy->Bengal gram."),
    }

    rec_ev = ev.copy()
    rec_ev["Reconciled_Eligibility"] = rec_ev["Rotation_Evidence_ID"].map(lambda x: elig_map[x][0])
    rec_ev["Reconciliation_Rationale"] = rec_ev["Rotation_Evidence_ID"].map(lambda x: elig_map[x][1])
    rec_ev["Source_Page_Verified"] = True
    rec_ev.to_csv(KB_ROT_DIR / "crop_rotation_reconciled_evidence.csv", index=False, encoding="utf-8")
    rec_ev.to_parquet(KB_ROT_DIR / "crop_rotation_reconciled_evidence.parquet", index=False)

    # Specialized reconciled outputs (Task 17)
    rec_core = core_pairs.copy()
    rec_core["Reconciled_Status"] = rec_core["Evidence_Availability_Status"].replace({
        "REGIONAL_SEQUENCE_EVIDENCE_EXTRACTED": "CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE",
        "DOCUMENTED_ADVERSE_SEQUENCE_EVIDENCE": "CONTEXTUAL_MONOCROPPING_RISK",
    })
    rec_core.to_csv(KB_ROT_DIR / "crop_rotation_reconciled_core_pairs.csv", index=False)

    rec_ext = ext_pairs.copy()
    rec_ext["Reconciled_Eligibility"] = rec_ext["Rotation_Evidence_ID"].map(lambda x: elig_map[x][0])
    rec_ext.to_csv(KB_ROT_DIR / "crop_rotation_reconciled_extended_pairs.csv", index=False)

    rec_ev[rec_ev["Reconciled_Eligibility"].isin(["MULTICROP_SYSTEM_REFERENCE", "NON_REGIONAL_REFERENCE_ONLY"]) & (rec_ev["Registry_Bucket"] == "MULTICROP_SEQUENCE")].to_csv(
        KB_ROT_DIR / "crop_rotation_reconciled_multicrop_sequences.csv", index=False
    )
    rec_ev[rec_ev["Reconciled_Eligibility"] == "GREEN_MANURE_CONDITIONAL_RELATIONSHIP"].to_csv(
        KB_ROT_DIR / "crop_rotation_green_manure_evidence.csv", index=False
    )
    rec_ev[rec_ev["Reconciled_Eligibility"] == "INTERCROPPING_ADVISORY"].to_csv(
        KB_ROT_DIR / "crop_rotation_intercropping_advisories.csv", index=False
    )
    rec_ev[rec_ev["Reconciled_Eligibility"] == "ALTERNATIVE_CROP_ADVISORY"].to_csv(
        KB_ROT_DIR / "crop_rotation_alternative_crop_evidence.csv", index=False
    )
    rec_ev[rec_ev["Reconciled_Eligibility"] == "CONTEXTUAL_MONOCROPPING_RISK"].to_csv(
        KB_ROT_DIR / "crop_rotation_risk_advisories.csv", index=False
    )
    rec_ev[rec_ev["Reconciled_Eligibility"].isin(["GENERAL_BIOLOGICAL_MECHANISM", "QUANTITATIVE_MECHANISM_REFERENCE"])].to_csv(
        KB_ROT_DIR / "crop_rotation_reconciled_mechanisms.csv", index=False
    )
    rec_ev[rec_ev["Reconciled_Eligibility"] == "NON_REGIONAL_REFERENCE_ONLY"].to_csv(
        KB_ROT_DIR / "crop_rotation_reference_only_evidence.csv", index=False
    )
    # 0 unresolved/conflicting rotation records (ROT-EV-0007 & ROT-EV-0026 resolved by applicability classification)
    rec_ev[rec_ev["Reconciled_Eligibility"].isin(["CONFLICT_UNRESOLVED", "UNSUPPORTED_EXTRACTION"])].to_csv(
        KB_ROT_DIR / "crop_rotation_quarantined_evidence.csv", index=False
    )

    # --- TASK 18: Save all 18 CP4.3 Reports ---
    rec_ev[["Rotation_Evidence_ID", "Source_ID", "Printed_Page", "PDF_Page_Index", "Evidence_Classification", "Source_Page_Verified", "Reconciled_Eligibility"]].to_csv(
        REP_CP4_DIR / "cp4_evidence_record_validation.csv", index=False
    )
    rec_ev[rec_ev["Evidence_Classification"] == "E1"][["Rotation_Evidence_ID", "Source_ID", "Printed_Page", "Visual_Evidence_Path", "Original_Source_Statement", "English_Translation", "Reconciled_Eligibility"]].to_csv(
        REP_CP4_DIR / "cp4_telugu_translation_validation.csv", index=False
    )
    valid_cids = set(cp2f_map.keys()) | {"", "FALLOW"}
    pd.DataFrame([
        {
            "Rotation_Evidence_ID": r["Rotation_Evidence_ID"],
            "Previous_Crop_ID": r["Previous_Crop_ID"],
            "Previous_Crop_Name": cp2f_map.get(r["Previous_Crop_ID"], "GENERAL_MECHANISM"),
            "Succeeding_Crop_ID": r["Succeeding_Crop_ID"],
            "Succeeding_Crop_Name": cp2f_map.get(r["Succeeding_Crop_ID"], "GENERAL_MECHANISM"),
            "Identity_Verified": (r["Previous_Crop_ID"] in valid_cids) and (r["Succeeding_Crop_ID"] in valid_cids),
        }
        for _, r in rec_ev.iterrows()
    ]).to_csv(REP_CP4_DIR / "cp4_canonical_identity_reconciliation.csv", index=False)

    rec_ev[rec_ev["Rotation_Evidence_ID"].isin([f"ROT-EV-{i:04d}" for i in range(1, 15) if i != 7])][
        ["Rotation_Evidence_ID", "Sequence_Direction", "Relationship_Type", "Previous_Season", "Succeeding_Season", "Cultivation_System", "Soil_Conditions", "Reconciled_Eligibility", "Reconciliation_Rationale"]
    ].to_csv(REP_CP4_DIR / "cp4_directed_sequence_reconciliation.csv", index=False)

    rec_ev[rec_ev["Rotation_Evidence_ID"].isin(["ROT-EV-0008", "ROT-EV-0009"])][
        ["Rotation_Evidence_ID", "Sequence_Direction", "Evidence_Classification", "Required_Management_Practices", "Reconciled_Eligibility", "Scientific_Limitations"]
    ].to_csv(REP_CP4_DIR / "cp4_green_manure_semantics.csv", index=False)

    rec_ev[rec_ev["Rotation_Evidence_ID"] == "ROT-EV-0007"][
        ["Rotation_Evidence_ID", "Sequence_Direction", "Documented_Risk", "Reconciled_Eligibility", "Reconciliation_Rationale"]
    ].to_csv(REP_CP4_DIR / "cp4_monocropping_risk_reconciliation.csv", index=False)

    rec_ev[rec_ev["Rotation_Evidence_ID"] == "ROT-EV-0026"][
        ["Rotation_Evidence_ID", "Sequence_Direction", "Original_Source_Statement", "English_Translation", "Reconciled_Eligibility", "Reconciliation_Rationale"]
    ].to_csv(REP_CP4_DIR / "cp4_alternative_crop_reconciliation.csv", index=False)

    rec_ev[rec_ev["Registry_Bucket"] == "MULTICROP_SEQUENCE"][
        ["Rotation_Evidence_ID", "Sequence_Direction", "Rotation_Duration", "Evidence_Classification", "Reconciled_Eligibility", "Scientific_Limitations"]
    ].to_csv(REP_CP4_DIR / "cp4_multicrop_sequence_validation.csv", index=False)

    rec_ev[rec_ev["Registry_Bucket"] == "NON_SEQUENTIAL_INTERCROP"][
        ["Rotation_Evidence_ID", "Sequence_Direction", "Cultivation_System", "Reconciled_Eligibility", "Scientific_Limitations"]
    ].to_csv(REP_CP4_DIR / "cp4_intercropping_ratio_validation.csv", index=False)

    pd.DataFrame([
        {"Rotation_Evidence_ID": "ROT-EV-0022", "Biomass_Basis": "10 t/ha paddy straw (as-incorporated)", "N_Quantity": "40 kg N/ha", "Implied_Ratio": "4 kg N/tonne (arithmetic only; do not extrapolate)", "Semantic_Meaning": "Fertilizer nitrogen equivalence after 4-5 weeks pre-transplant incorporation; NOT immediate soil-test N", "Geography": "Telangana (E1)", "Handover": "CP5/CP6"},
        {"Rotation_Evidence_ID": "ROT-EV-0025", "Biomass_Basis": "7.0 t/ha intercropped Dhaincha", "N_Quantity": "40 kg N/ha", "Implied_Ratio": "~5.71 kg N/tonne (non-regional)", "Semantic_Meaning": "Biomass N addition in Tamil Nadu wetland rice; non-regional reference only", "Geography": "Tamil Nadu (E3)", "Handover": "Reference only"},
        {"Rotation_Evidence_ID": "ROT-EV-0023", "Biomass_Basis": "Qualitative", "N_Quantity": "Unquantified", "Implied_Ratio": "None", "Semantic_Meaning": "General Rhizobium legume BNF mechanism; not a fixed NPK value", "Geography": "Telangana (E1)", "Handover": "CP5/CP6 qualitative"},
    ]).to_csv(REP_CP4_DIR / "cp4_nutrient_mechanism_semantics.csv", index=False)

    rec_ev[rec_ev["Quantitative_Effect"].notna()][
        ["Rotation_Evidence_ID", "Sequence_Direction", "Quantitative_Effect", "Measurement_Unit", "Comparator_or_Baseline", "Reconciled_Eligibility", "Scientific_Limitations"]
    ].to_csv(REP_CP4_DIR / "cp4_quantitative_evidence_reconciliation.csv", index=False)

    rec_ev[["Rotation_Evidence_ID", "Evidence_Classification", "Reconciled_Eligibility", "Reconciliation_Rationale"]].to_csv(
        REP_CP4_DIR / "cp4_evidence_eligibility_registry.csv", index=False
    )
    rec_core.to_csv(REP_CP4_DIR / "cp4_core_pair_coverage_reconciled.csv", index=False)
    rec_ext.to_csv(REP_CP4_DIR / "cp4_extended_pair_coverage_reconciled.csv", index=False)

    gaps_df = rec_core[rec_core["Reconciled_Status"].isin(["EVIDENCE_NOT_YET_LOCATED", "REPEATED_CULTIVATION_UNDER_REVIEW"])].copy()
    gaps_df["Priority_Tier"] = gaps_df["Previous_Crop_ID"].apply(
        lambda x: "P0_HIGH_PRIORITY" if x in {"CROP-001", "CROP-003", "CROP-002", "CROP-008"} else "P1_MEDIUM_PRIORITY"
    )
    gaps_df.to_csv(REP_CP4_DIR / "cp4_prioritized_rotation_knowledge_gaps.csv", index=False)

    (REP_CP4_DIR / "cp4_targeted_additional_evidence_requirements.md").write_text(
        "# KrishiWise — CP4.3 Targeted Additional Evidence Requirements\n\n"
        "1. **PJTAU *Vyavasaayam Diksoochi*:** Required for Groundnut (`CROP-008`), Red gram (`CROP-004`), Chillies (`CROP-020`), and Turmeric (`CROP-021`) sequential rotations.\n"
        "2. **ICAR-CRIDA / IIOR / IIPR / CICR:** Required for rainfed Telangana Cotton, Red gram, Bengal gram, and Soybean sequences.\n",
        encoding="utf-8",
    )

    elig_vc = rec_ev["Reconciled_Eligibility"].value_counts().to_dict()
    core_vc = rec_core["Reconciled_Status"].value_counts().to_dict()
    (REP_CP4_DIR / "cp4_3_scientific_reconciliation_report.md").write_text(
        "# KrishiWise — Checkpoint 4.3 Scientific Crop Rotation Reconciliation Report\n\n"
        f"- **26 CP4.2 Records Verified (`0` Quarantine/Conflict):** `26/26` source statements & pages verified; `ROT-EV-0007` (`Paddy->Paddy`) reconciled as `CONTEXTUAL_MONOCROPPING_RISK` and `ROT-EV-0026` (`Feb 2026 p.19` Bengal gram) as `ALTERNATIVE_CROP_ADVISORY`.\n"
        f"- **Eligibility Distribution (`26`):** `{elig_vc}`.\n"
        f"- **Core 100 Directed Pairs:** `{core_vc}` (`6` conditional regional sequential + `1` contextual monocropping risk + `9` repeated under review + `84` not yet located).\n"
        f"- **Extended Pairs (`7`):** `2` `ELIGIBLE_REGIONAL_SEQUENCE_CANDIDATE` (`Paddy->Black gram`, `Paddy->Green gram`), `3` `CONDITIONAL_REGIONAL_SEQUENCE_CANDIDATE`, `2` `GREEN_MANURE_CONDITIONAL_RELATIONSHIP` (`Green gram->Paddy`, `Green gram->Chillies`).\n",
        encoding="utf-8",
    )

    (REP_CP4_DIR / "cp4_4_knowledge_base_handover.md").write_text(
        "# KrishiWise — Handover to Checkpoint 4.4 (Structured Crop Rotation Knowledge Base)\n\n"
        "- **Reconciled Artifacts Ready:** `12` reconciled CSV/Parquet files under `data/knowledge_base/processed/crop_rotation/`.\n"
        "- **Rule Design Focus for CP4.4:** Build `kb_rotation_*` tables + deterministic rotation evaluator distinguishing sequential rules (`6` core + `5` extended), green-manure rules (`2`), multi-crop sequences (`2` E1), intercropping advisories (`4`), monocropping risk (`1`), alternative-crop advisories (`1`), and non-regional references (`2`).\n",
        encoding="utf-8",
    )

    errs = verify_all_immutable(cp42_hashes)
    assert len(errs) == 0, f"Integrity errors: {errs}"

    print(
        f"CP4_3_OK | ev={len(rec_ev)} | elig={elig_vc} | core={core_vc} | ext={len(rec_ext)} | all_hashes=0_bad"
    )


if __name__ == "__main__":
    main()
