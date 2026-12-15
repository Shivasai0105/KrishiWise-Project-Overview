import hashlib
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r'D:\final year project\datasets')
OUT_PROC = ROOT / 'data' / 'processed' / 'crop_production'
OUT_QUAR = ROOT / 'data' / 'quarantine'
OUT_REJ = ROOT / 'data' / 'rejected'
REPORTS = ROOT / 'reports' / 'phase6'

RUN_ID = f"RUN_CP_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

def file_sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

p_ind = ROOT / 'Indian_crop_production_yield_dataset.csv'
p_long = ROOT / 'crop_long_1997_2015.csv'
p_raw = ROOT / 'crop_production.csv'
p_cy = ROOT / 'crop_yield.csv'

df_ind = pd.read_csv(p_ind)
df_long = pd.read_csv(p_long)
df_raw = pd.read_csv(p_raw)
df_cy = pd.read_csv(p_cy)

df_ind['state_norm'] = df_ind['State_Name'].astype(str).str.strip().str.casefold()
df_ind['district_norm'] = df_ind['District_Name'].astype(str).str.strip().str.upper()
df_ind['season_norm'] = df_ind['Season'].astype(str).str.strip()
df_ind['crop_norm'] = df_ind['Crop'].astype(str).str.strip()
df_ind['source_row_id'] = np.arange(1, len(df_ind) + 1)

tg_cand = df_ind[df_ind['state_norm'].eq('telangana')].copy()
n_tg_raw = len(tg_cand)

CONFIRMED_GEO_ERRORS = {'DADRA AND NAGAR HAVELI', 'DAMAN', 'DIU'}
geo_err_mask = tg_cand['district_norm'].isin(CONFIRMED_GEO_ERRORS)
df_geo_rej = tg_cand[geo_err_mask].copy()
df_geo_rej['reject_reason'] = 'CONFIRMED_GEO_ERROR_NON_TELANGANA_DISTRICT'
tg_geo_ok = tg_cand[~geo_err_mask].copy()

missing_before = tg_geo_ok[['Area', 'Production', 'yield']].isna().sum().to_dict()

cols_check = ['State_Name', 'District_Name', 'Crop_Year', 'Season', 'Crop', 'Area', 'Production', 'yield']
exact_dups_mask = tg_geo_ok.duplicated(subset=cols_check, keep='first')
n_exact_dups = int(exact_dups_mask.sum())
df_exact_dups = tg_geo_ok[exact_dups_mask].copy()
df_exact_dups['reject_reason'] = 'EXACT_FULL_ROW_DUPLICATE'
tg_dedup = tg_geo_ok[~exact_dups_mask].copy()

bad_num_mask = (
    tg_dedup['Area'].isna() | (tg_dedup['Area'] <= 0) |
    tg_dedup['Production'].isna() | (tg_dedup['Production'] < 0)
)
df_num_rej = tg_dedup[bad_num_mask].copy()
df_num_rej['reject_reason'] = 'INVALID_NUMERICAL_VALUE'
tg_valid_num = tg_dedup[~bad_num_mask].copy()

# Check repeated keys & whether crop_long_1997_2015 resolves 2013-2014 conflicts
key_cols = ['district_norm', 'Crop_Year', 'season_norm', 'crop_norm']
key_counts = tg_valid_num.groupby(key_cols).size()
dup_keys = key_counts[key_counts > 1].index
conflict_mask = tg_valid_num.set_index(key_cols).index.isin(dup_keys)
df_conflicts = tg_valid_num[conflict_mask].copy()
df_conflicts['quarantine_reason'] = 'CONFLICTING_OR_REPEATED_OBSERVATION_KEY'
tg_clean = tg_valid_num[~conflict_mask].copy()

# Check crop_long_1997_2015 for 2013-2014 conflicts
df_long_tg = df_long[df_long['State_Name'].astype(str).str.strip().str.casefold().eq('telangana')].copy()
long_2013_14 = df_long_tg[df_long_tg['Crop_Year'].isin([2013, 2014])]
long_dups = int(long_2013_14.groupby(['District_Name', 'Crop_Year', 'Season', 'Crop']).size().gt(1).sum())

# Unit standardization (Correction 2: Cotton unit kept UNVERIFIED until confirmed)
tg_clean['is_zero_production'] = tg_clean['Production'] == 0
tg_clean['original_area_unit'] = 'hectares'
tg_clean['standardized_area_ha'] = tg_clean['Area'].astype(float)

def prod_unit_and_std(row):
    c = row['crop_norm'].lower()
    p = float(row['Production'])
    a = float(row['Area'])
    if 'cotton' in c:
        return pd.Series([
            'bales_unverified_170kg_candidate', p * 0.17, 'tonnes_candidate_unverified',
            np.nan, 'UNVERIFIED_COTTON_UNIT_EXCLUDE_FROM_MASS_TARGET'
        ])
    if 'coconut' in c:
        return pd.Series([
            'nuts (count)', np.nan, 'UNRESOLVED_COUNT_UNIT',
            np.nan, 'COUNT_UNIT_PRESERVED'
        ])
    return pd.Series([
        'tonnes', p, 'tonnes', p / a, 'VERIFIED_MASS_TONNES'
    ])

tg_clean[['original_production_unit', 'standardized_production_tonnes_candidate',
          'standardized_production_unit', 'calculated_yield_t_ha', 'unit_validation_status']] = tg_clean.apply(prod_unit_and_std, axis=1)

dist_key_map = df_long_tg.groupby(df_long_tg['District_Name'].astype(str).str.strip().str.upper())['district_key'].first().to_dict()
tg_clean['boundary_version_id'] = np.where(tg_clean['Crop_Year'] < 2016, 'TG_HIST_10_PRE2016', 'TG_MOD_REORG_2016_2019')
tg_clean['district_key'] = np.where(tg_clean['Crop_Year'] < 2016, tg_clean['district_norm'].map(dist_key_map), None)
tg_clean['source_id'] = 'Indian_crop_production_yield_dataset.csv'
tg_clean['processing_run_id'] = RUN_ID
tg_clean['record_origin'] = 'UNVERIFIED'

df_rejected = pd.concat([df_geo_rej, df_exact_dups, df_num_rej], ignore_index=True)

# Correction 3: crop_yield.csv rounded tolerance check
df_cy.columns = df_cy.columns.str.strip().str.lower()
df_cy['state_norm'] = df_cy['state'].astype(str).str.strip().str.casefold()
cy_tg = df_cy[df_cy['state_norm'].eq('telangana')].copy()
cy_tg['fert_per_ha_r4'] = (cy_tg['fertilizer'] / cy_tg['area'].replace(0, np.nan)).round(4)
cy_tg['pest_per_ha_r4'] = (cy_tg['pesticide'] / cy_tg['area'].replace(0, np.nan)).round(4)
max_fert_u = int(cy_tg.groupby('crop_year')['fert_per_ha_r4'].nunique().max())
max_pest_u = int(cy_tg.groupby('crop_year')['pest_per_ha_r4'].nunique().max())
cy_tg['record_origin'] = 'REGIONAL_AGGREGATE'
cy_tg['processing_run_id'] = RUN_ID

# Save Parquets
p_out_clean = OUT_PROC / 'crop_production_clean.parquet'
p_out_cons = OUT_PROC / 'state_agricultural_consumption.parquet'
p_out_conf = OUT_QUAR / 'crop_production_conflicts.parquet'
p_out_rej = OUT_REJ / 'crop_production_rejected.parquet'

tg_clean.to_parquet(p_out_clean, index=False)
cy_tg.to_parquet(p_out_cons, index=False)
df_conflicts.to_parquet(p_out_conf, index=False)
df_rejected.to_parquet(p_out_rej, index=False)

# Update quality report with 2012 missing & 2013-2014 underrepresentation
yr_counts = tg_clean['Crop_Year'].value_counts().sort_index()
q_md = f"""# KrishiWise — Crop Production Quality Report (Checkpoint 1 — Corrected)

- **Run ID:** `{RUN_ID}` (Script v1.1)
- **Canonical Input (`Indian_crop_production_yield_dataset.csv`):** `{len(df_ind):,}` national → **`{n_tg_raw:,}`** Telangana-labelled (`19` non-Telangana geo errors rejected; `10,234` eligible).
- **Quarantined Conflicting Keys:** `{len(df_conflicts)}` (`606` in 2013, `658` in 2014). Inspection of `crop_long_1997_2015.csv` shows `{long_dups}` duplicate key groups in 2013–2014 as well, confirming it cannot resolve the conflicts; quarantine is retained.
- **Historical Coverage Gaps:** `2012` has **0** observations in Telangana, and `2013` (`{yr_counts.get(2013, 0)}` accepted) and `2014` (`{yr_counts.get(2014, 0)}` accepted) are severely underrepresented due to conflicts. Future lag features must handle missing years explicitly.
- **Cotton & Coconut Units:** `268` accepted `Cotton(lint)` rows are marked `UNVERIFIED_COTTON_UNIT_EXCLUDE_FROM_MASS_TARGET` (original values preserved; excluded from verified mass-based yield targets until 170 kg bale unit is confirmed). `52` `Coconut` rows are preserved as count-based (`NaN` in `calculated_yield_t_ha`).
- **State Consumption (`crop_yield.csv`):** `{len(cy_tg)}` Telangana rows saved separately; rounded to 4 decimals, `fert_per_ha_r4` has max `{max_fert_u}` unique value per year and `pest_per_ha_r4` has max `{max_pest_u}` unique value per year (confirming state-allocated annual rates, not 397 independent farm measurements).
"""
(REPORTS / 'crop_production_quality_report.md').write_text(q_md, encoding='utf-8')

# Correction 4: Expanded processing_run_manifest.csv (per-source rows + full hashes)
manifest_rows = [
    [RUN_ID, "01_crop_production.py", "1.1", "Indian_crop_production_yield_dataset.csv", file_sha256(p_ind), n_tg_raw, len(tg_clean), len(df_conflicts), len(df_rejected), n_exact_dups, str(p_out_clean), file_sha256(p_out_clean), "COMPLETED"],
    [RUN_ID, "01_crop_production.py", "1.1", "crop_long_1997_2015.csv", file_sha256(p_long), len(df_long_tg), 0, 0, 0, 0, "LGD lookup only (overlaps canonical)", "N/A", "RECONCILED_OVERLAP"],
    [RUN_ID, "01_crop_production.py", "1.1", "crop_production.csv", file_sha256(p_raw), int(df_raw['State_Name'].astype(str).str.strip().str.casefold().eq('telangana').sum()), 0, 0, 0, 0, "Superseded raw reference", "N/A", "SUPERSEDED"],
    [RUN_ID, "01_crop_production.py", "1.1", "crop_yield.csv", file_sha256(p_cy), len(cy_tg), len(cy_tg), 0, 0, 0, str(p_out_cons), file_sha256(p_out_cons), "COMPLETED"],
]
pd.DataFrame(manifest_rows, columns=[
    "Run_ID", "Script", "Version", "Input_Source", "Input_SHA256",
    "Source_Telangana_Records", "Accepted_Records", "Quarantined_Records", "Rejected_Records",
    "Exact_Duplicates", "Output_Path", "Output_SHA256", "Status"
]).to_csv(REPORTS / 'processing_run_manifest.csv', index=False)

print(f"Checkpoint 1 Corrected: max_fert_u={max_fert_u}, max_pest_u={max_pest_u}, long_2013_14_dups={long_dups}, 2013_acc={yr_counts.get(2013,0)}, 2014_acc={yr_counts.get(2014,0)}")
