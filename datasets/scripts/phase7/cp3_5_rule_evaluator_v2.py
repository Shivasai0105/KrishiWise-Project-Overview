"""Deterministic, read-only Crop Suitability Knowledge Base rule evaluator v2 (CP3.5)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


EVALUATION_STATUSES = {
    "CONDITION_SUPPORTED",
    "CONDITIONAL_SUPPORT",
    "PREFERRED_CONDITION_NOT_MET",
    "DOCUMENTED_CONSTRAINT_VIOLATION",
    "MISSING_FARMER_INPUT",
    "INSUFFICIENT_EVIDENCE",
    "RULE_NOT_APPLICABLE",
    "EVIDENCE_CONFLICT",
}

CONSTRAINT_SCOPES = {
    "CROP_SUITABILITY_CONSTRAINT",
    "CULTIVATION_METHOD_CONSTRAINT",
    "AGRICULTURAL_OPERATION_CONSTRAINT",
    "MANAGEMENT_PREFERENCE",
    "CONTEXTUAL_ADVISORY",
}


@dataclass
class EvaluationResult:
    rule_id: str
    status: str
    reason_code: str
    message: str
    constraint_strength: str
    constraint_scope: str
    affected_target: str
    supporting_knowledge_ids: List[str] = field(default_factory=list)
    source_references: List[str] = field(default_factory=list)
    is_software_fixture: bool = False


def _parse_mmdd(date_str: str) -> Optional[Tuple[int, int]]:
    if not isinstance(date_str, str) or not date_str.strip():
        return None
    s = date_str.strip()
    for fmt in ("%Y-%m-%d", "%m-%d", "%d-%m-%Y"):
        try:
            dt = datetime.strptime(s, fmt)
            return (dt.month, dt.day)
        except ValueError:
            continue
    return None


def _in_mmdd_window(mmdd: Tuple[int, int], start: Tuple[int, int], end: Tuple[int, int]) -> bool:
    if start <= end:
        return start <= mmdd <= end
    return mmdd >= start or mmdd <= end


def _convert_rainfall_to_mm(value: float, unit: str) -> Optional[float]:
    u = (unit or "").strip().lower()
    if u in {"mm", "millimeter", "millimeters"}:
        return float(value)
    if u in {"cm", "centimeter", "centimeters"}:
        return float(value) * 10.0
    if u in {"in", "inch", "inches"}:
        return float(value) * 25.4
    return None


def _is_unknown(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip().lower() in {"", "unknown", "na", "n/a", "none", "null"}:
        return True
    return False


def evaluate_rule(
    rule: Dict[str, Any],
    conditions: List[Dict[str, Any]],
    farmer_inputs: Dict[str, Any],
    quarantined_ids: Optional[set] = None,
    reference_only_ids: Optional[set] = None,
    all_rules: Optional[List[Dict[str, Any]]] = None,
) -> EvaluationResult:
    """Evaluate a single structured rule deterministically with explicit constraint-scope safeguards."""
    rule_id = str(rule.get("Rule_ID", "UNKNOWN"))
    strength = str(rule.get("Constraint_Strength", "PREFERRED_CONDITION"))
    scope = str(rule.get("Constraint_Scope", "MANAGEMENT_PREFERENCE"))
    affected = str(rule.get("Affected_Target", "CROP_PLAN"))
    k_ids = [k.strip() for k in str(rule.get("Supporting_Knowledge_IDs", "")).split(";") if k.strip()]
    src_refs = [s.strip() for s in str(rule.get("Source_References", "")).split(";") if s.strip()]
    is_fixture = bool(rule.get("Is_Software_Fixture", False))

    quarantined_ids = quarantined_ids or set()
    reference_only_ids = reference_only_ids or set()

    # 1. Block quarantined, reference-only, or inactive records from executing
    if any(kid in quarantined_ids for kid in k_ids) or rule.get("Active_Status") == "QUARANTINED":
        return EvaluationResult(
            rule_id=rule_id,
            status="EVIDENCE_CONFLICT",
            reason_code="QUARANTINED_EVIDENCE_BLOCKED",
            message="Rule references quarantined conflicting evidence and cannot execute.",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    if any(kid in reference_only_ids for kid in k_ids) or rule.get("Active_Status") == "REFERENCE_ONLY":
        return EvaluationResult(
            rule_id=rule_id,
            status="RULE_NOT_APPLICABLE",
            reason_code="NON_REGIONAL_OR_METHODOLOGY_REFERENCE_ONLY",
            message="Reference-only evidence (E3/E4) is blocked from Telangana rule execution.",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    if rule.get("Active_Status") != "ACTIVE":
        return EvaluationResult(
            rule_id=rule_id,
            status="INSUFFICIENT_EVIDENCE",
            reason_code="RULE_INACTIVE",
            message="Rule is inactive or lacks verified Telangana evidence.",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    # Duplicate rule detection check if all_rules provided
    if all_rules is not None:
        sig = (
            rule.get("Canonical_Crop_ID"),
            rule.get("Dimension_ID"),
            rule.get("Season"),
            rule.get("Rule_Type"),
            rule.get("Operator"),
            str(rule.get("Numeric_Min")),
            str(rule.get("Numeric_Max")),
        )
        matches = [
            r.get("Rule_ID")
            for r in all_rules
            if (
                r.get("Canonical_Crop_ID"),
                r.get("Dimension_ID"),
                r.get("Season"),
                r.get("Rule_Type"),
                r.get("Operator"),
                str(r.get("Numeric_Min")),
                str(r.get("Numeric_Max")),
            ) == sig
        ]
        if len(matches) > 1:
            return EvaluationResult(
                rule_id=rule_id,
                status="EVIDENCE_CONFLICT",
                reason_code="DUPLICATE_RULE_DETECTED",
                message=f"Duplicate rule signature detected across {matches}.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )

    # 2. Check documented applicability before evaluating condition
    req_region = str(rule.get("Applicable_Region", "")).strip()
    in_region = farmer_inputs.get("region")
    if _is_unknown(in_region):
        return EvaluationResult(
            rule_id=rule_id,
            status="MISSING_FARMER_INPUT",
            reason_code="MISSING_OR_UNKNOWN_REGION",
            message="Region input is required before evaluating regional applicability.",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )
    if req_region and str(in_region).strip().lower() != req_region.lower():
        return EvaluationResult(
            rule_id=rule_id,
            status="RULE_NOT_APPLICABLE",
            reason_code="REGION_MISMATCH",
            message=f"Rule applies to {req_region}, not {in_region}.",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    # Crop applicability (unless shared agricultural operation)
    rule_crop = str(rule.get("Canonical_Crop_ID", "")).strip()
    in_crop = farmer_inputs.get("canonical_crop_id")
    if rule.get("Rule_Type") != "SHARED_AGRICULTURAL_OPERATION":
        if _is_unknown(in_crop):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_OR_UNKNOWN_CROP_ID",
                message="Canonical_Crop_ID input is required.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if str(in_crop).strip() != rule_crop:
            return EvaluationResult(
                rule_id=rule_id,
                status="RULE_NOT_APPLICABLE",
                reason_code="CROP_MISMATCH",
                message=f"Rule applies to {rule_crop}, not {in_crop}.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
    else:
        if _is_unknown(in_crop):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_OR_UNKNOWN_CROP_ID",
                message="Canonical_Crop_ID is required to check shared operation scope.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        allowed_crops = [c.strip() for c in str(rule.get("Applicable_Crop_IDs", "")).split(";") if c.strip()]
        if allowed_crops and str(in_crop).strip() not in allowed_crops:
            return EvaluationResult(
                rule_id=rule_id,
                status="RULE_NOT_APPLICABLE",
                reason_code="CROP_NOT_IN_SHARED_OPERATION",
                message=f"Shared operation applies only to {allowed_crops}, not {in_crop}.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )

    # Season applicability
    req_seasons = [s.strip().lower() for s in str(rule.get("Season", "")).split("/") if s.strip()]
    in_season = farmer_inputs.get("season")
    if req_seasons and "all" not in req_seasons:
        if _is_unknown(in_season):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_OR_UNKNOWN_SEASON",
                message="Agricultural season input is required.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if str(in_season).strip().lower() not in req_seasons:
            return EvaluationResult(
                rule_id=rule_id,
                status="RULE_NOT_APPLICABLE",
                reason_code="SEASON_MISMATCH",
                message=f"Rule applies to {rule.get('Season')}, not {in_season}.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )

    # Cultivation system applicability
    req_sys = [s.strip().lower() for s in str(rule.get("Cultivation_System", "")).split("/") if s.strip()]
    in_sys = farmer_inputs.get("cultivation_system")
    if req_sys and "all" not in req_sys and "general" not in req_sys:
        if _is_unknown(in_sys):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_OR_UNKNOWN_CULTIVATION_SYSTEM",
                message="Cultivation system input is required.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if str(in_sys).strip().lower() not in req_sys:
            return EvaluationResult(
                rule_id=rule_id,
                status="RULE_NOT_APPLICABLE",
                reason_code="CULTIVATION_SYSTEM_MISMATCH",
                message=f"Rule applies to {rule.get('Cultivation_System')}, not {in_sys}.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )

    # Optional variety restriction check
    req_var_scope = str(rule.get("Variety_Scope", "General")).strip()
    if req_var_scope == "Listed_Only":
        allowed_vars = {v.strip().lower() for v in str(rule.get("Variety", "")).split(",") if v.strip()}
        in_var = farmer_inputs.get("variety")
        if _is_unknown(in_var):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_VARIETY",
                message="Variety input is required for variety-restricted rule.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if str(in_var).strip().lower() not in allowed_vars:
            return EvaluationResult(
                rule_id=rule_id,
                status="RULE_NOT_APPLICABLE",
                reason_code="UNSUPPORTED_VARIETY",
                message=f"Variety '{in_var}' is outside documented varieties ({rule.get('Variety')}).",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )

    is_conditional_evidence = str(rule.get("Evidence_Eligibility", "")).startswith("CONDITIONAL")

    # 3. Evaluate rule conditions by evaluation mode
    mode = str(rule.get("Evaluation_Mode", "")).strip()

    if mode == "SOWING_RAINFALL_THRESHOLD":
        soil_class = farmer_inputs.get("soil_texture_class")
        rain_val = farmer_inputs.get("cumulative_sowing_rainfall")
        rain_unit = farmer_inputs.get("rainfall_unit")
        if _is_unknown(soil_class) or rain_val is None or _is_unknown(rain_unit):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_SOIL_RAINFALL_OR_UNIT_INPUT",
                message="soil_texture_class, cumulative_sowing_rainfall, and rainfall_unit are required.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        rain_mm = _convert_rainfall_to_mm(float(rain_val), str(rain_unit))
        if rain_mm is None:
            return EvaluationResult(
                rule_id=rule_id,
                status="EVIDENCE_CONFLICT",
                reason_code="INCOMPATIBLE_MEASUREMENT_UNIT",
                message=f"Unsupported rainfall unit '{rain_unit}'; expected mm/cm/in.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        sc = str(soil_class).strip().lower()
        threshold = 50.0 if sc == "light" else (60.0 if sc == "heavy" else None)
        if threshold is None:
            return EvaluationResult(
                rule_id=rule_id,
                status="RULE_NOT_APPLICABLE",
                reason_code="UNSUPPORTED_SOIL_CLASS",
                message=f"Expected soil_texture_class 'light' or 'heavy', got '{soil_class}'.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        # Preserve conditional restriction because accumulation period is unspecified in source
        if rain_mm >= threshold:
            return EvaluationResult(
                rule_id=rule_id,
                status="CONDITIONAL_SUPPORT",
                reason_code="SOWING_MOISTURE_THRESHOLD_MET_ACCUM_PERIOD_UNSPECIFIED",
                message=f"Cumulative sowing rainfall {rain_mm:.1f} mm >= {threshold:.1f} mm ({sc} soil); conditional as source does not specify accumulation period.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        return EvaluationResult(
            rule_id=rule_id,
            status="PREFERRED_CONDITION_NOT_MET",
            reason_code="SOWING_MOISTURE_BELOW_THRESHOLD",
            message=f"Cumulative sowing rainfall {rain_mm:.1f} mm < {threshold:.1f} mm ({sc} soil); delay sowing operation (does not reject crop suitability).",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    if mode == "SOWING_DATE_WINDOW":
        s_date = farmer_inputs.get("sowing_date")
        mmdd = _parse_mmdd(str(s_date) if s_date is not None else "")
        if mmdd is None:
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_OR_INVALID_SOWING_DATE",
                message="Valid sowing_date (YYYY-MM-DD or MM-DD) is required.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        matched_conds = []
        for c in conditions:
            branch = str(c.get("Branch_Key", "")).strip().lower()
            if branch in {"long", "medium", "short"}:
                dur = str(farmer_inputs.get("variety_duration_class", "")).strip().lower()
                if _is_unknown(dur):
                    return EvaluationResult(
                        rule_id=rule_id,
                        status="MISSING_FARMER_INPUT",
                        reason_code="MISSING_VARIETY_DURATION_CLASS",
                        message="variety_duration_class (Long/Medium/Short) is required.",
                        constraint_strength=strength,
                        constraint_scope=scope,
                        affected_target=affected,
                        supporting_knowledge_ids=k_ids,
                        source_references=src_refs,
                        is_software_fixture=is_fixture,
                    )
                if branch == dur:
                    matched_conds.append(c)
            elif branch == "rice_fallow_late":
                if farmer_inputs.get("is_rice_fallow"):
                    matched_conds.append(c)
            elif branch == "delayed_monsoon":
                if farmer_inputs.get("is_delayed_monsoon"):
                    matched_conds.append(c)
            else:
                matched_conds.append(c)

        for c in matched_conds:
            st = _parse_mmdd(str(c.get("Window_Start_MMDD", "")))
            en = _parse_mmdd(str(c.get("Window_End_MMDD", "")))
            if st and en and _in_mmdd_window(mmdd, st, en):
                return EvaluationResult(
                    rule_id=rule_id,
                    status="CONDITIONAL_SUPPORT" if is_conditional_evidence else "CONDITION_SUPPORTED",
                    reason_code="SOWING_WINDOW_MATCHED",
                    message=f"Sowing date {s_date} is within documented window ({c.get('Condition_Label')}).",
                    constraint_strength=strength,
                    constraint_scope=scope,
                    affected_target=affected,
                    supporting_knowledge_ids=k_ids,
                    source_references=src_refs,
                    is_software_fixture=is_fixture,
                )
        return EvaluationResult(
            rule_id=rule_id,
            status="PREFERRED_CONDITION_NOT_MET",
            reason_code="OUTSIDE_PREFERRED_SOWING_WINDOW",
            message=f"Sowing date {s_date} is outside preferred sowing window; does not imply crop unsuitability.",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    if mode == "AWD_SALINE_CONTRAINDICATION":
        prac = farmer_inputs.get("irrigation_practice")
        if _is_unknown(prac):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="UNKNOWN_AWD_INTENTION",
                message="Intended irrigation_practice (e.g. AWD vs Conventional) is required before evaluating AWD method constraint.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target="IRRIGATION_METHOD_AWD_ONLY",
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if str(prac).strip().upper() != "AWD":
            return EvaluationResult(
                rule_id=rule_id,
                status="RULE_NOT_APPLICABLE",
                reason_code="NON_AWD_PRACTICE_PADDY_UNAFFECTED",
                message="AWD irrigation constraint is not applicable when AWD is not intended; paddy cultivation is unaffected.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target="IRRIGATION_METHOD_AWD_ONLY",
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )

        sal = farmer_inputs.get("soil_salinity_class")
        canal = farmer_inputs.get("is_canal_ayacut")
        sal_unknown = _is_unknown(sal)
        canal_unknown = canal is None or (isinstance(canal, str) and _is_unknown(canal))

        is_saline = (not sal_unknown) and (str(sal).strip().lower() in {"saline", "alkaline", "saline/alkaline"})
        is_canal = (not canal_unknown) and bool(canal)

        # Compound OR: if either documented contraindication is True, constraint is violated for AWD method ONLY
        if is_saline or is_canal:
            return EvaluationResult(
                rule_id=rule_id,
                status="DOCUMENTED_CONSTRAINT_VIOLATION",
                reason_code="AWD_METHOD_CONTRAINDICATED_PADDY_NOT_REJECTED",
                message="Documented cultivation-method constraint violated: AWD irrigation must not be followed in saline/alkaline soils or canal/ayacut areas. Affects AWD irrigation method only; does NOT reject paddy cultivation.",
                constraint_strength=strength,
                constraint_scope="CULTIVATION_METHOD_CONSTRAINT",
                affected_target="IRRIGATION_METHOD_AWD_ONLY",
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )

        # If neither known branch is True, any missing/unknown branch prevents clearing AWD
        if sal_unknown or canal_unknown:
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_SALINITY_OR_AYACUT_INPUT",
                message="Both soil_salinity_class and is_canal_ayacut are required to clear AWD irrigation precaution.",
                constraint_strength=strength,
                constraint_scope="CULTIVATION_METHOD_CONSTRAINT",
                affected_target="IRRIGATION_METHOD_AWD_ONLY",
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )

        return EvaluationResult(
            rule_id=rule_id,
            status="CONDITION_SUPPORTED",
            reason_code="AWD_METHOD_PRECAUTION_SATISFIED",
            message="No saline/alkaline soil or canal/ayacut contraindication for AWD irrigation.",
            constraint_strength=strength,
            constraint_scope="CULTIVATION_METHOD_CONSTRAINT",
            affected_target="IRRIGATION_METHOD_AWD_ONLY",
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    if mode == "QUALITATIVE_WATER_AVAILABILITY":
        water_avail = farmer_inputs.get("irrigation_water_availability")
        if _is_unknown(water_avail):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_IRRIGATION_WATER_AVAILABILITY",
                message="irrigation_water_availability (Adequate/Scarce) is required.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if str(water_avail).strip().lower() in {"adequate", "assured", "sufficient"}:
            return EvaluationResult(
                rule_id=rule_id,
                status="CONDITION_SUPPORTED",
                reason_code="IRRIGATION_WATER_ADEQUATE",
                message="Adequate irrigation water supports Yasangi (Rabi) paddy area planning.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        return EvaluationResult(
            rule_id=rule_id,
            status="PREFERRED_CONDITION_NOT_MET",
            reason_code="IRRIGATION_WATER_SCARCE_PREFER_LOW_WATER_CROP",
            message="Water availability is scarce; management preference recommends limiting paddy area and switching excess area to low-water crops.",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    if mode == "CROP_SITE_EXCLUSION_CONTRAINDICATION":
        sal = farmer_inputs.get("soil_salinity_class")
        drn = farmer_inputs.get("soil_drainage_class")
        sal_unknown = _is_unknown(sal)
        drn_unknown = _is_unknown(drn)
        is_saline = (not sal_unknown) and (str(sal).strip().lower() in {"saline", "alkaline", "saline/alkaline"})
        is_waterlogged = (not drn_unknown) and (str(drn).strip().lower() in {"poor", "waterlogged", "stagnant", "poorly drained"})
        if is_saline or is_waterlogged:
            return EvaluationResult(
                rule_id=rule_id,
                status="DOCUMENTED_CONSTRAINT_VIOLATION",
                reason_code="SALINE_OR_WATERLOGGED_SITE_EXCLUDED",
                message="Documented crop suitability constraint violated: Jowar must not be grown in saline/alkaline or waterlogged soils.",
                constraint_strength=strength,
                constraint_scope="CROP_SUITABILITY_CONSTRAINT",
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if sal_unknown or drn_unknown:
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_SALINITY_OR_DRAINAGE_INPUT",
                message="Both soil_salinity_class and soil_drainage_class are required.",
                constraint_strength=strength,
                constraint_scope="CROP_SUITABILITY_CONSTRAINT",
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        return EvaluationResult(
            rule_id=rule_id,
            status="CONDITION_SUPPORTED",
            reason_code="SITE_SALINITY_AND_DRAINAGE_ACCEPTABLE",
            message="Soil is neither saline/alkaline nor waterlogged.",
            constraint_strength=strength,
            constraint_scope="CROP_SUITABILITY_CONSTRAINT",
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    if mode == "NUMERIC_RANGE_FIXTURE":
        val = farmer_inputs.get("numeric_value")
        unit = farmer_inputs.get("value_unit")
        if val is None or _is_unknown(unit):
            return EvaluationResult(
                rule_id=rule_id,
                status="MISSING_FARMER_INPUT",
                reason_code="MISSING_NUMERIC_OR_UNIT_INPUT",
                message="numeric_value and value_unit are required.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if str(unit).strip() != str(rule.get("Standardized_Unit", "")).strip():
            return EvaluationResult(
                rule_id=rule_id,
                status="EVIDENCE_CONFLICT",
                reason_code="INCOMPATIBLE_MEASUREMENT_UNIT",
                message=f"Expected unit {rule.get('Standardized_Unit')}, got {unit}.",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        lo = float(rule["Numeric_Min"])
        hi = float(rule["Numeric_Max"])
        v = float(val)
        if lo <= v <= hi:
            return EvaluationResult(
                rule_id=rule_id,
                status="CONDITION_SUPPORTED",
                reason_code="NUMERIC_BOUNDARY_SATISFIED",
                message=f"Value {v} {unit} within [{lo}, {hi}].",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        if strength == "MANDATORY_CONSTRAINT":
            return EvaluationResult(
                rule_id=rule_id,
                status="DOCUMENTED_CONSTRAINT_VIOLATION",
                reason_code="MANDATORY_NUMERIC_CONSTRAINT_VIOLATED",
                message=f"Value {v} {unit} violates mandatory bounds [{lo}, {hi}].",
                constraint_strength=strength,
                constraint_scope=scope,
                affected_target=affected,
                supporting_knowledge_ids=k_ids,
                source_references=src_refs,
                is_software_fixture=is_fixture,
            )
        return EvaluationResult(
            rule_id=rule_id,
            status="PREFERRED_CONDITION_NOT_MET",
            reason_code="OUTSIDE_PREFERRED_NUMERIC_RANGE",
            message=f"Value {v} {unit} outside preferred [{lo}, {hi}].",
            constraint_strength=strength,
            constraint_scope=scope,
            affected_target=affected,
            supporting_knowledge_ids=k_ids,
            source_references=src_refs,
            is_software_fixture=is_fixture,
        )

    return EvaluationResult(
        rule_id=rule_id,
        status="INSUFFICIENT_EVIDENCE",
        reason_code="UNSUPPORTED_EVALUATION_MODE",
        message=f"Unsupported evaluation mode: {mode}",
        constraint_strength=strength,
        constraint_scope=scope,
        affected_target=affected,
        supporting_knowledge_ids=k_ids,
        source_references=src_refs,
        is_software_fixture=is_fixture,
    )


def evaluate_crop_rules(
    rules: List[Dict[str, Any]],
    cond_by_rule: Dict[str, List[Dict[str, Any]]],
    farmer_inputs: Dict[str, Any],
    quarantined_ids: Optional[set] = None,
    reference_only_ids: Optional[set] = None,
) -> Dict[str, Any]:
    """Evaluate all rules for a farmer context without inventing a global suitability score."""
    results = [
        evaluate_rule(
            r,
            cond_by_rule.get(r["Rule_ID"], []),
            farmer_inputs,
            quarantined_ids=quarantined_ids,
            reference_only_ids=reference_only_ids,
            all_rules=rules,
        )
        for r in rules
    ]
    applicable = [res for res in results if res.status != "RULE_NOT_APPLICABLE"]
    crop_rejected = any(
        res.status == "DOCUMENTED_CONSTRAINT_VIOLATION"
        and res.constraint_scope == "CROP_SUITABILITY_CONSTRAINT"
        for res in applicable
    )
    method_blocked = [
        res.affected_target
        for res in applicable
        if res.status == "DOCUMENTED_CONSTRAINT_VIOLATION"
        and res.constraint_scope == "CULTIVATION_METHOD_CONSTRAINT"
    ]
    return {
        "results": results,
        "applicable_count": len(applicable),
        "crop_suitability_rejected": crop_rejected,
        "blocked_cultivation_methods": method_blocked,
    }
