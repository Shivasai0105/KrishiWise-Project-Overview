"""
KrishiWise Phase 6 — Closure Task 2: Exact 109-Parameter Individual Classification
Script: 09d_rebuild_registries_and_plans.py
Version: 2.0 (Authoritative writer of all 7 parameter/feature/Phase 7 plan files)
"""
import os
import pandas as pd

import sys as _sys
_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _SCRIPTS_ROOT not in _sys.path:
    _sys.path.insert(0, _SCRIPTS_ROOT)
from config import DATASETS_ROOT as BASE
DATA = os.path.join(BASE, "data")
REPORTS = os.path.join(BASE, "reports", "phase6")
PHASE3_PARAM = os.path.join(BASE, "reports", "phase3", "parameter_mapping.csv")

df_p3 = pd.read_csv(PHASE3_PARAM, dtype=str).fillna("").drop_duplicates(subset=["Parameter_ID"])
assert len(df_p3) == 109
p3_map = df_p3.set_index("Parameter_ID")

DS_PARQUET = {
    "yield_b1_analytical": os.path.join(DATA, "analytical", "final", "yield_b1_analytical.parquet"),
    "yield_b1_conservative_lag_candidate": os.path.join(DATA, "analytical", "final", "yield_b1_conservative_lag_candidate.parquet"),
    "yield_b2_conditional_analytical": os.path.join(DATA, "splits", "conditional", "yield_b2_conditional_analytical.parquet"),
    "nss_reported_loss_analytical": os.path.join(DATA, "analytical", "final", "nss_reported_loss_analytical.parquet"),
    "nss_non_natural_loss_partitioned": os.path.join(DATA, "splits", "real", "nss_non_natural_loss_partitioned.parquet"),
    "nss_association_transactions_partitioned": os.path.join(DATA, "splits", "real", "nss_association_transactions_partitioned.parquet"),
    "nss_partial_cost_partitioned": os.path.join(DATA, "splits", "real", "nss_partial_cost_partitioned.parquet"),
    "exp_crop_rec_dedup": os.path.join(DATA, "splits", "experimental", "exp_crop_rec_dedup_train.parquet"),
    "exp_crop_rec_non_conflicting_cohort": os.path.join(DATA, "splits", "experimental", "exp_crop_rec_non_conflicting_cohort.parquet"),
    "exp_fertilizer": os.path.join(DATA, "splits", "experimental", "exp_fertilizer_train.parquet"),
    "exp_soil_nutrients": os.path.join(DATA, "splits", "experimental", "exp_soil_nutrients_train.parquet"),
    "exp_micronutrient": os.path.join(DATA, "splits", "experimental", "exp_micronutrient_train.parquet"),
}

# Exact Phase 3 Column -> Parameter_ID mapping
COL_TO_PRM = {
    "crop_norm": "PRM-015", "b16q2": "PRM-015", "crop_code_raw": "PRM-015", "b7q4_crop_code_raw": "PRM-015",
    "Crop": "PRM-015", "Name": "PRM-015", "Crop Type": "PRM-015", "label": "PRM-015",
    "season_norm": "PRM-010", "Season": "PRM-010",
    "compat_geo_key": "PRM-004", "boundary_version_id": "PRM-004", "State_District": "PRM-004",
    "yield_t_ha": "PRM-074",
    "prev_obs_yield_t_ha": "PRM-072", "prev_calendar_year_yield_t_ha": "PRM-072", "years_since_prev_obs": "PRM-072",
    "total_prior_obs_count": "PRM-072", "prior_valid_mass_yield_count": "PRM-072",
    "trailing_mean_yield_t_ha": "PRM-072", "trailing_median_yield_t_ha": "PRM-072", "trailing_std_yield_t_ha": "PRM-072",
    "trailing_cv_yield": "PRM-072", "trailing_min_yield_t_ha": "PRM-072", "trailing_max_yield_t_ha": "PRM-072",
    "hist_zero_prod_freq": "PRM-072", "min_hist_obs_satisfied_lag1": "PRM-072", "min_hist_obs_satisfied_stats": "PRM-072",
    "cons2_prev_obs_year": "PRM-072", "cons2_years_since_prev_obs": "PRM-072", "cons2_prior_valid_yield_count": "PRM-072",
    "cons2_prev_valid_yield_t_ha": "PRM-072", "cons2_trailing_mean_yield_t_ha": "PRM-072", "cons2_trailing_median_yield_t_ha": "PRM-072",
    "cons2_trailing_std_yield_t_ha": "PRM-072", "cons2_trailing_cv_yield": "PRM-072", "cons2_trailing_min_yield_t_ha": "PRM-072",
    "cons2_trailing_max_yield_t_ha": "PRM-072", "cons2_hist_zero_prod_freq": "PRM-072",
    "prev_obs_area_ha": "PRM-020", "prior_valid_area_count": "PRM-020", "hist_area_trend_pct": "PRM-020",
    "cons2_prior_valid_area_count": "PRM-020", "cons2_prev_valid_area_ha": "PRM-020", "cons2_hist_area_trend_pct": "PRM-020",
    "prev_obs_production_tonnes": "PRM-071", "cons2_prev_verified_prod_tonnes": "PRM-071",
    "prior_years_count": "PRM-044", "prior_rain_mean_mm": "PRM-044", "lag1_rainfall_mm": "PRM-044", "rainfall": "PRM-044", "Rainfall": "PRM-044",
    "prior_temp_mean_c": "PRM-048", "lag1_temp_mean_c": "PRM-048", "temperature": "PRM-048", "Temperature": "PRM-048", "Temparature": "PRM-048",
    "Humidity": "PRM-051", "Rh": "PRM-051",
    "obs_id": "PRM-001", "verified_canonical_household_id": "PRM-001", "feature_vector_id": "PRM-002", "source_row_id": "PRM-001",
    "crop_paid_out_rs": "PRM-094", "crop_imputed_rs": "PRM-094", "n_crop_expense_rows": "PRM-094", "n_paid_out_observed": "PRM-094", "n_imputed_observed": "PRM-094",
    "any_advice_accessed": "PRM-107", "any_advice_adopted": "PRM-107", "advice_accessed_conditional": "PRM-107", "advice_adopted_conditional": "PRM-107",
    "reported_loss_binary": "PRM-075", "reported_loss_cause": "PRM-076", "reported_loss_group": "PRM-076", "confirmed_human_error": "PRM-080",
    "N": "PRM-031", "Nitrogen": "PRM-031", "P": "PRM-032", "Phosphorus": "PRM-032", "Phosphorous": "PRM-032", "K": "PRM-033", "Potassium": "PRM-033",
    "pH": "PRM-025", "ph": "PRM-025", "Category_pH": "PRM-025", "Soil Type": "PRM-021", "Soil_Type": "PRM-021",
    "Fertilizer Name": "PRM-061", "EC": "PRM-026", "S": "PRM-040", "Cu": "PRM-037", "Fe": "PRM-036", "Mn": "PRM-038", "Zn": "PRM-035", "B": "PRM-039",
    "Moisture": "PRM-054", "Light_Hours": "PRM-052", "Light_Intensity": "PRM-052", "Photoperiod": "PRM-052",
}

# Build analytical_feature_registry_final.csv & parameter_feature_crosswalk.csv
df_allow = pd.read_csv(os.path.join(REPORTS, "final_task_feature_allowlists.csv"), dtype=str).fillna("")
reg_rows, cw_rows = [], []
f_idx = 1

for _, ar in df_allow.iterrows():
    ds_id = ar["Dataset_ID"]
    df_ds = pd.read_parquet(DS_PARQUET[ds_id])
    for role, col_str in [
        ("Permitted_Predictor", ar["Permitted_Predictors"]),
        ("Conditional_Predictor", ar["Conditional_Predictors"]),
        ("Target", ar["Target"]),
        ("Grouping_Identifier", ar["Grouping_Identifiers"]),
    ]:
        if not col_str or col_str == "None":
            continue
        for raw_item in [x.strip() for x in col_str.split(",") if x.strip()]:
            for col in [y.strip() for y in raw_item.split("|") if y.strip()]:
                if col not in df_ds.columns:
                    continue
                prm = COL_TO_PRM[col]
                fid = f"FEAT-{f_idx:03d}"
                f_idx += 1
                reg_rows.append([
                    fid, col, prm, ds_id, ds_id, col, f"{role} in {ds_id}", str(df_ds[col].dtype),
                    p3_map.loc[prm, "Standardized_Unit"] or "See unit registry",
                    role, "Pre-sowing / Task-specific", "See leakage audit",
                    f"{role} for {ds_id}", "Prohibited outside allowlist",
                    DS_PARQUET[ds_id], "IMPLEMENTED_FEATURE",
                ])
                cw_rows.append([prm, p3_map.loc[prm, "Parameter_Name"], fid, f"{ds_id}.{col}", role, "DIRECT_OR_DERIVED_IMPLEMENTED", "IMPLEMENTED_FEATURE"])

impl_prms = {r[0] for r in cw_rows}
for pid, prow in p3_map.iterrows():
    if pid not in impl_prms:
        fid = f"FEAT-P3-{pid.replace('PRM-', '')}"
        std_col = prow["Standardized_Column"] or prow["Original_Column"] or prow["Parameter_Name"]
        reg_rows.append([
            fid, std_col, pid, prow["Module"], prow["Dataset_Name"] or "Phase3_Registry",
            prow["Original_Column"] or "N/A", prow["Transformation_Required"] or "Phase 3 specification",
            prow["Data_Type"] or "N/A", prow["Standardized_Unit"] or prow["Original_Unit"] or "N/A",
            prow["Availability_Status"] or "Missing", prow["Available_At"] or "N/A",
            prow["Leakage_Risk"] or "N/A", prow["Parameter_Role"] or "Requirement",
            prow["Remarks"] or "See Phase 7 gap registry", "reports/phase3/parameter_mapping.csv",
            "PRESERVED_PHASE3_REQUIREMENT",
        ])
        cw_rows.append([pid, prow["Parameter_Name"], fid, std_col, prow["Availability_Status"], "PHASE3_PRESERVED", "PRESERVED_PHASE3_REQUIREMENT"])

assert len({r[0] for r in cw_rows}) == 109
pd.DataFrame(reg_rows, columns=["Feature_ID", "Feature_Name", "Parameter_ID", "Module_or_Task", "Source_Dataset", "Original_Source_Column", "Transformation_or_Formula", "Data_Type", "Measurement_Unit", "Classification", "Availability_Timestamp", "Leakage_Risk", "Permitted_Use", "Prohibited_Use", "Source_Lineage_Reference", "Implementation_Status"]).to_csv(
    os.path.join(REPORTS, "analytical_feature_registry_final.csv"), index=False
)
pd.DataFrame(cw_rows, columns=["Parameter_ID", "Original_Parameter_Name", "Feature_ID", "Feature_Name", "Status_or_Classification", "Mapping_Type", "Implementation_Status"]).to_csv(
    os.path.join(REPORTS, "parameter_feature_crosswalk.csv"), index=False
)

cw_grouped = pd.DataFrame(cw_rows, columns=["Parameter_ID", "Original_Parameter_Name", "Feature_ID", "Feature_Name", "Status_or_Classification", "Mapping_Type", "Implementation_Status"])
fid_map = cw_grouped.groupby("Parameter_ID")["Feature_ID"].apply(lambda s: "|".join(s)).to_dict()

# Explicit Individual Classification for ALL 109 Parameters (Task 2)
def classify_param(pid, pname, pdesc, mod, unit):
    # Farmer-provided inference inputs
    if pid in ["PRM-005", "PRM-011", "PRM-014", "PRM-031", "PRM-032", "PRM-033", "PRM-054", "PRM-055", "PRM-056", "PRM-057", "PRM-059", "PRM-060", "PRM-064"]:
        return (
            "Farmer-provided inputs",
            f"Partial/experimental context only in Phase 6 ({fid_map.get(pid, 'None')})",
            f"Actual farm-level inference input for {pname}",
            "Category B — Farmer-Provided Inference Input",
            "Category C — Agronomic KB" if pid in ["PRM-031", "PRM-032", "PRM-033", "PRM-057"] else "None",
            f"Farmer UI / lab soil test / farm management input ({unit})",
            "Absent from historical district datasets at farm inference granularity",
            "Inference-time user input",
            "Substituting regional averages or experimental labels as farm measurements",
        )
    # Future model outputs
    if pid in ["PRM-019", "PRM-073", "PRM-081", "PRM-082", "PRM-100", "PRM-103", "PRM-104", "PRM-105", "PRM-106"]:
        return (
            "Future model outputs",
            "Blocked/schema-only in Phase 6 (profitability_calculation_schema.csv)",
            f"Trained Phase 8/9 model output for {pname}",
            "Category E — Future Model Output",
            "Category A — Upstream Data Verification" if pid in ["PRM-100", "PRM-104", "PRM-105"] else "Category C — Agronomic KB",
            "Validated Phase 8/9 model predictions + unit-compatible formulas",
            "Depends on upstream verified yield, price units & Cost C2/C3",
            "Phase 8/9 model output",
            "Fabricating predictions or profitability in Phase 6",
        )
    # Scientifically unsupported
    if pid in ["PRM-079", "PRM-080"]:
        return (
            "Scientifically unsupported information",
            "None (confirmed_human_error=NULL across 2,098 NSS rows)",
            f"Genuine observed counterfactual or field-audit labels for {pname}",
            "Category F — Scientifically Unsupported",
            "Category D — Bounded Sensitivity Only (PRM-079)" if pid == "PRM-079" else "None",
            "Direct farm management audit / verified extension error logs",
            "Cannot be inferred from biological/non-natural loss causes or synthetic scenarios",
            "Gap documentation only",
            "Supervised human-error target or synthetic ground-truth generation",
        )
    # Scenario-only (Residual NPK)
    if pid in ["PRM-041", "PRM-042", "PRM-043"]:
        return (
            "Scenario-only information",
            "None (post-harvest residual NPK absent)",
            "Initial farm available NPK, crop uptake/removal coefficients, bounded loss rates",
            "Category D — Justified Scenario Design",
            "Category B — Farmer Soil Input; Category C — Agronomic KB",
            "ICAR/PJTSAU nutrient uptake & mass-balance equations",
            "Must distinguish total stock vs plant-available pool; bounded scenario only",
            "Phase 7/8 nutrient-balance scenario",
            "Treating simplified balance as verified farm soil measurement",
        )
    # Knowledge-base requirements
    if pid in ["PRM-017", "PRM-018", "PRM-058", "PRM-061", "PRM-062", "PRM-063", "PRM-065", "PRM-066", "PRM-067", "PRM-108"]:
        return (
            "Knowledge-base requirements",
            "Experimental data_core / state consumption only (not approved TG guidance)",
            f"Authoritative ICAR/PJTSAU/CIBRC specification for {pname}",
            "Category C — Authoritative Agronomic KB",
            "Category B — Farmer Input",
            "PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry",
            "Generic experimental labels are NOT Telangana agronomic recommendations",
            "Phase 7 Knowledge Base",
            "Extracting unsupported pesticide doses or treating CNext as optimal",
        )
    # Conditional observed values
    if pid in ["PRM-074", "PRM-094", "PRM-107"] or (83 <= int(pid.split("-")[1]) <= 93):
        return (
            "Conditional observed values",
            f"Phase 6 conditional Parquets ({fid_map.get(pid, 'NSS Block 7/15')})",
            "Official DES/NSS unit & Cost C2/C3 reconciliation",
            "Category A — Additional Observed Data / Docs",
            "Category B — Farmer Cost Input (if needed)",
            "Official DES area/production unit docs & NSS 77th Catalog 157 manual",
            "1997-2011 yield unit conditional (2013-19 excluded); NSS partial != Cost C2/C3",
            "Conditional B1/B2 or retrospective NSS analysis",
            "Treating partial NSS costs as Cost C2/C3 or unrescaled 2013-19 yields as verified",
        )
    # Missing / Unverified Market & Loss Quantity
    if pid in ["PRM-002", "PRM-008", "PRM-016", "PRM-021", "PRM-034", "PRM-035", "PRM-036", "PRM-037", "PRM-038", "PRM-039", "PRM-040", "PRM-069", "PRM-070", "PRM-077", "PRM-078", "PRM-096", "PRM-097", "PRM-098", "PRM-099", "PRM-101", "PRM-109"]:
        return (
            "Missing information" if pid in ["PRM-077", "PRM-078"] else "Conditional observed values",
            f"Unverified/partial in Phase 6 ({fid_map.get(pid, 'Raw/Quarantined')})",
            f"Authoritative source documentation, units, or location mapping for {pname}",
            "Category A — Additional Observed Data / Docs",
            "None",
            "Telangana Agri Marketing Dept / NSS 77th manual / SHC denominator docs",
            "Semantics, units, or geographic attribution remain unverified",
            "Descriptive / blocked specs only",
            "Verified price forecasting, profit calculation, or quantitative micronutrient rec",
        )
    # Derived observed information
    if pid in ["PRM-013", "PRM-072"]:
        return (
            "Derived information",
            f"Derived in Phase 6 ({fid_map.get(pid, '')})",
            "Verified publication-lag timestamps (annual-lag assumption conditional)",
            "OBSERVED_AVAILABLE",
            "Category A — Publication Delay Audit",
            "Phase 6 B1/B2 & conservative lag Parquets",
            "Annual-lag availability unverified; 2012 missing gap preserved",
            "B1/B2 pre-sowing yield features",
            "Assuming 2-year lag proves publication timing",
        )
    # Regional context (soil, climate, SHC)
    if pid in ["PRM-006", "PRM-007", "PRM-022", "PRM-023", "PRM-024", "PRM-025", "PRM-026", "PRM-027", "PRM-028", "PRM-029", "PRM-030", "PRM-044", "PRM-045", "PRM-046", "PRM-047", "PRM-048", "PRM-049", "PRM-050", "PRM-051", "PRM-052", "PRM-053"]:
        return (
            "Regional context",
            f"Standalone context / conditional B2 ({fid_map.get(pid, 'Interim context')})",
            "Historical-to-modern spatial crosswalk (JN-002 blocked)",
            "OBSERVED_REGIONAL_CONTEXT",
            "Category A — Spatial Boundary Crosswalk",
            "Phase 6 interim soil/climate/rainfall Parquets",
            "District total N != plant-available N; B2 boundary conditional; JN-002 blocked",
            "Standalone regional context / conditional B2",
            "Forcing modern soil onto 1997-2011 crops or inferring farm soil from district averages",
        )
    # Directly available observed values (PRM-001, 003, 004, 009, 010, 012, 015, 020, 068, 071, 075, 076, 095, 102)
    return (
        "Available observed values",
        f"Implemented in Phase 6 ({fid_map.get(pid, 'Processed Parquets')})",
        "Farm-level inference input (for PRM-004/010/020 at prediction time)",
        "OBSERVED_AVAILABLE",
        "Category B — Farmer Inference Input" if pid in ["PRM-004", "PRM-010", "PRM-020"] else "None",
        "Phase 6 validated Parquets",
        "Grouping IDs (PRM-001) prohibited as features; post-2012 PRM-071 excluded",
        "Allowlisted modelling / grouping",
        "Using household/obs IDs as predictors or NSS targets prospectively",
    )

avail_final_rows, gap_final_rows = [], []
for pid, prow in p3_map.iterrows():
    pname, pdesc, mod = prow["Parameter_Name"], prow["Description"], prow["Module"]
    unit = prow["Standardized_Unit"] or prow["Original_Unit"] or "Unspecified"
    cat, existing, missing, prim, sec, ev, lim, perm, prohib = classify_param(pid, pname, pdesc, mod, unit)
    avail_final_rows.append([pid, pname, mod, cat, existing, fid_map.get(pid, "UNMAPPED"), lim])
    gap_final_rows.append([pid, pname, pdesc, cat, existing, missing, prim, sec, ev, unit, prow["Geographic_Level"] or "Telangana", mod, lim, perm, prohib])

pd.DataFrame(avail_final_rows, columns=["Parameter_ID", "Parameter_Name", "Module", "Final_Availability_Category", "Existing_Phase6_Evidence", "Mapped_Feature_IDs", "Key_Restriction"]).to_csv(
    os.path.join(REPORTS, "parameter_availability_final.csv"), index=False
)
df_gap_final = pd.DataFrame(gap_final_rows, columns=[
    "Parameter_ID", "Parameter_Name", "Original_Definition", "Current_Availability_Status",
    "Existing_Source_Information", "Missing_Information", "Primary_Resolution_Method",
    "Secondary_Resolution_Methods", "Required_Source_or_Evidence", "Required_Measurement_Unit",
    "Geographic_Applicability", "Implementation_Dependency", "Scientific_Limitation",
    "Intended_Usage", "Prohibited_Usage",
])
df_gap_final.to_csv(os.path.join(REPORTS, "phase_7_parameter_gap_registry.csv"), index=False)

with open(os.path.join(REPORTS, "phase_7_input_requirements.md"), "w", encoding="utf-8") as f:
    f.write("# KrishiWise — Phase 7 Information & Parameter Gap Requirements (Authoritative)\n\n")
    f.write("Generated directly from `phase_7_parameter_gap_registry.csv` across all `109` original `Parameter_ID`s:\n\n")
    for c, cnt in df_gap_final["Primary_Resolution_Method"].value_counts().items():
        f.write(f"- **{c}:** `{cnt}` parameters\n")
    f.write("\n## Farmer-Provided Inference Inputs (Category B Primary or Secondary)\n")
    b_prms = df_gap_final[df_gap_final["Primary_Resolution_Method"].str.contains("Category B") | df_gap_final["Secondary_Resolution_Methods"].str.contains("Category B")]
    for _, r in b_prms.iterrows():
        f.write(f"- `{r['Parameter_ID']}` ({r['Parameter_Name']}): {r['Required_Source_or_Evidence']} [{r['Required_Measurement_Unit']}]\n")

with open(os.path.join(REPORTS, "phase_7_agronomic_knowledge_plan.md"), "w", encoding="utf-8") as f:
    f.write("""# KrishiWise — Phase 7 Agronomic Knowledge Base Plan (Authoritative)

| Knowledge Domain | Required Fields | Crop & Geo Applicability | Required Units | Authoritative Evidence | Verification Method | Intended Use | Scientific Limitations |
|---|---|---|---|---|---|---|---|
| Telangana Crop Suitability | Soil pH, texture, EC, rainfall, temp min/max, drainage | Telangana major crops (Rice, Maize, Cotton, Groundnut, Red/Bengal Gram, Chillies) | pH, mm, degC, dS/m | PJTSAU Package of Practices, ICAR-NBSS&LUP | Cross-check agro-climatic zone thresholds | Rule-based suitability filtering | Regional thresholds != micro-plot precision |
| Crop Succession & Rotation | Preceding crop, succeeding crop, legume-cereal break, disease break | Telangana Kharif/Rabi rotations | categorical / seasons | PJTSAU Crop Calendar, ICAR-IIFSR | Validate against agronomic rotation constraints | Rotation constraint filter | `Test.csv` `CNext` is NOT authoritative |
| Nutrient Uptake, Removal & STCR | Crop N/P/K uptake per t yield, STCR target-yield equations, soil test classes | Telangana irrigated & rainfed crops | kg nutrient / tonne yield; kg/ha | ICAR-AICRP STCR, DAFW Soil Health Card | Unit & mass-balance consistency check | Soil-test fertilizer guidance | Experimental `data_core.csv` excluded |
| Residual Nutrient Balance | Available soil pool, applied N/P/K, crop uptake, removal, BNF, volatilization/leaching | Telangana cropping systems | kg/ha (available N, P2O5, K2O) | ICAR-IISS, PJTSAU nutrient trials | Bounded physical conservation checks | Phase 7/8 scenario calibration | District total N (`g/kg`) incompatible |
| Pest/Disease & CIBRC IPM | Target pest/disease, crop, CIBRC registered molecule, PHI, ETL, non-chemical IPM | Telangana crops | g/ha or ml/L (label), days (PHI) | CIBRC India official registry, ICAR-NCIPM | Verify active registration status in India | Safe IPM & label-compliant KB | **No pesticide doses extracted in Phase 6** |
""")

with open(os.path.join(REPORTS, "phase_7_scenario_eligibility_plan.md"), "w", encoding="utf-8") as f:
    f.write("""# KrishiWise — Phase 7 Synthetic Scenario Eligibility Plan (Authoritative)

## 1. Residual Nutrient Balance Scenario (PRM-041..043)
- **Scientific Objective:** Bound post-harvest plant-available residual N, P, K sensitivity when measured post-harvest soil tests are absent.
- **Governing Model:** `Residual_Available_Pool = Initial_Available_Pool + Fertilizer_Available_Addition + Biological_Fixation - Crop_Removal - Bounded_Losses`
- **Critical Pool Distinction:** Explicitly separates **total nutrient stock** (e.g. district total N in `g/kg`), **plant-available pools** (`kg/ha` from farmer soil test), **fertilizer additions**, **crop uptake**, **crop removal**, **biological N fixation (BNF)**, **soil transformations**, and **leaching/volatilization losses**. Incompatible pools MUST NOT be subtracted.
- **Physical Constraints & Calibration:** Non-negative residual pools, bounded by ICAR/PJTSAU crop removal coefficients; calibrated against published regional trial ranges.
- **Prohibited Interpretations:** Must NOT be presented as a validated Telangana farm nutrient prediction model or real measured soil test.

## 2. Fertilizer Response & Irrigation Sensitivity Scenarios
- **Scientific Objective:** Explore bounded yield/profit sensitivity to N/P/K and irrigation regimes under missing farm-level trial data.
- **Governing Model:** Diminishing-returns Mitscherlich / quadratic-plateau response curves (never assuming monotonic infinite yield increase with higher fertilizer/pesticide).
- **Prohibited:** Generating synthetic market prices (`combined3.csv`) or synthetic `confirmed_human_error` ground-truth labels.
""")

print(f"09d v2.0 COMPLETE! Registry={len(reg_rows)} | ParamAvail=109 | GapReg=109")
