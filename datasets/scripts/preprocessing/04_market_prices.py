import hashlib
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r'D:\final year project\datasets')
OUT_MKT = ROOT / 'data' / 'processed' / 'market'
OUT_QUAR = ROOT / 'data' / 'quarantine'
OUT_REJ = ROOT / 'data' / 'rejected'
OUT_MKT.mkdir(parents=True, exist_ok=True)
REPORTS = ROOT / 'reports' / 'phase6'

RUN_ID = f"RUN_MK_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

def file_sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

# ============================================================================
# 1. Load combined3.csv
# ============================================================================
p_comb = ROOT / 'combined3.csv'
df = pd.read_csv(p_comb, low_memory=False)
n_raw = len(df)
orig_cols = list(df.columns)
df['source_row_id'] = np.arange(1, n_raw + 1)

# Missing values before
miss_before = df[['Arrivals', 'Minimum', 'Maximum', 'Model', 'ProgArrivals', 'Valuation', 'MarketFee']].isna().sum().to_dict()

# Parse date & key columns
df['obs_date'] = pd.to_datetime(df['DDate'], errors='coerce').dt.tz_localize(None)
key_cols = ['DDate', 'AmcCode', 'YardCode', 'CommCode', 'VarityCode']

# Repeated natural keys BEFORE exact deduplication
n_rep_keys_before = int(df.duplicated(subset=key_cols, keep=False).sum())

# Exact full-row duplicates (across all 16 original columns)
exact_dup_mask = df.duplicated(subset=orig_cols, keep='first')
n_exact_dups = int(exact_dup_mask.sum())
df_exact_dups = df[exact_dup_mask].copy()
df_exact_dups['reject_reason'] = 'EXACT_FULL_ROW_DUPLICATE'
df_dedup = df[~exact_dup_mask].copy()

# Repeated natural keys AFTER exact deduplication (conflicting values on same key)
rep_after_mask = df_dedup.duplicated(subset=key_cols, keep=False)
n_rep_keys_after = int(rep_after_mask.sum())
df_conflicts = df_dedup[rep_after_mask].copy()
df_conflicts['quarantine_reason'] = 'CONFLICTING_REPEATED_MARKET_KEY'
df_unique_keys = df_dedup[~rep_after_mask].copy()

# Candidate price quality diagnostics (on unique-key rows)
mn = pd.to_numeric(df_unique_keys['Minimum'], errors='coerce')
mx = pd.to_numeric(df_unique_keys['Maximum'], errors='coerce')
md = pd.to_numeric(df_unique_keys['Model'], errors='coerce')

m_miss = mn.isna() | mx.isna() | md.isna()
m_nonpos_min = mn <= 0
m_nonpos_max = mx <= 0
m_nonpos_mod = md <= 0
m_min_gt_max = mn > mx
m_mod_outside = (md < mn) | (md > mx)

# Union of all overlapping price consistency flags
q_union_mask = m_miss | m_nonpos_min | m_nonpos_max | m_nonpos_mod | m_min_gt_max | m_mod_outside
n_q_union = int(q_union_mask.sum())

df_quarantine = df_unique_keys[q_union_mask].copy()
df_quarantine['quarantine_reason'] = 'CANDIDATE_PRICE_CONSISTENCY_DIAGNOSTIC'

df_clean = df_unique_keys[~q_union_mask].copy()

# Commodity-specific robust outlier flag (IQR, flagged only—NOT removed)
q1 = df_clean.groupby('CommName')['Model'].transform(lambda s: s.quantile(0.25))
q3 = df_clean.groupby('CommName')['Model'].transform(lambda s: s.quantile(0.75))
iqr = q3 - q1
df_clean['is_iqr_outlier_flag'] = (df_clean['Model'] < (q1 - 1.5 * iqr)) | (df_clean['Model'] > (q3 + 1.5 * iqr))

# Preserve original Model name & unverified semantic/unit/geo status
df_clean = df_clean.rename(columns={'Model': 'model_raw'})
df_clean['price_semantics_status'] = 'UNVERIFIED_LITERAL_HEADER_MODEL'
df_clean['unit_validation_status'] = 'UNVERIFIED_PRICE_UNIT'
df_clean['geo_attribution_status'] = 'UNVERIFIED_MARKET_LOCATION'
df_clean['dataset_readiness_status'] = 'STRUCTURALLY_CLEANED_SEMANTICS_UNVERIFIED'
df_clean['processing_run_id'] = RUN_ID
df_clean['record_origin'] = 'UNVERIFIED'

# Save Market Parquets
p_out_clean = OUT_MKT / 'market_observations_clean.parquet'
p_out_conf = OUT_QUAR / 'market_price_conflicts.parquet'
p_out_quar = OUT_QUAR / 'market_observations_quarantine.parquet'
p_out_dups = OUT_REJ / 'market_exact_duplicates.parquet'

df_clean.to_parquet(p_out_clean, index=False)
df_conflicts.to_parquet(p_out_conf, index=False)
df_quarantine.to_parquet(p_out_quar, index=False)
df_exact_dups.to_parquet(p_out_dups, index=False)

# ============================================================================
# 2. Time-Series Eligibility & Verification Registries
# ============================================================================
series_rows = []
for (ac, an, yc, yn, cc, cn, vc, vn), g in df_clean.groupby(['AmcCode', 'AmcName', 'YardCode', 'YardName', 'CommCode', 'CommName', 'VarityCode', 'VarityName']):
    g_s = g.sort_values('obs_date')
    d1, d2 = g_s['obs_date'].min(), g_s['obs_date'].max()
    span_days = int((d2 - d1).days) + 1 if pd.notna(d1) and pd.notna(d2) else 0
    n_obs = len(g_s)
    elig = "SOURCE_SEMANTICS_UNVERIFIED; MEASUREMENT_UNIT_UNVERIFIED; GEOGRAPHIC_ATTRIBUTION_UNVERIFIED"
    if n_obs < 30:
        elig += "; INSUFFICIENT_HISTORY"
    series_rows.append([ac, an, yc, yn, cc, cn, vc, vn, str(d1.date()) if pd.notna(d1) else '', str(d2.date()) if pd.notna(d2) else '', n_obs, span_days, elig])

pd.DataFrame(series_rows, columns=[
    "AmcCode", "AmcName", "YardCode", "YardName", "CommCode", "CommName", "VarityCode", "VarityName",
    "First_Date", "Last_Date", "Obs_Count", "Span_Calendar_Days", "Forecasting_Eligibility_Status"
]).to_csv(REPORTS / 'market_price_series_eligibility.csv', index=False)

# Market unit & location verification CSVs
pd.DataFrame([
    ["combined3.csv", "Minimum; Maximum; Model", "UNVERIFIED (assumed Rs/quintal)", "UNVERIFIED", "Literal header 'Model' unverified"],
    ["combined3.csv", "Arrivals; ProgArrivals", "UNVERIFIED", "UNVERIFIED", "Arrival mass unit unverified"],
    ["Crop_Season_Wise_Price_Arrival_*.csv", "MSP; Kharif/Rabi Price", "Rs./Quintal", "VERIFIED_HEADER", "National/unspecified geo scope"],
], columns=["Source_File", "Columns", "Reported_Unit", "Verification_Status", "Notes"]).to_csv(REPORTS / 'market_unit_verification.csv', index=False)

loc_df = df[['AmcCode', 'AmcName', 'YardCode', 'YardName']].drop_duplicates().sort_values(['AmcCode', 'YardCode'])
loc_df['State_Attribution'] = 'CANDIDATE_TELANGANA_UNVERIFIED'
loc_df['Mapped_District'] = 'UNVERIFIED'
loc_df['Location_Status'] = 'UNRESOLVED_LOCATION'
loc_df.to_csv(REPORTS / 'market_location_verification.csv', index=False)

# ============================================================================
# 3. Seasonal Price & MSP Reports
# ============================================================================
msp_frames = []
msp_files = sorted(ROOT.glob('Crop_Season_Wise_Price_Arrival_*.csv'))
for pf in msp_files:
    tmp = pd.read_csv(pf, skiprows=2)
    tmp['source_file'] = pf.name
    tmp['geographic_scope'] = 'NATIONAL_OR_UNSPECIFIED_NOT_TELANGANA_SPECIFIC'
    tmp['msp_policy_note'] = 'Announced MSP policy benchmark, not guaranteed realized price'
    tmp['processing_run_id'] = RUN_ID
    msp_frames.append(tmp)
df_msp = pd.concat(msp_frames, ignore_index=True)
# Coerce numeric columns cleanly while keeping '-' as NaN
for col in df_msp.columns:
    if 'Price' in col or 'MSP' in col or 'Arrival' in col:
        df_msp[col] = pd.to_numeric(df_msp[col].replace('-', np.nan), errors='coerce')
p_out_msp = OUT_MKT / 'msp_and_seasonal_prices_clean.parquet'
df_msp.to_parquet(p_out_msp, index=False)

# ============================================================================
# 4. Reports & Manifest Updates
# ============================================================================
m_md = f"""# KrishiWise — Market Data Quality Report (Checkpoint 4)

- **Run ID:** `{RUN_ID}`
- **1. `combined3.csv` Baseline & Disposition:**
  - Raw records: **`{n_raw:,}`** (`16` columns, `{df['AmcCode'].nunique()}` AMCs, `{df['YardCode'].nunique()}` yards, `{df['CommName'].nunique()}` commodities, `{df['obs_date'].min().date()}` to `{df['obs_date'].max().date()}`).
  - Exact full-row duplicates removed: **`{n_exact_dups}`** (`market_exact_duplicates.parquet`).
  - Repeated natural keys (`DDate+AmcCode+YardCode+CommCode+VarityCode`): `{n_rep_keys_before}` before exact dedup → **`{n_rep_keys_after}`** conflicting rows quarantined (`market_price_conflicts.parquet`).
  - Candidate price quality diagnostics (on unique-key rows): `Model <= 0`: `{int(m_nonpos_mod.sum())}`, `Min <= 0`: `{int(m_nonpos_min.sum())}`, `Max <= 0`: `{int(m_nonpos_max.sum())}`, `Min > Max`: `{int(m_min_gt_max.sum())}`, `Model outside [Min,Max]`: `{int(m_mod_outside.sum())}`, Missing: `{int(m_miss.sum())}`.
  - **Unique affected rows (union of overlapping flags):** **`{n_q_union:,}`** quarantined (`market_observations_quarantine.parquet`).
  - **Accepted structurally cleaned records:** **`{len(df_clean):,}`** (`{int(df_clean['is_iqr_outlier_flag'].sum()):,}` commodity-IQR outlier flags retained, not removed).
  - **Missing values before:** `{miss_before}` | **After (clean):** `Arrivals={int(df_clean['Arrivals'].isna().sum())}`, `model_raw=0`.
- **2. Semantics, Units & Geography:** `model_raw` (`Model`), price/arrival units, and all `{len(loc_df)}` market-yard locations remain **UNVERIFIED**; `market_observations_clean.parquet` is explicitly labelled `STRUCTURALLY_CLEANED_SEMANTICS_UNVERIFIED` (not model-ready).
- **3. Seasonal MSP & Price Reports (`{len(msp_files)}` files, `{len(df_msp)}` rows):** Stored separately in `msp_and_seasonal_prices_clean.parquet` with `NATIONAL_OR_UNSPECIFIED_NOT_TELANGANA_SPECIFIC` scope.
"""
(REPORTS / 'market_data_quality_report.md').write_text(m_md, encoding='utf-8')

# Update processing_run_manifest.csv
m_path = REPORTS / 'processing_run_manifest.csv'
df_m = pd.read_csv(m_path)
df_m = df_m[~df_m['Script'].eq('04_market_prices.py')]
new_m = pd.DataFrame([
    [RUN_ID, "04_market_prices.py", "1.0", "combined3.csv", file_sha256(p_comb), n_raw, len(df_clean), n_rep_keys_after + n_q_union, n_exact_dups, n_exact_dups, f"{p_out_clean} | {p_out_conf} | {p_out_quar} | {p_out_dups}", f"{file_sha256(p_out_clean)} | {file_sha256(p_out_conf)} | {file_sha256(p_out_quar)} | {file_sha256(p_out_dups)}", "COMPLETED_SEMANTICS_UNVERIFIED"],
    [RUN_ID, "04_market_prices.py", "1.0", "Crop_Season_Wise_Price_Arrival_*.csv (4 files)", file_sha256(msp_files[0]), len(df_msp), len(df_msp), 0, 0, 0, str(p_out_msp), file_sha256(p_out_msp), "COMPLETED"],
], columns=df_m.columns)
pd.concat([df_m, new_m], ignore_index=True).to_csv(m_path, index=False)

# Update raw_record_reconciliation.csv & processed_dataset_registry.csv
df_rec = pd.read_csv(REPORTS / 'raw_record_reconciliation.csv')
df_rec = df_rec[~df_rec['Source_File'].isin(['combined3.csv', 'Crop_Season_Wise_Price_Arrival_*.csv'])]
new_rec = pd.DataFrame([
    ["combined3.csv", n_raw, n_raw, len(df_clean), len(df_clean), n_rep_keys_after + n_q_union, n_exact_dups, 0, 0, "Telangana inferred; semantics/units/location UNVERIFIED"],
    ["Crop_Season_Wise_Price_Arrival_*.csv", len(df_msp), 0, len(df_msp), len(df_msp), 0, 0, 0, 0, "National/unspecified scope MSP & seasonal prices"],
], columns=df_rec.columns)
pd.concat([df_rec, new_rec], ignore_index=True).to_csv(REPORTS / 'raw_record_reconciliation.csv', index=False)

df_m2 = pd.read_csv(m_path)
df_m2[df_m2['Output_SHA256'] != 'N/A'][['Run_ID', 'Input_Source', 'Accepted_Records', 'Output_Path', 'Output_SHA256', 'Status']].to_csv(REPORTS / 'processed_dataset_registry.csv', index=False)

print(f"CHECKPOINT 4 COMPLETE: raw={n_raw}, exact_dup={n_exact_dups}, rep_before={n_rep_keys_before}, rep_after={n_rep_keys_after}, q_union={n_q_union}, accepted={len(df_clean)}, msp_files={len(msp_files)}, msp_rows={len(df_msp)}, series={len(series_rows)}")
