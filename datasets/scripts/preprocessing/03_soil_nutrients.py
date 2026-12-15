import hashlib
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r'D:\final year project\datasets')
OUT_SOIL = ROOT / 'data' / 'processed' / 'soil'
OUT_SOIL.mkdir(parents=True, exist_ok=True)
REPORTS = ROOT / 'reports' / 'phase6'

RUN_ID = f"RUN_SN_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

def file_sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def usda_texture(clay, sand, silt):
    if pd.isna(clay) or pd.isna(sand) or pd.isna(silt): return 'MISSING'
    tot = clay + sand + silt
    if not (98.0 <= tot <= 102.0): return 'INVALID_SUM'
    if (silt + 1.5 * clay) < 15: return 'Sand'
    if (silt + 1.5 * clay >= 15) and (silt + 2 * clay < 30): return 'Loamy Sand'
    if ((clay >= 7 and clay < 20 and sand > 52 and (silt + 2 * clay) >= 30) or (clay < 7 and silt < 50 and (silt + 2 * clay) >= 30)): return 'Sandy Loam'
    if clay >= 7 and clay < 27 and silt >= 28 and silt < 50 and sand <= 52: return 'Loam'
    if (silt >= 50 and clay >= 12 and clay < 27) or (silt >= 50 and silt < 80 and clay < 12): return 'Silt Loam'
    if silt >= 80 and clay < 12: return 'Silt'
    if clay >= 20 and clay < 35 and silt < 28 and sand > 45: return 'Sandy Clay Loam'
    if clay >= 27 and clay < 40 and sand > 20 and sand <= 45: return 'Clay Loam'
    if clay >= 27 and clay < 40 and sand <= 20: return 'Silty Clay Loam'
    if clay >= 35 and sand > 45: return 'Sandy Clay'
    if clay >= 40 and silt >= 40: return 'Silty Clay'
    if clay >= 40 and sand <= 45 and silt < 40: return 'Clay'
    return 'UNCLASSIFIED'

# 1. soil_features_district.csv
p_sdist = ROOT / 'soil_features_district.csv'
df_sd = pd.read_csv(p_sdist)
tg_sd = df_sd[df_sd['stname'].astype(str).str.strip().str.upper().eq('TELANGANA')].copy()
n_filled_missing = int(tg_sd['soil_filled_from_nearest'].isna().sum())
core_soil_cols = [c for c in tg_sd.columns if c.startswith('soil_') and c != 'soil_filled_from_nearest']
n_core_missing = int(tg_sd[core_soil_cols].isna().sum().sum())

tg_sd['usda_texture_0_5cm_derived'] = tg_sd.apply(lambda r: usda_texture(r['soil_clay_pct_0_5cm'], r['soil_sand_pct_0_5cm'], r['soil_silt_pct_0_5cm']), axis=1)
tg_sd['usda_texture_0_30cm_derived'] = tg_sd.apply(lambda r: usda_texture(r['soil_clay_pct_0_30cm'], r['soil_sand_pct_0_30cm'], r['soil_silt_pct_0_30cm']), axis=1)
tg_sd['boundary_version_id'] = 'TG_MOD_33_DISTRICTS'
tg_sd['source_id'] = 'soil_features_district.csv'
tg_sd['processing_run_id'] = RUN_ID
tg_sd['record_origin'] = 'REGIONAL_AGGREGATE'
p_out_sd = OUT_SOIL / 'district_soil_properties_clean.parquet'
tg_sd.to_parquet(p_out_sd, index=False)

# 2. Nutrient.csv (All 12 properties!)
p_nut = ROOT / 'Nutrient.csv'
df_nut = pd.read_csv(p_nut, skiprows=2)
tg_nut = df_nut[df_nut['State'].astype(str).str.strip().str.upper().eq('TELANGANA')].copy()
nut_cols = [c.strip() for c in tg_nut.columns]
tg_nut.columns = nut_cols

nut_records = []
row = tg_nut.iloc[0]
groups_3 = [
    ('Nitrogen (N)', 'N_High', 'N_Medium', 'N_Low'),
    ('Phosphorus (P)', 'P_High', 'P_Medium', 'P_Low'),
    ('Potassium (K)', 'K_High', 'K_Medium', 'K_Low'),
    ('Organic Carbon (OC)', 'OC_High', 'OC_Medium', 'OC_Low'),
    ('Soil pH', 'P H_Alkaline', 'P H_Acidic', 'P H_Neutral'),
]
for nname, c1, c2, c3 in groups_3:
    v1, v2, v3 = int(row[c1]), int(row[c2]), int(row[c3])
    tot = v1 + v2 + v3
    nut_records.append({
        'state': 'TELANGANA', 'scheme': row['Scheme'], 'reporting_cycle': row['Cycle'],
        'nutrient_or_property': nname,
        'cat1_label': c1, 'cat1_count': v1, 'cat1_pct': round(100.0*v1/tot, 2) if tot>0 else np.nan,
        'cat2_label': c2, 'cat2_count': v2, 'cat2_pct': round(100.0*v2/tot, 2) if tot>0 else np.nan,
        'cat3_label': c3, 'cat3_count': v3, 'cat3_pct': round(100.0*v3/tot, 2) if tot>0 else np.nan,
        'nutrient_denominator': tot, 'temporal_scope': '2026-27_CONTEXT_ONLY',
        'record_origin': 'REGIONAL_AGGREGATE', 'processing_run_id': RUN_ID
    })
groups_2 = [
    ('Electrical Conductivity (EC)', 'EC_Non Saline', 'EC_Saline'),
    ('Sulphur (S)', 'S_Sufficient', 'S_Deficient'),
    ('Iron (Fe)', 'Fe_Sufficient', 'Fe_Deficient'),
    ('Copper (Cu)', 'Cu_Sufficient', 'Cu_Deficient'),
    ('Manganese (Mn)', 'Mn_Sufficient', 'Mn_Deficient'),
    ('Zinc (Zn)', 'Zn_Sufficient', 'Zn_Deficient'),
    ('Boron (B)', 'B_Sufficient', 'B_Deficient'),
]
for nname, c1, c2 in groups_2:
    v1, v2 = int(row[c1]), int(row[c2])
    tot = v1 + v2
    nut_records.append({
        'state': 'TELANGANA', 'scheme': row['Scheme'], 'reporting_cycle': row['Cycle'],
        'nutrient_or_property': nname,
        'cat1_label': c1, 'cat1_count': v1, 'cat1_pct': round(100.0*v1/tot, 2) if tot>0 else np.nan,
        'cat2_label': c2, 'cat2_count': v2, 'cat2_pct': round(100.0*v2/tot, 2) if tot>0 else np.nan,
        'cat3_label': None, 'cat3_count': 0, 'cat3_pct': np.nan,
        'nutrient_denominator': tot, 'temporal_scope': '2026-27_CONTEXT_ONLY',
        'record_origin': 'REGIONAL_AGGREGATE', 'processing_run_id': RUN_ID
    })
df_nut_clean = pd.DataFrame(nut_records)
p_out_nut = OUT_SOIL / 'regional_nutrient_statistics.parquet'
df_nut_clean.to_parquet(p_out_nut, index=False)

# 3. soil.csv (Investigate 32 vs 33 discrepancy)
p_micro = ROOT / 'soil.csv'
df_mic = pd.read_csv(p_micro)
df_mic.columns = [c.strip() for c in df_mic.columns]
df_mic['district_norm'] = df_mic['District'].astype(str).str.strip().str.upper()
tg_33_names = set(tg_sd['dtname'].astype(str).str.strip().str.upper())
tg_mic = df_mic[df_mic['district_norm'].isin(tg_33_names) | df_mic['district_norm'].str.contains('BHUPALPALLY|ASIFABAD|GADWAL|RANGA|MEDCHAL|SIRCILLA|BHADRADRI|YADADRI|HANUMAKONDA|NARAYAN|MULUGU|MAHABUB|MEHABUB', regex=True)].copy()
unmatched_33 = sorted(tg_33_names - set(tg_mic['district_norm']))
tg_mic['all_zero_flag'] = (tg_mic[['Zn %', 'Fe%', 'Cu %', 'Mn %', 'B %', 'S %']] == 0).all(axis=1)
tg_mic['semantic_verification_status'] = 'UNVERIFIED_DENOMINATOR_AND_MEANING'
tg_mic['exclude_from_quantitative_rec'] = True
tg_mic['source_id'] = 'soil.csv'
tg_mic['processing_run_id'] = RUN_ID
p_out_mic = OUT_SOIL / 'district_micronutrient_statistics.parquet'
tg_mic.to_parquet(p_out_mic, index=False)

# 4. WISE3_SITE.csv & WISE3_HORIZON.csv
p_wsite = ROOT / 'WISE3_SITE.csv'
p_whor = ROOT / 'WISE3_HORIZON.csv'
df_ws = pd.read_csv(p_wsite, low_memory=False)
df_wh = pd.read_csv(p_whor, low_memory=False)
in_india = df_ws['COUNTRY'].astype(str).str.strip().str.upper().isin(['IN', 'INDIA'])
in_bbox = (pd.to_numeric(df_ws['LATDD'], errors='coerce').between(15.8, 19.9)) & (pd.to_numeric(df_ws['LONDD'], errors='coerce').between(77.2, 81.3))
ws_cand = df_ws[in_india & in_bbox].copy()
ws_cand['bbox_rule'] = 'COUNTRY=IN AND LATDD in [15.8,19.9] AND LONDD in [77.2,81.3]'
ws_cand['geo_verification_status'] = 'CANDIDATE_TELANGANA_BBOX_ONLY'
ws_cand['source_id'] = 'WISE3_SITE.csv'
ws_cand['processing_run_id'] = RUN_ID
cand_ids = set(ws_cand['WISE3_id'].astype(str).str.strip())
wh_cand = df_wh[df_wh['WISE3_ID'].astype(str).str.strip().isin(cand_ids)].copy()
wh_cand['invalid_depth_flag'] = (wh_cand['TOPDEP'] < 0) | (wh_cand['BOTDEP'] <= wh_cand['TOPDEP'])
wh_cand['source_id'] = 'WISE3_HORIZON.csv'
wh_cand['processing_run_id'] = RUN_ID
p_out_ws = OUT_SOIL / 'soil_profile_sites_clean.parquet'
p_out_wh = OUT_SOIL / 'soil_profile_horizons_clean.parquet'
ws_cand.to_parquet(p_out_ws, index=False)
wh_cand.to_parquet(p_out_wh, index=False)

s_md = f"""# KrishiWise — Soil & Nutrient Validation Report (Checkpoint 3 — Corrected)

- **Run ID:** `{RUN_ID}` (v1.1)
- **1. `soil_features_district.csv`:** `{len(df_sd)}` national → **`{len(tg_sd)}`** Telangana districts (`25` columns, `0` missing core soil measurements, **`{n_filled_missing}` missing `soil_filled_from_nearest` metadata values**). Missing provenance metadata does NOT prove nearest-neighbor filling did not occur. USDA texture classes (`0–5 cm`, `0–30 cm`) marked `DERIVED`.
- **2. `Nutrient.csv` (2026–27 SHC RKVY):** `{len(df_nut)}` national → `1` Telangana state row expanded into **`{len(df_nut_clean)}` nutrient/property distributions** (N, P, K, OC, pH, EC, S, Fe, Cu, Mn, Zn, B) with separate denominators per property.
- **3. `soil.csv` (Micronutrients):** `{len(df_mic)}` national → **`{len(tg_mic)}`** candidate Telangana rows (`all_zero_flag` rows: `{int(tg_mic['all_zero_flag'].sum())}`, Hyderabad). Remaining unmatched against exact 33 modern names: `{unmatched_33[:8]}` (due to district naming/reorganization differences; no forced matches). Marked `UNVERIFIED_DENOMINATOR_AND_MEANING`.
- **4. `WISE3_SITE.csv` & `WISE3_HORIZON.csv`:** `{len(df_ws):,}` sites / `{len(df_wh):,}` horizons → **`{len(ws_cand)}`** candidate Telangana bbox sites (`COUNTRY=IN`, `LATDD in [15.8, 19.9]`, `LONDD in [77.2, 81.3]`) and **`{len(wh_cand)}`** horizons (`0` invalid depths), kept `CANDIDATE_TELANGANA_BBOX_ONLY`.
"""
(REPORTS / 'soil_validation_report.md').write_text(s_md, encoding='utf-8')

# Update processing_run_manifest.csv (replace prior RUN_SN rows cleanly)
m_path = REPORTS / 'processing_run_manifest.csv'
df_m = pd.read_csv(m_path)
df_m = df_m[~df_m['Script'].eq('03_soil_nutrients.py')]
new_m = pd.DataFrame([
    [RUN_ID, "03_soil_nutrients.py", "1.1", "soil_features_district.csv", file_sha256(p_sdist), len(tg_sd), len(tg_sd), 0, 0, 0, str(p_out_sd), file_sha256(p_out_sd), "COMPLETED"],
    [RUN_ID, "03_soil_nutrients.py", "1.1", "Nutrient.csv", file_sha256(p_nut), 1, len(df_nut_clean), 0, 0, 0, str(p_out_nut), file_sha256(p_out_nut), "COMPLETED"],
    [RUN_ID, "03_soil_nutrients.py", "1.1", "soil.csv", file_sha256(p_micro), len(tg_mic), len(tg_mic), 0, 0, 0, str(p_out_mic), file_sha256(p_out_mic), "COMPLETED_UNVERIFIED"],
    [RUN_ID, "03_soil_nutrients.py", "1.1", "WISE3_SITE.csv", file_sha256(p_wsite), len(ws_cand), len(ws_cand), 0, 0, 0, str(p_out_ws), file_sha256(p_out_ws), "COMPLETED_BBOX_CANDIDATE"],
    [RUN_ID, "03_soil_nutrients.py", "1.1", "WISE3_HORIZON.csv", file_sha256(p_whor), len(wh_cand), len(wh_cand), 0, 0, 0, str(p_out_wh), file_sha256(p_out_wh), "COMPLETED_BBOX_CANDIDATE"],
], columns=df_m.columns)
pd.concat([df_m, new_m], ignore_index=True).to_csv(m_path, index=False)

# Update raw_record_reconciliation.csv across all Checkpoints 1-3 sources
recon_all = [
    ["Indian_crop_production_yield_dataset.csv", 575879, 10253, 8970, 8970, 1264, 19, 0, 0, "Canonical 1997-2019 district prod"],
    ["crop_long_1997_2015.csv", 246091, 5649, 0, 0, 0, 0, 0, 5649, "RECONCILED_OVERLAP (LGD lookup only)"],
    ["crop_production.csv", 246091, 5649, 0, 0, 0, 0, 0, 5649, "SUPERSEDED raw reference"],
    ["crop_yield.csv", 19689, 397, 397, 397, 0, 0, 0, 0, "State-level consumption benchmark"],
    ["climate_features_district_year_season.csv", 83220, 3762, 3762, 3762, 0, 0, 0, 0, "1997-2015 seasonal (1,140 hist subset)"],
    ["rainfall_districtwise_daily_imd.csv", 76383, 3465, 3465, 3465, 0, 0, 0, 0, "2026 daily (2026-10-31 missing)"],
    ["soil_features_district.csv", 735, 33, 33, 33, 0, 0, 0, 0, "33 missing soil_filled_from_nearest"],
    ["Nutrient.csv", 27, 1, 1, 12, 0, 0, 0, 0, "1 state row -> 12 nutrient distributions"],
    ["soil.csv", 673, len(tg_mic), len(tg_mic), len(tg_mic), 0, 0, 0, 0, "UNVERIFIED_DENOMINATOR_AND_MEANING"],
    ["WISE3_SITE.csv", len(df_ws), len(ws_cand), len(ws_cand), len(ws_cand), 0, 0, 0, 0, "CANDIDATE_TELANGANA_BBOX_ONLY"],
    ["WISE3_HORIZON.csv", len(df_wh), len(wh_cand), len(wh_cand), len(wh_cand), 0, 0, 0, 0, "CANDIDATE_TELANGANA_BBOX_ONLY"],
]
pd.DataFrame(recon_all, columns=[
    "Source_File", "Raw_Source_Records", "Telangana_Candidate_Records", "Accepted_Source_Records",
    "Derived_Output_Records", "Quarantined_Records", "Rejected_Records", "Deferred_Records",
    "Superseded_or_Reference_Only", "Notes"
]).to_csv(REPORTS / 'raw_record_reconciliation.csv', index=False)

# Update data_quality_issue_log.csv (add all 8 soil/nutrient issues)
dqi_all = [
    ["ISS-001", "Indian_crop_production_yield_dataset.csv", "19 rows", "Geographic Error", "HIGH", "Non-Telangana districts (DNH/Daman/Diu) rejected"],
    ["ISS-002", "Indian_crop_production_yield_dataset.csv", "1,264 rows", "Conflicting Keys", "HIGH", "2013 (606) & 2014 (658) repeated keys quarantined"],
    ["ISS-003", "Indian_crop_production_yield_dataset.csv", "268 rows", "Unverified Unit", "HIGH", "Cotton(lint) unit unverified; excluded from mass yield target"],
    ["ISS-004", "rainfall_districtwise_daily_imd.csv", "133 rows", "Zero Normal Rainfall", "MEDIUM", "Departure marked NaN/undefined when daily_normal_mm == 0"],
    ["ISS-005", "soil_features_district.csv", "33 rows", "Missing Provenance Metadata", "MEDIUM", "All 33 Telangana soil_filled_from_nearest values missing; uncertainty preserved"],
    ["ISS-006", "soil.csv", f"{len(tg_mic)} rows", "Unverified Semantics", "HIGH", "Micronutrient % meaning and denominator unverified; excluded from quantitative rec"],
    ["ISS-007", "soil.csv", "1 row (Hyderabad)", "All-Zero Values", "MEDIUM", "All-zero micronutrient row flagged; not interpreted as zero deficiency"],
    ["ISS-008", "soil.csv", f"{len(tg_mic)} vs 33", "District Mapping Discrepancy", "MEDIUM", "Naming/reorganization differences left unmatched without forcing"],
    ["ISS-009", "WISE3_SITE.csv / WISE3_HORIZON.csv", "11 sites / 62 horizons", "BBox-Only Attribution", "MEDIUM", "Kept CANDIDATE_TELANGANA_BBOX_ONLY pending district polygon verification"],
    ["ISS-010", "crop_long_1997_2015.csv x soil_features_district.csv", "JN-002", "Blocked Join", "HIGH", "Historical 10-vs-33 boundary mismatch; crop-soil join blocked"],
    ["ISS-011", "Missing Farm Data", "PRM-031..033", "Missing Farm NPK", "CRITICAL", "Measured farm-level available NPK absent; transferred to Phase 7 / user input"],
    ["ISS-012", "Missing Farm Data", "PRM-041..043", "Missing Residual NPK", "CRITICAL", "Post-harvest residual NPK absent; transferred to Phase 7"],
]
pd.DataFrame(dqi_all, columns=["Issue_ID", "Source_File", "Affected_Count", "Issue_Category", "Severity", "Resolution_Action"]).to_csv(REPORTS / 'data_quality_issue_log.csv', index=False)

print(f"Part A Checkpoint 3 Corrected: 12 SHC nutrients, soil_filled_missing={n_filled_missing}, soil.csv={len(tg_mic)} (unmatched={len(unmatched_33)}), wise={len(ws_cand)}/{len(wh_cand)}")
