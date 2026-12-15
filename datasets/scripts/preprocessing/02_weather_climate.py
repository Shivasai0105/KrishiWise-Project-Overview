import hashlib
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r'D:\final year project\datasets')
OUT_CLIM = ROOT / 'data' / 'processed' / 'climate'
OUT_CLIM.mkdir(parents=True, exist_ok=True)
REPORTS = ROOT / 'reports' / 'phase6'

RUN_ID = f"RUN_WC_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

def file_sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

# 1. Historical Seasonal Climate (1997-2015)
p_clim = ROOT / 'climate_features_district_year_season.csv'
df_c = pd.read_csv(p_clim)
df_c['district_key_norm'] = df_c['district_key'].astype(str).str.strip()
tg_c = df_c[df_c['district_key_norm'].str.startswith('36_')].copy()

df_long = pd.read_csv(ROOT / 'crop_long_1997_2015.csv', usecols=['State_Name', 'district_key'])
hist_10_keys = set(df_long[df_long['State_Name'].astype(str).str.strip().str.casefold().eq('telangana')]['district_key'].astype(str).str.strip())

tg_c['key_group'] = np.where(tg_c['district_key_norm'].isin(hist_10_keys), 'TG_HIST_10_KEYS_SUBSET', 'TG_MOD_23_OTHER_KEYS')
tg_c['season_norm'] = tg_c['Season'].astype(str).str.strip()
tg_c['source_id'] = 'climate_features_district_year_season.csv'
tg_c['processing_run_id'] = RUN_ID
tg_c['record_origin'] = 'UNVERIFIED'

# A. Retrospective 19-year reference means (NOT 30-year normals; descriptive only!)
ref_19yr = tg_c.groupby(['district_key_norm', 'season_norm'], as_index=False).agg(
    retrospective_19yr_ref_mean_rainfall_mm=('rainfall_mm', 'mean'),
    retrospective_19yr_ref_mean_temp_c=('temp_mean_c', 'mean'),
    retrospective_19yr_ref_max_temp_c=('temp_max_c', 'mean'),
    n_years_retrospective=('Crop_Year', 'nunique')
)
hist_retro = tg_c.merge(ref_19yr, on=['district_key_norm', 'season_norm'], how='left')
hist_retro['retrospective_rainfall_departure_pct'] = np.where(
    hist_retro['retrospective_19yr_ref_mean_rainfall_mm'] > 0,
    ((hist_retro['rainfall_mm'] - hist_retro['retrospective_19yr_ref_mean_rainfall_mm']) / hist_retro['retrospective_19yr_ref_mean_rainfall_mm']) * 100.0,
    np.nan
)
hist_retro['retrospective_temp_anomaly_c'] = hist_retro['temp_mean_c'] - hist_retro['retrospective_19yr_ref_mean_temp_c']

# B. Prediction-safe expanding historical reference means (strictly years < Y; min_prior_years >= 3)
tg_sorted = tg_c.sort_values(['district_key_norm', 'season_norm', 'Crop_Year']).copy()
grp = tg_sorted.groupby(['district_key_norm', 'season_norm'])
tg_sorted['prior_years_count'] = grp.cumcount()
tg_sorted['prior_rain_mean_mm'] = grp['rainfall_mm'].transform(lambda s: s.shift(1).expanding(min_periods=3).mean())
tg_sorted['prior_temp_mean_c'] = grp['temp_mean_c'].transform(lambda s: s.shift(1).expanding(min_periods=3).mean())
tg_sorted['lag1_rainfall_mm'] = grp['rainfall_mm'].shift(1)
tg_sorted['lag1_temp_mean_c'] = grp['temp_mean_c'].shift(1)
# Keep early years (<3 prior years) as NaN; do NOT backfill from future years
hist_pred_safe = tg_sorted[[
    'district_key_norm', 'key_group', 'Crop_Year', 'season_norm',
    'prior_years_count', 'prior_rain_mean_mm', 'prior_temp_mean_c',
    'lag1_rainfall_mm', 'lag1_temp_mean_c', 'processing_run_id'
]].copy()

p_out_hist_clean = OUT_CLIM / 'historical_seasonal_climate_clean.parquet'
p_out_hist_retro = OUT_CLIM / 'historical_climate_indicators.parquet'
p_out_hist_safe = OUT_CLIM / 'historical_climate_indicators_prediction_safe.parquet'
tg_c.to_parquet(p_out_hist_clean, index=False)
hist_retro.to_parquet(p_out_hist_retro, index=False)
hist_pred_safe.to_parquet(p_out_hist_safe, index=False)

# 2. Recent IMD Daily Rainfall (Aug - Dec 2026)
p_imd = ROOT / 'rainfall_districtwise_daily_imd.csv'
df_i = pd.read_csv(p_imd)
tg_i = df_i[df_i['State'].astype(str).str.strip().str.casefold().eq('telangana')].copy()
tg_i['district_norm'] = tg_i['District'].astype(str).str.strip().str.upper()
tg_i['obs_date'] = pd.to_datetime(tg_i['Date'], errors='coerce')
tg_i['daily_actual_mm'] = pd.to_numeric(tg_i['Daily Actual'], errors='coerce')
tg_i['daily_normal_mm'] = pd.to_numeric(tg_i['Daily Normal'], errors='coerce')
tg_i['calculated_departure_pct'] = np.where(
    tg_i['daily_normal_mm'] > 0,
    ((tg_i['daily_actual_mm'] - tg_i['daily_normal_mm']) / tg_i['daily_normal_mm']) * 100.0,
    np.nan
)
# IMD official rainy-day threshold: >= 2.5 mm/day; dry day < 2.5 mm/day
tg_i['is_dry_day_imd_lt_2_5mm'] = tg_i['daily_actual_mm'] < 2.5
tg_i['source_id'] = 'rainfall_districtwise_daily_imd.csv'
tg_i['processing_run_id'] = RUN_ID
tg_i['record_origin'] = 'OFFICIAL_GOVERNMENT_EXPORT'
tg_i = tg_i.sort_values(['district_norm', 'obs_date'])

d_min, d_max = tg_i['obs_date'].min(), tg_i['obs_date'].max()
expected_dates = set(pd.date_range(d_min, d_max, freq='D'))
missing_dates_all = sorted({dt.strftime('%Y-%m-%d') for dname, g in tg_i.groupby('district_norm') for dt in (expected_dates - set(g['obs_date']))})
common_missing = set.intersection(*[expected_dates - set(g['obs_date']) for _, g in tg_i.groupby('district_norm')])

risk_rows = []
for dname, g in tg_i.groupby('district_norm'):
    g = g.sort_values('obs_date').reset_index(drop=True)
    max_spell, cur_spell = 0, 0
    prev_dt = None
    for _, r in g.iterrows():
        dt = r['obs_date']
        contiguous = (prev_dt is not None) and ((dt - prev_dt).days == 1)
        if bool(r['is_dry_day_imd_lt_2_5mm']):
            cur_spell = (cur_spell + 1) if contiguous else 1
            max_spell = max(max_spell, cur_spell)
        else:
            cur_spell = 0
        prev_dt = dt
    tot_act = g['daily_actual_mm'].sum()
    tot_nrm = g['daily_normal_mm'].sum()
    dep = ((tot_act - tot_nrm) / tot_nrm * 100.0) if tot_nrm > 0 else np.nan
    risk_rows.append({
        'district_norm': dname,
        'observed_period_start': d_min.strftime('%Y-%m-%d'),
        'observed_period_end': d_max.strftime('%Y-%m-%d'),
        'expected_calendar_days': len(expected_dates),
        'observed_days': len(g),
        'temporal_completeness_pct': round(100.0 * len(g) / len(expected_dates), 2),
        'n_meteorological_dry_days_lt_2_5mm': int(g['is_dry_day_imd_lt_2_5mm'].sum()),
        'max_confirmed_consecutive_dry_days': int(max_spell),
        'observed_period_actual_rainfall_mm': round(float(tot_act), 2),
        'observed_period_normal_rainfall_mm': round(float(tot_nrm), 2),
        'observed_period_departure_pct': round(float(dep), 2) if pd.notna(dep) else np.nan,
        'spi_status': 'UNSUPPORTED_SHORT_SERIES_2026_ONLY',
        'processing_run_id': RUN_ID
    })
df_recent_risk = pd.DataFrame(risk_rows)

p_out_imd_clean = OUT_CLIM / 'recent_daily_rainfall_clean.parquet'
p_out_imd_risk = OUT_CLIM / 'recent_weather_risk_indicators.parquet'
tg_i.to_parquet(p_out_imd_clean, index=False)
df_recent_risk.to_parquet(p_out_imd_risk, index=False)

w_md = f"""# KrishiWise — Weather & Climate Data Quality Report (Checkpoint 2 — Corrected)

- **Run ID:** `{RUN_ID}` (v1.1)
- **1. Historical Seasonal Climate (`climate_features_district_year_season.csv`, 1997–2015):**
  - Telangana `36_*` rows: **`{len(tg_c):,}`** total. The `1,140` records on 10 historical district keys are a **subset** of these `3,762` records (do NOT add `1,140 + 3,762`). Technical `district_key` matching does not establish historical boundary equivalence.
  - **Leakage Separation:** Retrospective 19-year historical reference means (NOT standard 30-year climatological normals) are stored in `historical_climate_indicators.parquet` for descriptive analysis only. Prediction-safe expanding historical means (`min_prior_years >= 3`, strictly years `< Y`, leaving `1997–1999` as `NaN`) are stored in `historical_climate_indicators_prediction_safe.parquet`. Realized target-season weather is never used as a pre-sowing feature.
- **2. Recent IMD Daily Rainfall (`rainfall_districtwise_daily_imd.csv`, Aug–Dec 2026):**
  - Telangana rows: **`{len(tg_i):,}`** (`33` districts × `105` observed days out of `106` calendar days; `99.06%` completeness per district).
  - **Exact Missing Calendar Date:** `{sorted(dt.strftime('%Y-%m-%d') for dt in common_missing)}` (common to all `33` districts; all missing dates `{missing_dates_all}`). Missing dates interrupt confirmed consecutive dry-spell counts and are never filled with zero.
  - **Dry-Day Threshold:** `2.5 mm/day` per official **IMD** rainy-day definition (`>= 2.5 mm` = rainy day). Meteorological dry days are distinct from crop-specific water stress.
  - `133` days with `daily_normal_mm == 0` have undefined (`NaN`) departure. Observed-period cumulative rainfall covers `{d_min.date()}` to `{d_max.date()}` only.
"""
(REPORTS / 'weather_data_quality_report.md').write_text(w_md, encoding='utf-8')

# Update crop_production_source_reconciliation.csv & processing_run_manifest.csv with all hashes
p_cp_clean = ROOT / 'data' / 'processed' / 'crop_production' / 'crop_production_clean.parquet'
p_cp_cons = ROOT / 'data' / 'processed' / 'crop_production' / 'state_agricultural_consumption.parquet'
p_cp_conf = ROOT / 'data' / 'quarantine' / 'crop_production_conflicts.parquet'
p_cp_rej = ROOT / 'data' / 'rejected' / 'crop_production_rejected.parquet'

recon_cp = [
    ["Indian_crop_production_yield_dataset.csv", 575879, 10253, 8970, 1264, 19, 0, "SELECTED_CANONICAL_1997_2019", "Cotton unit unverified (excluded from mass yield target); 2012=0, 2013=72, 2014=26 accepted"],
    ["crop_long_1997_2015.csv", 246091, 5649, 0, 0, 0, 0, "RECONCILED_OVERLAP_LGD_LOOKUP", "Overlaps canonical 1997-2014; not counted independently"],
    ["crop_production.csv", 246091, 5649, 0, 0, 0, 0, "SUPERSEDED_RAW_REFERENCE", "Superseded raw base; not counted independently"],
    ["crop_yield.csv", 19689, 397, 397, 0, 0, 0, "STATE_CONSUMPTION_BENCHMARK", "1 unique rounded fert/pest rate per year (constant annual state-allocated rate)"],
]
pd.DataFrame(recon_cp, columns=["Source_File", "National_Rows", "Telangana_Raw_Rows", "Accepted_Rows", "Quarantined_Rows", "Rejected_Rows", "Exact_Duplicates", "Reconciliation_Decision", "Notes"]).to_csv(REPORTS / 'crop_production_source_reconciliation.csv', index=False)

manifest_all = [
    ["RUN_CP_V1_1", "01_crop_production.py", "1.1", "Indian_crop_production_yield_dataset.csv", file_sha256(ROOT/'Indian_crop_production_yield_dataset.csv'), 10253, 8970, 1264, 19, 0, f"{p_cp_clean} | {p_cp_conf} | {p_cp_rej}", f"{file_sha256(p_cp_clean)} | {file_sha256(p_cp_conf)} | {file_sha256(p_cp_rej)}", "COMPLETED"],
    ["RUN_CP_V1_1", "01_crop_production.py", "1.1", "crop_long_1997_2015.csv", file_sha256(ROOT/'crop_long_1997_2015.csv'), 5649, 0, 0, 0, 0, "LGD lookup only", "N/A", "RECONCILED_OVERLAP"],
    ["RUN_CP_V1_1", "01_crop_production.py", "1.1", "crop_production.csv", file_sha256(ROOT/'crop_production.csv'), 5649, 0, 0, 0, 0, "Superseded", "N/A", "SUPERSEDED"],
    ["RUN_CP_V1_1", "01_crop_production.py", "1.1", "crop_yield.csv", file_sha256(ROOT/'crop_yield.csv'), 397, 397, 0, 0, 0, str(p_cp_cons), file_sha256(p_cp_cons), "COMPLETED"],
    [RUN_ID, "02_weather_climate.py", "1.1", "climate_features_district_year_season.csv", file_sha256(p_clim), len(tg_c), len(tg_c), 0, 0, 0, f"{p_out_hist_clean} | {p_out_hist_retro} | {p_out_hist_safe}", f"{file_sha256(p_out_hist_clean)} | {file_sha256(p_out_hist_retro)} | {file_sha256(p_out_hist_safe)}", "COMPLETED"],
    [RUN_ID, "02_weather_climate.py", "1.1", "rainfall_districtwise_daily_imd.csv", file_sha256(p_imd), len(tg_i), len(tg_i), 0, 0, 0, f"{p_out_imd_clean} | {p_out_imd_risk}", f"{file_sha256(p_out_imd_clean)} | {file_sha256(p_out_imd_risk)}", "COMPLETED"],
]
pd.DataFrame(manifest_all, columns=["Run_ID", "Script", "Version", "Input_Source", "Input_SHA256", "Source_Telangana_Records", "Accepted_Records", "Quarantined_Records", "Rejected_Records", "Exact_Duplicates", "Output_Path", "Output_SHA256", "Status"]).to_csv(REPORTS / 'processing_run_manifest.csv', index=False)

print("Part A Corrections Applied! Exact missing IMD date(s) common to all 33 districts:", sorted(dt.strftime('%Y-%m-%d') for dt in common_missing))
