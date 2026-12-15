"""Deterministic, read-only Crop Rotation Knowledge Base evaluator (CP4.4)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


ROTATION_EVAL_STATUSES = {
    "REGIONAL_SEQUENCE_SUPPORTED",
    "CONDITIONAL_SEQUENCE_SUPPORTED",
    "GREEN_MANURE_RELATIONSHIP_SUPPORTED",
    "CONTEXTUAL_MONOCROPPING_RISK",
    "MISSING_FARMER_INPUT",
    "APPLICABILITY_CONTEXT_UNKNOWN",
    "DOCUMENTED_CONDITION_NOT_MET",
    "RULE_NOT_APPLICABLE",
    "REFERENCE_ONLY",
    "INSUFFICIENT_ROTATION_EVIDENCE",
    "EVIDENCE_CONFLICT",
}


@dataclass
class RotationEvalResult:
    rule_id: str
    status: str
    reason_code: str
    message: str
    rejects_crop: bool = False
    supporting_evidence_ids: List[str] = field(default_factory=list)
    source_references: List[str] = field(default_factory=list)
    scientific_limitations: str = ""
    is_software_fixture: bool = False


def _is_unknown(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip().lower() in {"", "unknown", "na", "n/a", "none", "null"}:
        return True
    return False


def evaluate_rotation_query(
    farmer_inputs: Dict[str, Any],
    rules: List[Dict[str, Any]],
    conditions_by_rule: Dict[str, List[Dict[str, Any]]],
    risk_advisories: List[Dict[str, Any]],
    valid_crop_ids: set,
    core_pair_keys: set,
    extended_pair_keys: set,
    reference_only_records: Optional[List[Dict[str, Any]]] = None,
    intercropping_records: Optional[List[Dict[str, Any]]] = None,
    alternative_records: Optional[List[Dict[str, Any]]] = None,
    forced_rule: Optional[Dict[str, Any]] = None,
) -> RotationEvalResult:
    """Evaluate a directed (previous_crop_id -> succeeding_crop_id) rotation query deterministically."""
    # Optional direct fixture override (for testing invalid conditions, ref-only blocking, duplicate detection)
    if forced_rule is not None:
        return _evaluate_single_rule(
            forced_rule,
            conditions_by_rule.get(forced_rule.get("Rotation_Rule_ID", ""), []),
            farmer_inputs,
            all_rules=rules,
        )

    prev_id = farmer_inputs.get("previous_crop_id")
    succ_id = farmer_inputs.get("succeeding_crop_id")
    if _is_unknown(prev_id) or _is_unknown(succ_id):
        return RotationEvalResult(
            rule_id="NONE",
            status="MISSING_FARMER_INPUT",
            reason_code="MISSING_CROP_IDENTITY",
            message="Both previous_crop_id and succeeding_crop_id are required.",
        )
    prev_id = str(prev_id).strip()
    succ_id = str(succ_id).strip()
    if prev_id not in valid_crop_ids or succ_id not in valid_crop_ids:
        return RotationEvalResult(
            rule_id="NONE",
            status="RULE_NOT_APPLICABLE",
            reason_code="INVALID_CANONICAL_CROP_ID",
            message=f"Crop ID '{prev_id}' or '{succ_id}' is not in the authoritative canonical crop registry.",
        )

    region = farmer_inputs.get("region")
    if _is_unknown(region):
        return RotationEvalResult(
            rule_id="NONE",
            status="MISSING_FARMER_INPUT",
            reason_code="MISSING_REGION",
            message="Region input is required before evaluating Telangana rotation rules.",
        )
    if str(region).strip().lower() != "telangana":
        return RotationEvalResult(
            rule_id="NONE",
            status="RULE_NOT_APPLICABLE",
            reason_code="NON_TELANGANA_REGION",
            message=f"Telangana rotation rules do not apply to region '{region}'.",
        )

    # Check if query is attempting to execute a reference-only, intercropping, or alternative-crop record
    matching_rules = [
        r for r in rules
        if r.get("Previous_Crop_ID") == prev_id and r.get("Succeeding_Crop_ID") == succ_id
    ]
    if matching_rules:
        # Check duplicate active rules
        if len(matching_rules) > 1:
            return RotationEvalResult(
                rule_id=";".join(r["Rotation_Rule_ID"] for r in matching_rules),
                status="EVIDENCE_CONFLICT",
                reason_code="DUPLICATE_RULE_DETECTED",
                message="Duplicate rotation rules detected for the same directed crop pair.",
            )
        return _evaluate_single_rule(
            matching_rules[0],
            conditions_by_rule.get(matching_rules[0]["Rotation_Rule_ID"], []),
            farmer_inputs,
            all_rules=rules,
        )

    # Check contextual monocropping risk advisory (e.g. Paddy -> Paddy)
    for adv in risk_advisories:
        if adv.get("Previous_Crop_ID") == prev_id and adv.get("Succeeding_Crop_ID") == succ_id:
            hist = farmer_inputs.get("cultivation_history_type", "unknown")
            hist_note = (
                "Confirmed multi-year continuous monocropping risk"
                if str(hist).strip().lower() == "continuous_multi_year"
                else ("Single repeated cultivation event (monitor nutrient/input load)"
                      if str(hist).strip().lower() == "single_repeat"
                      else "Cultivation history unknown; returning conditional monocropping risk advisory")
            )
            return RotationEvalResult(
                rule_id=str(adv.get("Rotation_Advisory_ID", "ROT-ADV-0001")),
                status="CONTEXTUAL_MONOCROPPING_RISK",
                reason_code="MONOCROPPING_CONTEXTUAL_RISK_ADVISORY",
                message=f"{hist_note}: {adv.get('Documented_Risk', '')}. Does NOT reject {succ_id} cultivation.",
                rejects_crop=False,
                supporting_evidence_ids=[str(adv.get("Supporting_Rotation_Evidence_ID", ""))],
                source_references=[f"{adv.get('Source_ID')}#p{adv.get('Source_Page')}"],
                scientific_limitations="Contextual risk warning only; never rejects succeeding crop.",
            )

    # Block alternative-crop or intercropping records from sequential evaluation
    for alt in (alternative_records or []):
        if alt.get("Previous_Crop_ID") == prev_id and alt.get("Succeeding_Crop_ID") == succ_id:
            return RotationEvalResult(
                rule_id=str(alt.get("Rotation_Evidence_ID", "ALT")),
                status="RULE_NOT_APPLICABLE",
                reason_code="ALTERNATIVE_CROP_NOT_SEQUENTIAL_ROTATION",
                message="Evidence is an alternative-crop substitution advisory, blocked from sequential rotation evaluation.",
                supporting_evidence_ids=[str(alt.get("Rotation_Evidence_ID", ""))],
                source_references=[f"{alt.get('Source_ID')}#p{alt.get('Printed_Page')}"],
            )

    for ic in (intercropping_records or []):
        if {ic.get("Previous_Crop_ID"), ic.get("Succeeding_Crop_ID")} == {prev_id, succ_id}:
            return RotationEvalResult(
                rule_id=str(ic.get("Rotation_Evidence_ID", "INTERCROP")),
                status="RULE_NOT_APPLICABLE",
                reason_code="INTERCROPPING_BLOCKED_FROM_SEQUENTIAL_EVAL",
                message="Simultaneous intercropping advisory cannot be executed as sequential crop rotation.",
                supporting_evidence_ids=[str(ic.get("Rotation_Evidence_ID", ""))],
                source_references=[f"{ic.get('Source_ID')}#p{ic.get('Printed_Page')}"],
            )

    for ref in (reference_only_records or []):
        if ref.get("Previous_Crop_ID") == prev_id and ref.get("Succeeding_Crop_ID") == succ_id:
            return RotationEvalResult(
                rule_id=str(ref.get("Rotation_Evidence_ID", "REF")),
                status="REFERENCE_ONLY",
                reason_code="NON_REGIONAL_REFERENCE_BLOCKED",
                message="Non-regional (E3) evidence is reference-only and blocked from Telangana rule execution.",
                supporting_evidence_ids=[str(ref.get("Rotation_Evidence_ID", ""))],
                source_references=[f"{ref.get('Source_ID')}#p{ref.get('Printed_Page')}"],
            )

    # Distinguish core vs extended unsupported pairs
    if (prev_id, succ_id) in core_pair_keys:
        if prev_id == succ_id:
            return RotationEvalResult(
                rule_id="NONE",
                status="INSUFFICIENT_ROTATION_EVIDENCE",
                reason_code="REPEATED_CULTIVATION_WITHOUT_SPECIFIC_EVIDENCE",
                message=f"Same-crop sequence {prev_id}->{succ_id} has no crop-specific evidence located; does not reject crop.",
            )
        return RotationEvalResult(
            rule_id="NONE",
            status="INSUFFICIENT_ROTATION_EVIDENCE",
            reason_code="UNSUPPORTED_CORE_DIRECTED_PAIR",
            message=f"No sequential rotation evidence located for core pair {prev_id}->{succ_id}; does not reject crop.",
        )

    return RotationEvalResult(
        rule_id="NONE",
        status="INSUFFICIENT_ROTATION_EVIDENCE",
        reason_code="UNSUPPORTED_EXTENDED_PAIR",
        message=f"No sequential rotation evidence located for extended pair {prev_id}->{succ_id}; does not reject crop.",
    )


def _evaluate_single_rule(
    rule: Dict[str, Any],
    conditions: List[Dict[str, Any]],
    farmer_inputs: Dict[str, Any],
    all_rules: Optional[List[Dict[str, Any]]] = None,
) -> RotationEvalResult:
    rid = str(rule.get("Rotation_Rule_ID", "UNKNOWN"))
    ev_id = str(rule.get("Supporting_Rotation_Evidence_ID", ""))
    src_ref = f"{rule.get('Source_ID')}#p{rule.get('Source_Page')}"
    lim = str(rule.get("Scientific_Limitations", ""))
    is_fix = bool(rule.get("Is_Software_Fixture", False))

    if rule.get("Evidence_Eligibility") == "NON_REGIONAL_REFERENCE_ONLY" or rule.get("Active_Status") == "REFERENCE_ONLY":
        return RotationEvalResult(
            rule_id=rid, status="REFERENCE_ONLY", reason_code="NON_REGIONAL_REFERENCE_BLOCKED",
            message="Non-regional reference evidence cannot execute as a Telangana rotation rule.",
            supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
        )

    if rule.get("Active_Status") != "ACTIVE" or not conditions:
        return RotationEvalResult(
            rule_id=rid, status="INSUFFICIENT_ROTATION_EVIDENCE", reason_code="INACTIVE_OR_MISSING_RULE_CONDITION",
            message="Rule is inactive or lacks structured condition definitions.",
            supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
        )

    if all_rules is not None:
        dups = [
            r["Rotation_Rule_ID"] for r in all_rules
            if r.get("Previous_Crop_ID") == rule.get("Previous_Crop_ID")
            and r.get("Succeeding_Crop_ID") == rule.get("Succeeding_Crop_ID")
            and r.get("Relationship_Type") == rule.get("Relationship_Type")
        ]
        if len(dups) > 1:
            return RotationEvalResult(
                rule_id=rid, status="EVIDENCE_CONFLICT", reason_code="DUPLICATE_RULE_DETECTED",
                message=f"Duplicate rule detected across {dups}.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )

    eval_mode = str(rule.get("Evaluation_Mode", "")).strip()

    if eval_mode == "RICE_FALLOW_SEQUENCE":
        rf = farmer_inputs.get("rice_fallow_context")
        if _is_unknown(rf):
            return RotationEvalResult(
                rule_id=rid, status="APPLICABILITY_CONTEXT_UNKNOWN", reason_code="RICE_FALLOW_CONTEXT_UNKNOWN",
                message="Rice-fallow / residual-moisture context is unknown.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        if not bool(rf):
            return RotationEvalResult(
                rule_id=rid, status="DOCUMENTED_CONDITION_NOT_MET", reason_code="NOT_RICE_FALLOW_CONTEXT",
                message="Documented rice-fallow condition not met; does not reject crop under other irrigated plans.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        return RotationEvalResult(
            rule_id=rid, status="REGIONAL_SEQUENCE_SUPPORTED", reason_code="ELIGIBLE_RICE_FALLOW_SEQUENCE_SUPPORTED",
            message=f"Telangana rice-fallow sequence {rule.get('Previous_Crop_ID')}->{rule.get('Succeeding_Crop_ID')} supported.",
            supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
        )

    if eval_mode == "LIMITED_YASANGI_WATER":
        yw = farmer_inputs.get("yasangi_water_availability")
        if _is_unknown(yw):
            return RotationEvalResult(
                rule_id=rid, status="APPLICABILITY_CONTEXT_UNKNOWN", reason_code="YASANGI_WATER_CONTEXT_UNKNOWN",
                message="Yasangi water availability context is unknown.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        if str(yw).strip().lower() != "limited":
            return RotationEvalResult(
                rule_id=rid, status="DOCUMENTED_CONDITION_NOT_MET", reason_code="YASANGI_WATER_NOT_LIMITED",
                message="Sequence is specifically recommended when Yasangi water availability is limited.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        return RotationEvalResult(
            rule_id=rid, status="CONDITIONAL_SEQUENCE_SUPPORTED", reason_code="CONDITIONAL_WATER_SAVING_SEQUENCE_SUPPORTED",
            message=f"Conditional Telangana sequence {rule.get('Previous_Crop_ID')}->{rule.get('Succeeding_Crop_ID')} supported under limited Yasangi water.",
            supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
        )

    if eval_mode == "POST_COTTON_IRRIGATED":
        irr = farmer_inputs.get("post_cotton_irrigation_available")
        if _is_unknown(irr):
            return RotationEvalResult(
                rule_id=rid, status="APPLICABILITY_CONTEXT_UNKNOWN", reason_code="POST_COTTON_IRRIGATION_UNKNOWN",
                message="Post-cotton irrigation availability is unknown.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        if not bool(irr):
            return RotationEvalResult(
                rule_id=rid, status="DOCUMENTED_CONDITION_NOT_MET", reason_code="POST_COTTON_IRRIGATION_UNAVAILABLE",
                message="Post-cotton sequential crop requires irrigation availability.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        req_var = str(rule.get("Required_Variety", "")).strip()
        if req_var and req_var.lower() != "general":
            in_var = farmer_inputs.get("succeeding_variety")
            if _is_unknown(in_var):
                return RotationEvalResult(
                    rule_id=rid, status="APPLICABILITY_CONTEXT_UNKNOWN", reason_code="UNKNOWN_SUCCEEDING_VARIETY",
                    message=f"Succeeding variety is required because rule is restricted to {req_var}.",
                    supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
                )
            if str(in_var).strip().lower() != req_var.lower():
                return RotationEvalResult(
                    rule_id=rid, status="RULE_NOT_APPLICABLE", reason_code="VARIETY_RESTRICTION_NOT_MET",
                    message=f"Cotton->Jowar recommendation is restricted to variety {req_var}, not '{in_var}'.",
                    supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
                )
        return RotationEvalResult(
            rule_id=rid, status="CONDITIONAL_SEQUENCE_SUPPORTED", reason_code="CONDITIONAL_POST_COTTON_SEQUENCE_SUPPORTED",
            message=f"Conditional post-cotton sequence {rule.get('Previous_Crop_ID')}->{rule.get('Succeeding_Crop_ID')} supported (shred stalks in-situ).",
            supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
        )

    if eval_mode == "SOYBEAN_MEDIUM_HEAVY_SOIL":
        st = farmer_inputs.get("soil_texture_class")
        if _is_unknown(st):
            return RotationEvalResult(
                rule_id=rid, status="APPLICABILITY_CONTEXT_UNKNOWN", reason_code="SOIL_TEXTURE_UNKNOWN",
                message="Soil texture class (Medium/Heavy) is unknown.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        if str(st).strip().lower() not in {"medium", "heavy"}:
            return RotationEvalResult(
                rule_id=rid, status="DOCUMENTED_CONDITION_NOT_MET", reason_code="SOIL_NOT_MEDIUM_OR_HEAVY",
                message="Soybean->Maize recommendation specifies medium or heavy soils.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        return RotationEvalResult(
            rule_id=rid, status="CONDITIONAL_SEQUENCE_SUPPORTED", reason_code="CONDITIONAL_SOYBEAN_MAIZE_SUPPORTED",
            message="Soybean->Maize sequence supported in medium/heavy soils.",
            supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
        )

    if eval_mode == "GREEN_MANURE_INCORPORATION":
        purpose = farmer_inputs.get("previous_crop_purpose")
        incorp = farmer_inputs.get("biomass_incorporated")
        if _is_unknown(purpose):
            return RotationEvalResult(
                rule_id=rid, status="APPLICABILITY_CONTEXT_UNKNOWN", reason_code="PREVIOUS_CROP_PURPOSE_UNKNOWN",
                message="Previous crop purpose (Green_Manure vs Grain) is unknown.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        if str(purpose).strip().lower() != "green_manure":
            return RotationEvalResult(
                rule_id=rid, status="RULE_NOT_APPLICABLE", reason_code="GRAIN_PURPOSE_NOT_GREEN_MANURE",
                message="Green manure rule applies only when Green gram is grown for green manure, not commercial grain.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        if _is_unknown(incorp):
            return RotationEvalResult(
                rule_id=rid, status="APPLICABILITY_CONTEXT_UNKNOWN", reason_code="BIOMASS_INCORPORATION_UNKNOWN",
                message="Biomass incorporation status is unknown.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        if not bool(incorp):
            return RotationEvalResult(
                rule_id=rid, status="DOCUMENTED_CONDITION_NOT_MET", reason_code="BIOMASS_NOT_INCORPORATED",
                message="Green manure benefit requires in-situ biomass incorporation into soil.",
                supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
            )
        return RotationEvalResult(
            rule_id=rid, status="GREEN_MANURE_RELATIONSHIP_SUPPORTED", reason_code="GREEN_MANURE_INCORPORATION_SUPPORTED",
            message=f"Green manure sequence {rule.get('Previous_Crop_ID')}->{rule.get('Succeeding_Crop_ID')} supported (no fixed N credit or grain harvest assumed).",
            supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
        )

    return RotationEvalResult(
        rule_id=rid, status="INSUFFICIENT_ROTATION_EVIDENCE", reason_code="UNSUPPORTED_EVAL_MODE",
        message=f"Unsupported evaluation mode: {eval_mode}",
        supporting_evidence_ids=[ev_id], source_references=[src_ref], scientific_limitations=lim, is_software_fixture=is_fix,
    )


def check_cp3_cp4_interoperability(cp3_crop_rejected: bool, cp4_result: RotationEvalResult) -> Dict[str, Any]:
    """Combine CP3 suitability and CP4 rotation cleanly without overriding CP3 constraints."""
    return {
        "cp3_suitability_rejected": cp3_crop_rejected,
        "cp4_rotation_status": cp4_result.status,
        "cp4_rejects_crop": cp4_result.rejects_crop,
        "combined_crop_rejected": bool(cp3_crop_rejected),  # CP4 never overrides CP3; missing CP4 never rejects
        "interoperability_note": "CP3 mandatory crop suitability constraints take precedence; missing CP4 rotation evidence never rejects a crop.",
    }
