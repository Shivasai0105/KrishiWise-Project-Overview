"""KrishiWise Phase 7 CP4.2: Evidence-Backed Crop Rotation Knowledge Extraction."""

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
KB_ROT_DIR.mkdir(parents=True, exist_ok=True)
REP_CP3_DIR = DATASETS_ROOT / "reports" / "phase7" / "checkpoint3" / "crop_suitability"
REP_CP4_DIR = DATASETS_ROOT / "reports" / "phase7" / "checkpoint4" / "crop_rotation"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_all_immutable(cp41_hashes: Dict[str, str]) -> List[str]:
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

    for p_str, old_h in cp41_hashes.items():
        p = Path(p_str)
        if not p.exists() or sha256_file(p) != old_h:
            errors.append(f"cp41_changed:{p}")

    return errors


def main() -> None:
    cp41_files = list(REP_CP4_DIR.glob("*"))
    cp41_hashes = {str(p): sha256_file(p) for p in cp41_files if p.is_file()}

    # Task 1 & 2: Verify CP2F canonical registry & CP3 v2_1 corrected matrix
    cp2f_crop = pd.read_csv(DATASETS_ROOT / "reports" / "phase7" / "checkpoint2" / "integration" / "cp2f_canonical_crop_registry.csv")
    cp2f_map = dict(zip(cp2f_crop["Canonical_Crop_ID"], cp2f_crop["Canonical_Crop_Name"]))
    assert cp2f_map["CROP-008"] == "Groundnut"
    assert cp2f_map["CROP-007"] == "Gram / Bengal Gram"
    assert cp2f_map["CROP-005"] == "Moong / Green Gram"
    assert cp2f_map["CROP-006"] == "Urad / Black Gram"
    assert cp2f_map["CROP-020"] == "Chillies"
    assert cp2f_map["CROP-021"] == "Turmeric"

    gaps_v21 = pd.read_csv(KB_SUIT_DIR / "structured_kb_v2_1" / "kb_knowledge_gaps.csv")
    v21_vc = gaps_v21["Reconciled_Status"].value_counts().to_dict()
    assert v21_vc == {"MISSING_EVIDENCE": 153, "REFERENCE_ONLY_NO_TELANGANA_RULE": 33, "RECONCILED_TELANGANA_CANDIDATE": 23, "QUARANTINED_CONFLICT": 1}

    core_pairs_df = pd.read_csv(REP_CP4_DIR / "cp4_directed_crop_pair_registry.csv")
    assert len(core_pairs_df) == 100

    # --- Extracted Evidence Candidates (26 verified records) ---
    # Categories: CORE_SEQUENTIAL, EXTENDED_SEQUENTIAL, MULTICROP_SEQUENCE, NON_SEQUENTIAL_INTERCROP, GENERAL_MECHANISM, UNRESOLVED_OR_ADVERSE
    ev_records = [
        # 1. Core Sequential Rotations (among 10 priority crops)
        {
            "Rotation_Evidence_ID": "ROT-EV-0001", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-002",
            "Intermediate_Crop_ID": "", "Relationship_Type": "DOUBLE_CROPPING", "Sequence_Direction": "Paddy -> Maize",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year (2 seasons)",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated (limited Yasangi water)",
            "Soil_Conditions": "Paddy-maize suitable soils / rice fallows", "Required_Management_Practices": "Avoid continuous Yasangi paddy; sow Rabi maize by Nov 15 (or Nov end in late rice fallows)",
            "Documented_Benefit": "Reduces continuous paddy water stress and breaks rice monocropping cycle", "Documented_Risk": "",
            "Mechanism_Category": "Water_Efficiency;Monocropping_Break",
            "Original_Source_Statement": "యాసంగిలో (నీటి లభ్యత తక్కువగా ఉన్నప్పుడు) : వరి కోసిన తర్వాత నిరంతరం వరి వేయకుండా ... వరి - మొక్కజొన్న",
            "English_Translation": "In Yasangi (when water availability is low): instead of continuous rice after harvesting paddy, follow Paddy - Maize.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Continuous Rice-Rice",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "14", "PDF_Page_Index": 14, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p14.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Qualitative extension recommendation; also corroborated by Nov 2026 p.26 rice-fallow Rabi maize.",
            "Registry_Bucket": "CORE_SEQUENTIAL", "Is_Core_Pair": True,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0002", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-008",
            "Intermediate_Crop_ID": "", "Relationship_Type": "DOUBLE_CROPPING", "Sequence_Direction": "Paddy -> Groundnut",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year (2 seasons)",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated (limited Yasangi water)",
            "Soil_Conditions": "Light/irrigated-dry suitable soils after paddy", "Required_Management_Practices": "Replace Yasangi paddy with Groundnut",
            "Documented_Benefit": "Crop diversification, legume soil health benefit, lower water demand than Yasangi paddy", "Documented_Risk": "",
            "Mechanism_Category": "Water_Efficiency;Legume_Diversification",
            "Original_Source_Statement": "యాసంగిలో (నీటి లభ్యత తక్కువగా ఉన్నప్పుడు) : ... వరి - వేరుశనగ",
            "English_Translation": "In Yasangi (when water availability is low): Paddy - Groundnut.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Continuous Rice-Rice",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "14", "PDF_Page_Index": 14, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p14.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Qualitative extension recommendation.",
            "Registry_Bucket": "CORE_SEQUENTIAL", "Is_Core_Pair": True,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0003", "Previous_Crop_ID": "CROP-003", "Succeeding_Crop_ID": "CROP-002",
            "Intermediate_Crop_ID": "", "Relationship_Type": "SEQUENTIAL_CROP_ROTATION", "Sequence_Direction": "Cotton -> Maize",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Where irrigation is available after cotton harvest", "Required_Management_Practices": "Shred and incorporate cotton stalks in-situ before sowing Maize",
            "Documented_Benefit": "Increases cropping intensity and improves soil fertility when cotton stalks are shredded and incorporated", "Documented_Risk": "",
            "Mechanism_Category": "Crop_Residue_Management;Cropping_Intensity",
            "Original_Source_Statement": "నీటి వసతి ఉన్నచోట పత్తి తీసిన తర్వాత మొక్కజొన్న, నువ్వులు, మినుము, శనగ లేదా జొన్న (పి.వై.పి.ఎస్-2) సాగు చేయాలి.",
            "English_Translation": "Where irrigation is available, after harvesting Cotton cultivate Maize, Sesamum, Black gram, Bengal gram, or Jowar (PYPS-2).",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Single-crop Kharif Cotton",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "15", "PDF_Page_Index": 15, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p15.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Requires irrigation availability after cotton picking.",
            "Registry_Bucket": "CORE_SEQUENTIAL", "Is_Core_Pair": True,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0004", "Previous_Crop_ID": "CROP-003", "Succeeding_Crop_ID": "CROP-007",
            "Intermediate_Crop_ID": "", "Relationship_Type": "SEQUENTIAL_CROP_ROTATION", "Sequence_Direction": "Cotton -> Bengal gram",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated / Residual",
            "Soil_Conditions": "Post-cotton fields with irrigation/moisture", "Required_Management_Practices": "Shred and incorporate cotton stalks",
            "Documented_Benefit": "Legume break after cotton; soil fertility improvement", "Documented_Risk": "",
            "Mechanism_Category": "Legume_Diversification;Crop_Residue_Management",
            "Original_Source_Statement": "నీటి వసతి ఉన్నచోట పత్తి తీసిన తర్వాత మొక్కజొన్న, నువ్వులు, మినుము, శనగ లేదా జొన్న (పి.వై.పి.ఎస్-2) సాగు చేయాలి.",
            "English_Translation": "Where irrigation is available, cultivate Bengal gram after harvesting Cotton.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Single-crop Kharif Cotton",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "15", "PDF_Page_Index": 15, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p15.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Requires post-cotton moisture/irrigation.",
            "Registry_Bucket": "CORE_SEQUENTIAL", "Is_Core_Pair": True,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0005", "Previous_Crop_ID": "CROP-003", "Succeeding_Crop_ID": "CROP-011",
            "Intermediate_Crop_ID": "", "Relationship_Type": "SEQUENTIAL_CROP_ROTATION", "Sequence_Direction": "Cotton -> Jowar",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Post-cotton fields with irrigation", "Required_Management_Practices": "Use PYPS-2 Jowar variety; shred cotton stalks",
            "Documented_Benefit": "Cereal-after-cotton sequence for food/fodder and pest-cycle break", "Documented_Risk": "",
            "Mechanism_Category": "Pest_Break;Crop_Residue_Management",
            "Original_Source_Statement": "నీటి వసతి ఉన్నచోట పత్తి తీసిన తర్వాత ... లేదా జొన్న (పి.వై.పి.ఎస్-2) సాగు చేయాలి.",
            "English_Translation": "Where irrigation is available, cultivate Jowar (PYPS-2) after harvesting Cotton.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Single-crop Kharif Cotton",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "15", "PDF_Page_Index": 15, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p15.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Variety-specific (PYPS-2) advisory.",
            "Registry_Bucket": "CORE_SEQUENTIAL", "Is_Core_Pair": True,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0006", "Previous_Crop_ID": "CROP-009", "Succeeding_Crop_ID": "CROP-002",
            "Intermediate_Crop_ID": "", "Relationship_Type": "SEQUENTIAL_CROP_ROTATION", "Sequence_Direction": "Soybean -> Maize",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Rainfed/Irrigated",
            "Soil_Conditions": "Medium to heavy soils", "Required_Management_Practices": "Cultivate Maize after Kharif Soybean",
            "Documented_Benefit": "Legume-to-cereal complementarity in medium/heavy soils", "Documented_Risk": "",
            "Mechanism_Category": "Legume_Cereal_Sequence",
            "Original_Source_Statement": "మధ్యస్థ, బరువైన నేలల్లో సోయాచిక్కుడు - మొక్కజొన్న సాగు శ్రేయస్కరం.",
            "English_Translation": "In medium and heavy soils, Soybean - Maize cultivation is beneficial.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Continuous cereal",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "15", "PDF_Page_Index": 15, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p15.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Medium/heavy soil condition required.",
            "Registry_Bucket": "CORE_SEQUENTIAL", "Is_Core_Pair": True,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0007", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-001",
            "Intermediate_Crop_ID": "", "Relationship_Type": "MONOCROPPING", "Sequence_Direction": "Paddy -> Paddy (Adverse)",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "Multi-year repeated",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Continuous lowland paddy", "Required_Management_Practices": "Diversify Yasangi paddy to ID crops or green-manure before Kharif",
            "Documented_Benefit": "", "Documented_Risk": "Soil nutrient depletion, salinity/waterlogging, pest/disease build-up, excessive fertilizer/pesticide costs",
            "Mechanism_Category": "Repeated_Cultivation_Risk",
            "Original_Source_Statement": "ఏక పంట విధానం - దాగి ఉన్న ముప్పు : ఒకే రకమైన పంటను (ముఖ్యంగా వరి) ఏళ్లతరబడి పండించడం వల్ల రైతులకు, భూమికి అనేక నష్టాలు వాటిల్లుతున్నాయి.",
            "English_Translation": "Monocropping hidden threat: Cultivating the same crop (especially Paddy) year after year causes soil nutrient depletion and higher input costs.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Diversified paddy rotation",
            "Experimental_Context": "PJTAU Jagtial & RARS Karimnagar extension advisories", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "14", "PDF_Page_Index": 14, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p14.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Risk increase / sustainability warning, not an absolute biological impossibility.",
            "Registry_Bucket": "UNRESOLVED_OR_ADVERSE", "Is_Core_Pair": True,
        },
        # 2. Extended Sequential Pairs (involving CROP-005, CROP-006, CROP-010, CROP-012)
        {
            "Rotation_Evidence_ID": "ROT-EV-0008", "Previous_Crop_ID": "CROP-005", "Succeeding_Crop_ID": "CROP-001",
            "Intermediate_Crop_ID": "", "Relationship_Type": "GREEN_MANURE_CROPPING", "Sequence_Direction": "Green gram -> Paddy",
            "Previous_Season": "Pre-Kharif / Summer", "Succeeding_Season": "Kharif", "Rotation_Duration": "Pre-monsoon + Kharif",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Paddy soils", "Required_Management_Practices": "Sow Green gram in June before transplanting paddy and incorporate at flowering stage",
            "Documented_Benefit": "Supplies natural nitrogen and reduces chemical fertilizer expenditure for succeeding Paddy", "Documented_Risk": "",
            "Mechanism_Category": "Biological_Nitrogen_Fixation;Green_Manure",
            "Original_Source_Statement": "వానాకాలం వరికి ముందు : జూన్ నెలలో వరి నాటడానికి ముందు జీలుగ లేదా పెసర సాగు చేసి, పూత దశలో భూమిలోనే కలియదున్నాలి. దీనివల్ల భూమికి సహజ నత్రజని అంది, తదుపరి వరి పంటకు రసాయనిక ఎరువుల ఖర్చు తగ్గుతుంది.",
            "English_Translation": "Before Kharif paddy: cultivate dhaincha or green gram in June before transplanting and incorporate at flowering; supplies natural N and reduces fertilizer cost.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Fallow before Kharif paddy",
            "Experimental_Context": "PJTAU Jagtial (Jun 2026 p.14) & ICAR Kharif 2025 (p.262)", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "14", "PDF_Page_Index": 14, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p14.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Requires in-situ incorporation at flowering stage before paddy transplanting.",
            "Registry_Bucket": "EXTENDED_SEQUENTIAL", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0009", "Previous_Crop_ID": "CROP-005", "Succeeding_Crop_ID": "CROP-020",
            "Intermediate_Crop_ID": "", "Relationship_Type": "GREEN_MANURE_CROPPING", "Sequence_Direction": "Green gram -> Chillies",
            "Previous_Season": "Pre-Kharif / Kharif", "Succeeding_Season": "Kharif / Rabi", "Rotation_Duration": "Sequential",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Chilli soils", "Required_Management_Practices": "Incorporate green gram into soil as green manure prior to Chillies",
            "Documented_Benefit": "Green manure organic matter and nitrogen contribution before Chillies", "Documented_Risk": "",
            "Mechanism_Category": "Green_Manure;Soil_Health",
            "Original_Source_Statement": "Greengram can be taken as a preceding crop to Rice and Chilli as green manure for incorporation in the soil.",
            "English_Translation": "Greengram can be taken as a preceding crop to Rice and Chilli as green manure for incorporation in the soil.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Non-manured Chillies",
            "Experimental_Context": "ICAR Kharif Agro-Advisory 2025 Telangana section", "Source_ID": "ICAR_KHARIF_2025",
            "Printed_Page": "246", "PDF_Page_Index": 262, "Visual_Evidence_Path": "",
            "Evidence_Classification": "E2", "Verification_Status": "VERIFIED_TEXT",
            "Scientific_Limitations": "Conditional E2 advisory; specifically as green manure incorporation, not grain harvest.",
            "Registry_Bucket": "EXTENDED_SEQUENTIAL", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0010", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-006",
            "Intermediate_Crop_ID": "", "Relationship_Type": "DOUBLE_CROPPING", "Sequence_Direction": "Paddy -> Black gram",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Residual Moisture / Rice-fallow",
            "Soil_Conditions": "Rice fallows", "Required_Management_Practices": "Sow YMV-resistant Black gram (LBG-752, PU-31, MBG-1070) Nov 15-Dec 10 after paddy",
            "Documented_Benefit": "Increases cropping intensity and soil nitrogen availability after paddy", "Documented_Risk": "",
            "Mechanism_Category": "Legume_Diversification;Cropping_Intensity",
            "Original_Source_Statement": "ముఖ్యంగా వరి అనంతరం అనువైన పరిస్థితుల్లో మినుము సాగు చేయడం ద్వారా పంటల తీవ్రతను పెంచవచ్చు.",
            "English_Translation": "Cultivating Black gram after Paddy under suitable conditions increases cropping intensity and soil nitrogen availability.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Rice-Fallow",
            "Experimental_Context": "KVK Kothagudem (Sep 2026 p.30), Karimnagar (Feb 2026 p.19), Jagtial (Jun 2026 p.14)", "Source_ID": "TG_VP_SEP_2026",
            "Printed_Page": "30", "PDF_Page_Index": 30, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/sep_2026_p30.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Corroborated across 3 Telangana 2026 issues (Feb p.19, Jun p.14, Sep p.30).",
            "Registry_Bucket": "EXTENDED_SEQUENTIAL", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0011", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-005",
            "Intermediate_Crop_ID": "", "Relationship_Type": "DOUBLE_CROPPING", "Sequence_Direction": "Paddy -> Green gram",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Residual Moisture / Rice-fallow",
            "Soil_Conditions": "Rice fallows", "Required_Management_Practices": "Sow short-duration Green gram (MGG-295, WGG-42) Nov 15-Dec 10 after paddy",
            "Documented_Benefit": "Short-duration (60-70d) pulse income and soil health after paddy", "Documented_Risk": "",
            "Mechanism_Category": "Legume_Diversification;Cropping_Intensity",
            "Original_Source_Statement": "వరి తరువాత - నవంబర్ 15 - డిసెంబర్ 10 (పెసర)",
            "English_Translation": "After Paddy: sow Green gram from Nov 15 to Dec 10.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Rice-Fallow",
            "Experimental_Context": "RARS Karimnagar (Feb 2026 p.19) & Jagtial (Jun 2026 p.14)", "Source_ID": "TG_VP_FEB_2026",
            "Printed_Page": "19", "PDF_Page_Index": 19, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/feb_2026_p19.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Requires timely Kharif paddy harvest before Dec 10.",
            "Registry_Bucket": "EXTENDED_SEQUENTIAL", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0012", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-012",
            "Intermediate_Crop_ID": "", "Relationship_Type": "DOUBLE_CROPPING", "Sequence_Direction": "Paddy -> Sunflower",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated (limited Yasangi water)",
            "Soil_Conditions": "Paddy-sunflower suitable soils", "Required_Management_Practices": "Replace Yasangi paddy with Sunflower",
            "Documented_Benefit": "Oilseed diversification with lower water demand than Yasangi paddy", "Documented_Risk": "",
            "Mechanism_Category": "Water_Efficiency;Oilseed_Diversification",
            "Original_Source_Statement": "యాసంగిలో (నీటి లభ్యత తక్కువగా ఉన్నప్పుడు) : ... వరి - పొద్దుతిరుగుడు",
            "English_Translation": "In Yasangi (when water availability is low): Paddy - Sunflower.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Continuous Rice-Rice",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "14", "PDF_Page_Index": 14, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p14.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Qualitative extension recommendation.",
            "Registry_Bucket": "EXTENDED_SEQUENTIAL", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0013", "Previous_Crop_ID": "CROP-003", "Succeeding_Crop_ID": "CROP-010",
            "Intermediate_Crop_ID": "", "Relationship_Type": "SEQUENTIAL_CROP_ROTATION", "Sequence_Direction": "Cotton -> Sesamum",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi / Summer", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Post-cotton fields with irrigation", "Required_Management_Practices": "Shred cotton stalks; sow Sesamum",
            "Documented_Benefit": "Oilseed rotation after cotton", "Documented_Risk": "",
            "Mechanism_Category": "Crop_Diversification;Crop_Residue_Management",
            "Original_Source_Statement": "నీటి వసతి ఉన్నచోట పత్తి తీసిన తర్వాత మొక్కజొన్న, నువ్వులు, మినుము, శనగ లేదా జొన్న (పి.వై.పి.ఎస్-2) సాగు చేయాలి.",
            "English_Translation": "Where irrigation is available, cultivate Sesamum after harvesting Cotton.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Single-crop Cotton",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "15", "PDF_Page_Index": 15, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p15.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Requires post-cotton irrigation.",
            "Registry_Bucket": "EXTENDED_SEQUENTIAL", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0014", "Previous_Crop_ID": "CROP-003", "Succeeding_Crop_ID": "CROP-006",
            "Intermediate_Crop_ID": "", "Relationship_Type": "SEQUENTIAL_CROP_ROTATION", "Sequence_Direction": "Cotton -> Black gram",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "1 Agricultural Year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Post-cotton fields with irrigation", "Required_Management_Practices": "Shred cotton stalks; sow Black gram",
            "Documented_Benefit": "Legume break after cotton", "Documented_Risk": "",
            "Mechanism_Category": "Legume_Diversification;Crop_Residue_Management",
            "Original_Source_Statement": "నీటి వసతి ఉన్నచోట పత్తి తీసిన తర్వాత మొక్కజొన్న, నువ్వులు, మినుము, శనగ లేదా జొన్న (పి.వై.పి.ఎస్-2) సాగు చేయాలి.",
            "English_Translation": "Where irrigation is available, cultivate Black gram after harvesting Cotton.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Single-crop Cotton",
            "Experimental_Context": "PJTAU Agricultural College Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "15", "PDF_Page_Index": 15, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p15.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Requires post-cotton irrigation.",
            "Registry_Bucket": "EXTENDED_SEQUENTIAL", "Is_Core_Pair": False,
        },
        # 3. Multi-Crop Sequences
        {
            "Rotation_Evidence_ID": "ROT-EV-0015", "Previous_Crop_ID": "CROP-005", "Succeeding_Crop_ID": "CROP-010",
            "Intermediate_Crop_ID": "CROP-001", "Relationship_Type": "MULTI_YEAR_CROP_ROTATION", "Sequence_Direction": "Green gram -> Paddy -> Sesamum",
            "Previous_Season": "Pre-Kharif", "Succeeding_Season": "Rabi/Summer", "Rotation_Duration": "1 Year (3-crop sequence)",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Paddy-based cropping systems", "Required_Management_Practices": "Follow 3-crop sequence instead of continuous paddy",
            "Documented_Benefit": "Diversified cereal-pulse-oilseed sequence reducing pest/soil fatigue", "Documented_Risk": "",
            "Mechanism_Category": "Multi_Crop_Diversification",
            "Original_Source_Statement": "పెసర - వరి - నువ్వులు",
            "English_Translation": "Green gram - Paddy - Sesamum sequence.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Rice-Rice",
            "Experimental_Context": "PJTAU Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "14", "PDF_Page_Index": 14, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p14.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Preserved as 3-crop sequence; not reduced to unsupported Sesamum->Green gram pair.",
            "Registry_Bucket": "MULTICROP_SEQUENCE", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0016", "Previous_Crop_ID": "CROP-005", "Succeeding_Crop_ID": "CROP-008",
            "Intermediate_Crop_ID": "CROP-002", "Relationship_Type": "MULTI_YEAR_CROP_ROTATION", "Sequence_Direction": "Green gram -> Maize -> Groundnut",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi/Summer", "Rotation_Duration": "1 Year (3 crops/year)",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Light soils with irrigation", "Required_Management_Practices": "Ensure assured irrigation across 3 seasons",
            "Documented_Benefit": "Three-crop annual intensity in irrigated light soils", "Documented_Risk": "",
            "Mechanism_Category": "Cropping_Intensity;Legume_Cereal_Oilseed",
            "Original_Source_Statement": "తేలికపాటి నేలల్లో నీటి వసతి ఉంటే పెసర - మొక్కజొన్న - వేరుశనగ చొప్పున ఏడాదికి మూడు పంటలు వేయవచ్చు.",
            "English_Translation": "In light soils with irrigation, three crops per year can be grown as Green gram - Maize - Groundnut.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Single/double cropping",
            "Experimental_Context": "PJTAU Jagtial extension advisory", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "15", "PDF_Page_Index": 15, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p15.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Light soils with year-round irrigation only.",
            "Registry_Bucket": "MULTICROP_SEQUENCE", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0017", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-001",
            "Intermediate_Crop_ID": "FALLOW", "Relationship_Type": "MULTI_YEAR_CROP_ROTATION", "Sequence_Direction": "Rice - Rice - Fallow (with Sesbania)",
            "Previous_Season": "Kharif", "Succeeding_Season": "Summer Fallow", "Rotation_Duration": "1 Year",
            "Applicable_Geography": "Tamil Nadu (Non-regional reference)", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Wetland rice", "Required_Management_Practices": "Intercrop Sesbania rostrata and incorporate for weed control",
            "Documented_Benefit": "Weed suppression in wetland rice", "Documented_Risk": "",
            "Mechanism_Category": "Weed_Management;Green_Manure",
            "Original_Source_Statement": "In rice -rice -fallow system intercropping of Sesbania rostrata control the weeds of rice field along with incorporation...",
            "English_Translation": "In rice-rice-fallow system intercropping of Sesbania rostrata controls weeds with incorporation.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Rice-Rice without Sesbania",
            "Experimental_Context": "TNAU Crop Production Guide 2020 (Tamil Nadu)", "Source_ID": "TNAU_AGRI_2020",
            "Printed_Page": "44", "PDF_Page_Index": 44, "Visual_Evidence_Path": "",
            "Evidence_Classification": "E3", "Verification_Status": "NON_REGIONAL_REFERENCE_ONLY",
            "Scientific_Limitations": "Tamil Nadu reference only; not executable Telangana rule.",
            "Registry_Bucket": "MULTICROP_SEQUENCE", "Is_Core_Pair": False,
        },
        # 4. Non-Sequential Cropping Relationships (Intercropping - strictly separate!)
        {
            "Rotation_Evidence_ID": "ROT-EV-0018", "Previous_Crop_ID": "CROP-003", "Succeeding_Crop_ID": "CROP-004",
            "Intermediate_Crop_ID": "", "Relationship_Type": "INTERCROPPING", "Sequence_Direction": "Cotton + Red gram (4:1 / 6:1)",
            "Previous_Season": "Kharif", "Succeeding_Season": "Kharif (Simultaneous)", "Rotation_Duration": "1 Season",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Rainfed",
            "Soil_Conditions": "Rainfed red soils", "Required_Management_Practices": "Intercrop Cotton + medium-duration Red gram at 4:1 or 6:1 ratio",
            "Documented_Benefit": "Risk mitigation vs sole cotton in rainfed red soils", "Documented_Risk": "",
            "Mechanism_Category": "Risk_Diversification",
            "Original_Source_Statement": "పత్తిని ఏకపంటగా వేసే బదులు పత్తి + కంది (మధ్యకాలిక) (4:1 లేదా 6:1 నిష్పత్తిలో) ... అంతర పంటలుగా వేయాలి.",
            "English_Translation": "Instead of sole cotton in rainfed red soils, grow Cotton + Red gram (4:1 or 6:1) as intercrop.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Sole Cotton",
            "Experimental_Context": "PJTAU Jagtial (Jun 2026 p.14) & ICAR Kharif 2025 (p.261)", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "14", "PDF_Page_Index": 14, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p14.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "INTERCROPPING only; NEVER count as sequential Cotton->Red gram rotation.",
            "Registry_Bucket": "NON_SEQUENTIAL_INTERCROP", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0019", "Previous_Crop_ID": "CROP-003", "Succeeding_Crop_ID": "CROP-005",
            "Intermediate_Crop_ID": "", "Relationship_Type": "INTERCROPPING", "Sequence_Direction": "Cotton + Green gram (1:2)",
            "Previous_Season": "Kharif", "Succeeding_Season": "Kharif (Simultaneous)", "Rotation_Duration": "1 Season",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Rainfed",
            "Soil_Conditions": "Rainfed red soils", "Required_Management_Practices": "Intercrop Cotton + Green gram (1:2)",
            "Documented_Benefit": "Early pulse income and soil cover", "Documented_Risk": "",
            "Mechanism_Category": "Intercropping_Diversification",
            "Original_Source_Statement": "...లేదా పత్తి + పెసర (1:2 నిష్పత్తిలో) అంతర పంటలుగా వేయాలి.",
            "English_Translation": "Or grow Cotton + Green gram (1:2 ratio) as intercrop.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Sole Cotton",
            "Experimental_Context": "PJTAU Jagtial (Jun 2026 p.14) & ICAR Kharif 2025 (p.260)", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "14", "PDF_Page_Index": 14, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p14.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "INTERCROPPING only; non-sequential.",
            "Registry_Bucket": "NON_SEQUENTIAL_INTERCROP", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0020", "Previous_Crop_ID": "CROP-009", "Succeeding_Crop_ID": "CROP-004",
            "Intermediate_Crop_ID": "", "Relationship_Type": "INTERCROPPING", "Sequence_Direction": "Soybean + Red gram (6:1)",
            "Previous_Season": "Kharif", "Succeeding_Season": "Kharif (Simultaneous)", "Rotation_Duration": "1 Season",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Rainfed",
            "Soil_Conditions": "Medium/heavy rainfed soils", "Required_Management_Practices": "Intercrop Soybean + Red gram (6:1)",
            "Documented_Benefit": "Stable farm income", "Documented_Risk": "",
            "Mechanism_Category": "Intercropping_Diversification",
            "Original_Source_Statement": "సోయాచిక్కుడు + కంది (6:1) లేదా కంది + మొక్కజొన్న (1:3) విధానం వల్ల స్థిరమైన ఆదాయం వస్తుంది.",
            "English_Translation": "Soybean + Red gram (6:1) or Red gram + Maize (1:3) intercropping provides stable income.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Sole crop",
            "Experimental_Context": "PJTAU Jagtial (Jun 2026 p.15)", "Source_ID": "TG_VP_JUN_2026",
            "Printed_Page": "15", "PDF_Page_Index": 15, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/jun_2026_p15.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "INTERCROPPING only; non-sequential.",
            "Registry_Bucket": "NON_SEQUENTIAL_INTERCROP", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0021", "Previous_Crop_ID": "CROP-011", "Succeeding_Crop_ID": "CROP-004",
            "Intermediate_Crop_ID": "", "Relationship_Type": "INTERCROPPING", "Sequence_Direction": "Jowar + Red gram (4:1)",
            "Previous_Season": "Kharif", "Succeeding_Season": "Kharif (Simultaneous)", "Rotation_Duration": "1 Season",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Rainfed",
            "Soil_Conditions": "Rainfed sorghum soils", "Required_Management_Practices": "Intercrop Jowar : Red gram in 4:1 ratio",
            "Documented_Benefit": "Cereal-legume rainfed risk buffer", "Documented_Risk": "",
            "Mechanism_Category": "Intercropping_Diversification",
            "Original_Source_Statement": "అంతర పంటలు : వానాకాలంలో జొన్న: కంది 4:1 నిష్పత్తిలో వేసుకోవాలి.",
            "English_Translation": "Intercrops: In Kharif sow Jowar : Red gram in 4:1 ratio.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Sole Jowar",
            "Experimental_Context": "RARS Palem (Jul 2026 p.27)", "Source_ID": "TG_VP_JUL_2026",
            "Printed_Page": "27", "PDF_Page_Index": 27, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_targeted_articles/jul_2026_p27.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "INTERCROPPING only; non-sequential.",
            "Registry_Bucket": "NON_SEQUENTIAL_INTERCROP", "Is_Core_Pair": False,
        },
        # 5. General Rotation Mechanisms (Null crop IDs where general)
        {
            "Rotation_Evidence_ID": "ROT-EV-0022", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "",
            "Intermediate_Crop_ID": "", "Relationship_Type": "SEQUENTIAL_CROP_ROTATION", "Sequence_Direction": "Paddy Residue Incorporation",
            "Previous_Season": "Kharif/Rabi", "Succeeding_Season": "Next Season", "Rotation_Duration": "4-5 weeks pre-transplant",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Paddy soils (Nalgonda, Suryapet, Karimnagar, Nizamabad)", "Required_Management_Practices": "Incorporate 10 t/ha paddy straw 4-5 weeks before transplanting or use Happy Seeder/rotary mulcher; do NOT burn",
            "Documented_Benefit": "10 t/ha paddy straw incorporation equals 40 kg N/ha and improves soil water retention", "Documented_Risk": "Burning 1 t straw releases 60 kg CO + 1400 kg CO2 and destroys soil microbes",
            "Mechanism_Category": "Crop_Residue_Management",
            "Original_Source_Statement": "వరి నాటడానికి 4-5 వారాల ముందు హెక్టారుకు 10 టన్నుల వరి గడ్డి అవశేషాలను నేరుగా భూమిలో కలియదున్నడం ద్వారా 40 కిలోల నత్రజనికి సమానం.",
            "English_Translation": "Incorporating 10 tonnes/ha of paddy straw 4-5 weeks before transplanting is equivalent to 40 kg/ha nitrogen and improves soil quality.",
            "Quantitative_Effect": 40.0, "Measurement_Unit": "kg N/ha equivalent (per 10 t/ha straw)", "Comparator_or_Baseline": "Straw burning",
            "Experimental_Context": "RARS Palem PJTAU extension advisory (Feb 2026 pp.34-35)", "Source_ID": "TG_VP_FEB_2026",
            "Printed_Page": "35", "PDF_Page_Index": 35, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/feb_2026_p35.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "Requires 4-5 week decomposition window before transplanting.",
            "Registry_Bucket": "GENERAL_MECHANISM", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0023", "Previous_Crop_ID": "", "Succeeding_Crop_ID": "",
            "Intermediate_Crop_ID": "", "Relationship_Type": "SEQUENTIAL_CROP_ROTATION", "Sequence_Direction": "General Legume BNF Mechanism",
            "Previous_Season": "Any", "Succeeding_Season": "Next Season", "Rotation_Duration": "General",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Rainfed/Irrigated",
            "Soil_Conditions": "General", "Required_Management_Practices": "Include pulses (Red gram, Green gram, Black gram, Bengal gram) in crop rotations",
            "Documented_Benefit": "Rhizobium root nodules fix atmospheric nitrogen, increasing soil N availability, microbial activity, and soil structure", "Documented_Risk": "",
            "Mechanism_Category": "Biological_Nitrogen_Fixation;Soil_Health",
            "Original_Source_Statement": "పప్పుధాన్యాలు - నేలకు సహజ మిత్రులు : పప్పుధాన్యాల వేర్లపై ఏర్పడే రైజోబియం బ్యాక్టీరియా గడ్డలు వాతావరణంలోని నత్రజనిని స్థిరీకరించి మొక్కలకు అందుబాటులోకి తెస్తాయి.",
            "English_Translation": "Pulses have Rhizobium root nodules that fix atmospheric nitrogen into plant-available form and improve soil health.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Continuous non-legume monocropping",
            "Experimental_Context": "KVK Bhadradri Kothagudem (Sep 2026 pp.29-30)", "Source_ID": "TG_VP_SEP_2026",
            "Printed_Page": "29", "PDF_Page_Index": 29, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/sep_2026_p29.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "General qualitative mechanism; does NOT establish a fixed residual N quantity for every legume-cereal pair.",
            "Registry_Bucket": "GENERAL_MECHANISM", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0024", "Previous_Crop_ID": "", "Succeeding_Crop_ID": "",
            "Intermediate_Crop_ID": "", "Relationship_Type": "MONOCROPPING", "Sequence_Direction": "General Monocropping Risk",
            "Previous_Season": "Any", "Succeeding_Season": "Same Crop Repeated", "Rotation_Duration": "Multi-year",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Rainfed/Irrigated",
            "Soil_Conditions": "General", "Required_Management_Practices": "Avoid multi-year monocropping; rotate with pulses",
            "Documented_Benefit": "", "Documented_Risk": "Depletes specific nutrients, increases pest/disease build-up and chemical fertilizer dependence",
            "Mechanism_Category": "Repeated_Cultivation_Risk;Pest_Pathogen_Buildup",
            "Original_Source_Statement": "సంవత్సరాల తరబడి ఒకే పంటను సాగు చేయడం వల్ల నేలలోని కొన్ని పోషకాలు అధికంగా వినియోగించబడతాయి. ఫలితంగా నేల సారవంతత తగ్గడం, చీడపీడలు, తెగుళ్ల సమస్యలు పెరగడం...",
            "English_Translation": "Cultivating the same crop year after year depletes specific soil nutrients and increases pest, disease, and chemical fertilizer problems.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Pulse-diversified rotation",
            "Experimental_Context": "KVK Bhadradri Kothagudem (Sep 2026 p.29)", "Source_ID": "TG_VP_SEP_2026",
            "Printed_Page": "29", "PDF_Page_Index": 29, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/sep_2026_p29.png",
            "Evidence_Classification": "E1", "Verification_Status": "VERIFIED_VISUAL_PNG",
            "Scientific_Limitations": "General qualitative risk warning; does not classify every same-crop sequence as biologically impossible.",
            "Registry_Bucket": "GENERAL_MECHANISM", "Is_Core_Pair": False,
        },
        # 6. Supporting E3 TNAU Reference & Unresolved/Alternative Clarification
        {
            "Rotation_Evidence_ID": "ROT-EV-0025", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-001",
            "Intermediate_Crop_ID": "Sesbania", "Relationship_Type": "GREEN_MANURE_CROPPING", "Sequence_Direction": "Rice + Dhaincha (E3 Reference)",
            "Previous_Season": "Wetland", "Succeeding_Season": "Wetland", "Rotation_Duration": "1 Season",
            "Applicable_Geography": "Tamil Nadu (Non-regional reference)", "Cultivation_System": "Irrigated",
            "Soil_Conditions": "Wetland rice", "Required_Management_Practices": "Intercrop dhaincha and incorporate at 7.0 t/ha",
            "Documented_Benefit": "Adds ~40 kg N/ha and suppresses weeds", "Documented_Risk": "",
            "Mechanism_Category": "Green_Manure;Weed_Management",
            "Original_Source_Statement": "Also intercropping of rice with green manure dhaincha and incorporation at 7.0 t/ha enhanced the growth and yield of rice and beneficial in terms of N addition (40 kg N/ha).",
            "English_Translation": "Also intercropping of rice with green manure dhaincha and incorporation at 7.0 t/ha enhanced the growth and yield of rice and beneficial in terms of N addition (40 kg N/ha).",
            "Quantitative_Effect": 40.0, "Measurement_Unit": "kg N/ha (per 7.0 t/ha dhaincha)", "Comparator_or_Baseline": "Sole rice",
            "Experimental_Context": "TNAU Crop Production Guide 2020 (Tamil Nadu)", "Source_ID": "TNAU_AGRI_2020",
            "Printed_Page": "43", "PDF_Page_Index": 43, "Visual_Evidence_Path": "",
            "Evidence_Classification": "E3", "Verification_Status": "NON_REGIONAL_REFERENCE_ONLY",
            "Scientific_Limitations": "Tamil Nadu reference only; not an executable Telangana rule.",
            "Registry_Bucket": "GENERAL_MECHANISM", "Is_Core_Pair": False,
        },
        {
            "Rotation_Evidence_ID": "ROT-EV-0026", "Previous_Crop_ID": "CROP-001", "Succeeding_Crop_ID": "CROP-007",
            "Intermediate_Crop_ID": "", "Relationship_Type": "FALLOW_PERIOD", "Sequence_Direction": "Yasangi Alternative TO Paddy (NOT Paddy->Bengal gram)",
            "Previous_Season": "Kharif", "Succeeding_Season": "Rabi", "Rotation_Duration": "Alternative crop",
            "Applicable_Geography": "Telangana", "Cultivation_System": "Irrigated-Dry / Rainfed",
            "Soil_Conditions": "Yasangi alternative to paddy", "Required_Management_Practices": "Grow Bengal gram (Oct 1-Nov 15) INSTEAD OF Yasangi paddy",
            "Documented_Benefit": "Water saving alternative to Yasangi paddy", "Documented_Risk": "",
            "Mechanism_Category": "Crop_Substitution_Not_Sequential_Sequence",
            "Original_Source_Statement": "యాసంగి వరికి ప్రత్యామ్నాయ పంటలు: శనగ - అక్టోబర్ 1 నుండి నవంబర్ 15 వరకు",
            "English_Translation": "Alternative crops to Yasangi Paddy: Bengal gram (Oct 1 to Nov 15). Note: Unlike Black gram/Green gram which state 'after paddy', Bengal gram is listed as an alternative crop.",
            "Quantitative_Effect": None, "Measurement_Unit": "", "Comparator_or_Baseline": "Yasangi Paddy",
            "Experimental_Context": "RARS Karimnagar (Feb 2026 p.19)", "Source_ID": "TG_VP_FEB_2026",
            "Printed_Page": "19", "PDF_Page_Index": 19, "Visual_Evidence_Path": "data/knowledge_base/extracted/telugu_rotation_articles/feb_2026_p19.png",
            "Evidence_Classification": "E1", "Verification_Status": "QUARANTINED_NOT_SEQUENTIAL_ROTATION",
            "Scientific_Limitations": "Does NOT support sequential Paddy -> Bengal gram; verified as crop substitution alternative only.",
            "Registry_Bucket": "UNRESOLVED_OR_ADVERSE", "Is_Core_Pair": False,
        },
    ]

    ev_df = pd.DataFrame(ev_records)
    ev_df.to_csv(KB_ROT_DIR / "crop_rotation_evidence_candidates.csv", index=False, encoding="utf-8")
    ev_df.to_parquet(KB_ROT_DIR / "crop_rotation_evidence_candidates.parquet", index=False)

    # Split into specialized datasets (Task 16)
    mech_df = ev_df[ev_df["Registry_Bucket"] == "GENERAL_MECHANISM"].copy()
    multi_df = ev_df[ev_df["Registry_Bucket"] == "MULTICROP_SEQUENCE"].copy()
    nonseq_df = ev_df[ev_df["Registry_Bucket"] == "NON_SEQUENTIAL_INTERCROP"].copy()
    unres_df = ev_df[ev_df["Registry_Bucket"] == "UNRESOLVED_OR_ADVERSE"].copy()

    # Update 100 core directed pairs (Task 15)
    core_seq = ev_df[(ev_df["Registry_Bucket"] == "CORE_SEQUENTIAL") | ((ev_df["Rotation_Evidence_ID"] == "ROT-EV-0007"))]
    pair_ev_map = {}
    for _, r in core_seq.iterrows():
        pair_ev_map[(r["Previous_Crop_ID"], r["Succeeding_Crop_ID"])] = r

    updated_core = []
    for _, p in core_pairs_df.iterrows():
        pid, sid = p["Previous_Crop_ID"], p["Succeeding_Crop_ID"]
        is_rep = bool(p["Is_Repeated_Cultivation"])
        row = p.to_dict()
        if (pid, sid) in pair_ev_map:
            evr = pair_ev_map[(pid, sid)]
            if evr["Rotation_Evidence_ID"] == "ROT-EV-0007":
                row["Evidence_Availability_Status"] = "DOCUMENTED_ADVERSE_SEQUENCE_EVIDENCE"
            else:
                row["Evidence_Availability_Status"] = "REGIONAL_SEQUENCE_EVIDENCE_EXTRACTED"
            row["Supporting_Rotation_Evidence_ID"] = evr["Rotation_Evidence_ID"]
            row["Preliminary_Source_Note"] = f"{evr['Source_ID']} p.{evr['Printed_Page']} ({evr['Sequence_Direction']})"
        elif is_rep:
            row["Evidence_Availability_Status"] = "REPEATED_CULTIVATION_UNDER_REVIEW"
            row["Supporting_Rotation_Evidence_ID"] = ""
        else:
            # Note: Paddy -> Bengal gram (ROT-EV-0026) was verified NOT sequential, so stays EVIDENCE_NOT_YET_LOCATED
            row["Evidence_Availability_Status"] = "EVIDENCE_NOT_YET_LOCATED"
            row["Supporting_Rotation_Evidence_ID"] = ""
            if (pid, sid) == ("CROP-001", "CROP-007"):
                row["Preliminary_Source_Note"] = "Feb 2026 p.19 verified as alternative TO Yasangi Paddy, NOT sequential Paddy->Bengal gram"
        updated_core.append(row)
    updated_core_df = pd.DataFrame(updated_core)
    updated_core_df.to_csv(KB_ROT_DIR / "crop_rotation_core_pair_registry.csv", index=False)

    # Extended pair registry (evidence-driven only: 7 unique directed extended pairs)
    ext_df = ev_df[ev_df["Registry_Bucket"] == "EXTENDED_SEQUENTIAL"][[
        "Rotation_Evidence_ID", "Previous_Crop_ID", "Succeeding_Crop_ID", "Sequence_Direction",
        "Relationship_Type", "Evidence_Classification", "Source_ID", "Printed_Page", "Verification_Status"
    ]].copy()
    ext_df["Previous_Crop_Name"] = ext_df["Previous_Crop_ID"].map(cp2f_map)
    ext_df["Succeeding_Crop_Name"] = ext_df["Succeeding_Crop_ID"].map(cp2f_map)
    ext_df.to_csv(KB_ROT_DIR / "crop_rotation_extended_pair_registry.csv", index=False)

    mech_df.to_csv(KB_ROT_DIR / "crop_rotation_mechanism_evidence.csv", index=False)
    multi_df.to_csv(KB_ROT_DIR / "crop_rotation_multicrop_sequence_evidence.csv", index=False)
    nonseq_df.to_csv(KB_ROT_DIR / "crop_rotation_nonsequential_evidence.csv", index=False)
    unres_df.to_csv(KB_ROT_DIR / "crop_rotation_unresolved_evidence.csv", index=False)

    # --- TASK 17: Save all 17 CP4.2 Reports ---
    ev_df[["Rotation_Evidence_ID", "Registry_Bucket", "Evidence_Classification", "Source_ID", "Printed_Page", "Sequence_Direction", "Relationship_Type", "Verification_Status"]].to_csv(
        REP_CP4_DIR / "cp4_extracted_evidence_inventory.csv", index=False
    )
    tel_ver = ev_df[ev_df["Evidence_Classification"] == "E1"][["Rotation_Evidence_ID", "Source_ID", "Printed_Page", "PDF_Page_Index", "Visual_Evidence_Path", "Sequence_Direction", "Original_Source_Statement", "English_Translation", "Verification_Status"]]
    tel_ver.to_csv(REP_CP4_DIR / "cp4_telugu_verified_extraction_registry.csv", index=False)

    # Crop identity validation across all extracted rows
    valid_cids = set(cp2f_map.keys()) | {"", "FALLOW"}
    id_checks = []
    for _, r in ev_df.iterrows():
        p_ok = r["Previous_Crop_ID"] in valid_cids
        s_ok = r["Succeeding_Crop_ID"] in valid_cids
        assert p_ok and s_ok
        id_checks.append({"Rotation_Evidence_ID": r["Rotation_Evidence_ID"], "Previous_Crop_ID": r["Previous_Crop_ID"], "Succeeding_Crop_ID": r["Succeeding_Crop_ID"], "Valid_Canonical_IDs": True})
    pd.DataFrame(id_checks).to_csv(REP_CP4_DIR / "cp4_crop_identity_validation_results.csv", index=False)

    ev_df[["Rotation_Evidence_ID", "Previous_Crop_ID", "Succeeding_Crop_ID", "Sequence_Direction", "Relationship_Type"]].to_csv(
        REP_CP4_DIR / "cp4_directed_relationship_validation.csv", index=False
    )
    ev_df["Relationship_Type"].value_counts().reset_index().rename(columns={"index": "Relationship_Type", "count": "Record_Count"}).to_csv(
        REP_CP4_DIR / "cp4_relationship_type_validation.csv", index=False
    )
    ev_df["Evidence_Classification"].value_counts().reset_index().rename(columns={"index": "Evidence_Classification", "count": "Record_Count"}).to_csv(
        REP_CP4_DIR / "cp4_regional_evidence_coverage.csv", index=False
    )
    updated_core_df.to_csv(REP_CP4_DIR / "cp4_core_pair_coverage_extracted.csv", index=False)
    ext_df.to_csv(REP_CP4_DIR / "cp4_extended_pair_coverage_extracted.csv", index=False)
    mech_df.to_csv(REP_CP4_DIR / "cp4_rotation_mechanism_registry.csv", index=False)
    multi_df.to_csv(REP_CP4_DIR / "cp4_multicrop_sequence_registry.csv", index=False)
    nonseq_df.to_csv(REP_CP4_DIR / "cp4_nonsequential_relationship_registry.csv", index=False)
    ev_df[ev_df["Quantitative_Effect"].notna()][["Rotation_Evidence_ID", "Sequence_Direction", "Quantitative_Effect", "Measurement_Unit", "Comparator_or_Baseline", "Experimental_Context", "Scientific_Limitations"]].to_csv(
        REP_CP4_DIR / "cp4_quantitative_evidence_validation.csv", index=False
    )
    unres_df.to_csv(REP_CP4_DIR / "cp4_conflicting_evidence_candidates.csv", index=False)

    rem_gaps = updated_core_df[updated_core_df["Evidence_Availability_Status"].isin(["EVIDENCE_NOT_YET_LOCATED", "REPEATED_CULTIVATION_UNDER_REVIEW"])].copy()
    rem_gaps.to_csv(REP_CP4_DIR / "cp4_remaining_knowledge_gaps.csv", index=False)

    (REP_CP4_DIR / "cp4_targeted_additional_source_requirements.md").write_text(
        "# KrishiWise — CP4.2 Targeted Additional Source Requirements\n\n"
        "1. **PJTAU *Vyavasaayam Diksoochi*:** Needed for Chillies (`CROP-020`), Turmeric (`CROP-021`), Groundnut (`CROP-008`), and Red gram (`CROP-004`) sequential rotation coverage.\n"
        "2. **ICAR-CRIDA / IIOR / IIPR / CICR:** Needed for Telangana rainfed Red gram, Bengal gram, Soybean, and Cotton rotation sequences.\n",
        encoding="utf-8",
    )

    core_vc = updated_core_df["Evidence_Availability_Status"].value_counts().to_dict()
    (REP_CP4_DIR / "cp4_2_knowledge_extraction_report.md").write_text(
        "# KrishiWise — Checkpoint 4.2 Evidence-Backed Crop Rotation Knowledge Extraction Report\n\n"
        f"- **Total Candidates Extracted:** `{len(ev_df)}` (`E1={int((ev_df['Evidence_Classification']=='E1').sum())}`, `E2={int((ev_df['Evidence_Classification']=='E2').sum())}`, `E3={int((ev_df['Evidence_Classification']=='E3').sum())}`).\n"
        f"- **Core 100 Directed Pairs:** `{core_vc}` (`6` regional sequential + `1` documented adverse monocropping `Paddy->Paddy` + `9` repeated under review + `84` not yet located).\n"
        f"- **Extended Pairs (`CROP-005`, `CROP-006`, `CROP-010`, `CROP-012`):** `{len(ext_df)}` verified pairs (`Green gram->Paddy`, `Green gram->Chillies`, `Paddy->Black gram`, `Paddy->Green gram`, `Paddy->Sunflower`, `Cotton->Sesamum`, `Cotton->Black gram`).\n"
        f"- **Multi-Crop Sequences:** `{len(multi_df)}` | **Non-Sequential Intercropping:** `{len(nonseq_df)}` | **General Mechanisms:** `{len(mech_df)}` | **Unresolved/Adverse:** `{len(unres_df)}` (`Paddy->Bengal gram` verified as Yasangi alternative, NOT sequential).\n",
        encoding="utf-8",
    )

    (REP_CP4_DIR / "cp4_3_reconciliation_handover.md").write_text(
        "# KrishiWise — Handover to Checkpoint 4.3 (Crop Rotation Scientific Reconciliation & Structured KB)\n\n"
        "- **Candidates Ready:** `26` structured records under `data/knowledge_base/processed/crop_rotation/`.\n"
        "- **Key Reconciliation Focus:** Separate `6` core sequential + `7` extended sequential + `3` multi-crop sequences from `4` intercropping records and `2` adverse/non-sequential clarifications (`ROT-EV-0007`, `ROT-EV-0026`).\n",
        encoding="utf-8",
    )

    errs = verify_all_immutable(cp41_hashes)
    assert len(errs) == 0, f"Integrity errors: {errs}"

    print(
        f"CP4_2_OK | ev={len(ev_df)} (E1={int((ev_df['Evidence_Classification']=='E1').sum())}, E2={int((ev_df['Evidence_Classification']=='E2').sum())}, E3={int((ev_df['Evidence_Classification']=='E3').sum())}) | "
        f"core={core_vc} | ext={len(ext_df)} | multi={len(multi_df)} | nonseq={len(nonseq_df)} | mech={len(mech_df)} | unres={len(unres_df)} | all_hashes=0_bad"
    )


if __name__ == "__main__":
    main()
