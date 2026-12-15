import hashlib
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r'D:\final year project\datasets')
NSS_DIR = ROOT / 'Data_in_CSV'
OUT_NSS = ROOT / 'data' / 'processed' / 'nss'
OUT_NSS.mkdir(parents=True, exist_ok=True)
REPORTS = ROOT / 'reports' / 'phase6'

RUN_ID = f"RUN_NSS_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

def file_sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

nss_sources = []
def load_nss_tg(fname: str, block_name: str, visit_label: str):
    p = NSS_DIR / fname
    h = file_sha256(p)
    df = pd.read_csv(p, dtype=str, low_memory=False)
    df['source_file'] = fname
    df['source_row_id'] = np.arange(1, len(df) + 1)
    df['source_sha256'] = h
    tg = df[df['State'].astype(str).str.strip().eq('36')].copy()
    nss_sources.append({
        'fname': fname, 'block': block_name, 'visit': visit_label,
        'path': p, 'sha256': h, 'nat_rows': len(df), 'tg_rows': len(tg)
    })
    return tg

# ============================================================================
# 1. Block 1: Households & Visits (Correction 3: Bidirectional verification)
# ============================================================================
b1_v1 = load_nss_tg("Visit1  Level - 01 (Block 1) -identification of sample household.csv", "Block 1", "Visit 1")
b1_v2 = load_nss_tg("Visit2  Level - 01 (Block 1) -identification of sample household.csv", "Block 1", "Visit 2")
b1 = pd.concat([b1_v1, b1_v2], ignore_index=True)

b1['original_hhid'] = b1['HHID'].astype(str).str.strip()
b1['visit_no'] = pd.to_numeric(b1['visitNo'], errors='coerce').astype('Int64')
b1['candidate_canonical_household_id'] = b1['original_hhid'].str[:-1]
b1['last_char_matches_visit'] = b1['original_hhid'].str[-1] == b1['visit_no'].astype(str)
b1['fsu_sss_hh_key'] = b1['FSU_Slno'].str.strip() + '_' + b1['SSS'].str.strip() + '_' + b1['hh_no'].str.strip().str.zfill(2)

# Bidirectional 1:1 check between candidate_canonical_household_id and fsu_sss_hh_key
cand_to_fsu = int(b1.groupby('candidate_canonical_household_id')['fsu_sss_hh_key'].nunique().max())
fsu_to_cand = int(b1.groupby('fsu_sss_hh_key')['candidate_canonical_household_id'].nunique().max())
v1_dist = b1[b1['visit_no'] == 1].set_index('candidate_canonical_household_id')['State_District'].to_dict()
v2_dist = b1[b1['visit_no'] == 2].set_index('candidate_canonical_household_id')['State_District'].to_dict()
overlap_cand = set(v1_dist.keys()) & set(v2_dist.keys())
dist_mismatches = sum(1 for c in overlap_cand if v1_dist[c] != v2_dist[c])

assert cand_to_fsu == 1 and fsu_to_cand == 1 and dist_mismatches == 0, "Bidirectional HHID verification failed!"
assert b1.duplicated(subset=['original_hhid', 'visit_no']).sum() == 0, "Duplicate (original_hhid, visit_no) in Block 1!"

b1['verified_canonical_household_id'] = np.where(
    b1['last_char_matches_visit'], b1['candidate_canonical_household_id'], pd.NA
)
b1['household_linkage_status'] = np.where(
    b1['verified_canonical_household_id'].notna(),
    'VERIFIED_BIDIRECTIONAL_FSU_SSS_HH', 'CANDIDATE_ONLY'
)
b1['processing_run_id'] = RUN_ID

hh_clean = b1.drop_duplicates(subset=['verified_canonical_household_id'])[[
    'candidate_canonical_household_id', 'verified_canonical_household_id',
    'fsu_sss_hh_key', 'State', 'District', 'State_District', 'NSS_Region',
    'household_linkage_status', 'processing_run_id'
]].copy()

# Lookup table for many-to-one propagation from Block 1
hh_lookup = b1[['original_hhid', 'visit_no', 'candidate_canonical_household_id', 'verified_canonical_household_id', 'household_linkage_status']].copy()
assert hh_lookup.duplicated(subset=['original_hhid', 'visit_no']).sum() == 0

def attach_verified_hhid(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['original_hhid'] = df['HHID'].astype(str).str.strip()
    df['visit_no'] = pd.to_numeric(df['visitNo'], errors='coerce').astype('Int64')
    assert df['original_hhid'].notna().all() and df['visit_no'].notna().all(), "Null HHID/visit_no!"
    merged = df.merge(hh_lookup, on=['original_hhid', 'visit_no'], how='left', validate='many_to_one')
    assert merged['verified_canonical_household_id'].notna().all(), "Unmatched HHID in Block 1 propagation!"
    return merged

p_hh = OUT_NSS / 'nss_households_clean.parquet'
p_hhv = OUT_NSS / 'nss_household_visits_clean.parquet'
hh_clean.to_parquet(p_hh, index=False)
b1.to_parquet(p_hhv, index=False)

# ============================================================================
# 2. Block 5: Land Holdings
# ============================================================================
b5 = pd.concat([
    load_nss_tg("Visit1  Level - 04 (Block 5) - particulars of land of the household and its operation during the period July- December 2018.csv", "Block 5", "Visit 1"),
    load_nss_tg("Visit2  Level - 04 (Block 5) - particulars of land of the household and its operation during the period July- December 2018.csv", "Block 5", "Visit 2"),
], ignore_index=True)
b5 = attach_verified_hhid(b5)
b5['is_irrigated'] = b5['b5q12'].map({'1': 1, '2': 0}).astype('Int64')
b5['processing_run_id'] = RUN_ID
p_land = OUT_NSS / 'nss_land_holdings_clean.parquet'
b5.to_parquet(p_land, index=False)

# ============================================================================
# 3. Block 6: Crop Production & Output Valuation
# ============================================================================
b6 = pd.concat([
    load_nss_tg("Visit 1 Level - 06 (Block 6) output of crops produced during the period July - December 2018.csv", "Block 6 Level 06", "Visit 1"),
    load_nss_tg("Visit 2 Level - 06 (Block 6) output of crops produced during the period July - December 2018.csv", "Block 6 Level 06", "Visit 2"),
], ignore_index=True)
b6 = attach_verified_hhid(b6)
b6['is_summary_row'] = (b6['b6q1'].str.strip() == '9') | (b6['b6q2'].str.strip() == '9999')
b6['b6q4_irrigated_area_acres'] = pd.to_numeric(b6['b6q4'], errors='coerce')
b6['b6q6_unirrigated_area_raw'] = pd.to_numeric(b6['b6q6'], errors='coerce')
b6['b6q8_total_prod_raw'] = pd.to_numeric(b6['b6q8'], errors='coerce')
b6['b6q12_num'] = pd.to_numeric(b6['b6q12'], errors='coerce')
b6['b6q13_num'] = pd.to_numeric(b6['b6q13'], errors='coerce')
b6['candidate_disposal1_rate'] = np.where(b6['b6q12_num'] > 0, b6['b6q13_num'] / b6['b6q12_num'], np.nan)
b6['area_unit_status'] = 'B6Q4_ACRES_VERIFIED_B6Q6_PENDING_CONVERSION'
b6['processing_run_id'] = RUN_ID
p_crop = OUT_NSS / 'nss_crop_production_clean.parquet'
b6.to_parquet(p_crop, index=False)

b6v = pd.concat([
    load_nss_tg("Visit 1 Level 07 (Block 6) output of crops produced during the period July - December 2018.csv", "Block 6 Level 07", "Visit 1"),
    load_nss_tg("Visit 2 Level 07 (Block 6) output of crops produced during the period July - December 2018.csv", "Block 6 Level 07", "Visit 2"),
], ignore_index=True)
b6v = attach_verified_hhid(b6v)
b6v['is_summary_row'] = (b6v['b6q1'].str.strip() == '9') | (b6v['b6q2'].str.strip() == '9999')
for col in ['b6q15', 'b6q16', 'b6q17', 'b6q18', 'b6q19', 'b6q20', 'b6q21', 'b6q22']:
    b6v[col + '_num'] = pd.to_numeric(b6v[col], errors='coerce')
b6v['valuation_rate_note'] = 'b6q18 = b6q17 / b6q16 (unit per b6q3; not automatically realized selling price)'
b6v['processing_run_id'] = RUN_ID
p_val = OUT_NSS / 'nss_output_valuation_clean.parquet'
b6v.to_parquet(p_val, index=False)

# ============================================================================
# 4. Block 7: Input Expenses (Correction 1 & 5: sum(min_count=1) + completeness)
# ============================================================================
b7 = pd.concat([
    load_nss_tg("Visit 1 Level 8 (Block 7) particulars of input and other expenses for crop production from July - December 2018.csv", "Block 7", "Visit 1"),
    load_nss_tg("Visit 2  Level 8 (Block 7) particulars of input and other expenses for crop production from July - December 2018.csv", "Block 7", "Visit 2"),
], ignore_index=True)
b7 = attach_verified_hhid(b7)
b7['b7q3_crop_srl_raw'] = b7['b7q3']
b7['b7q4_crop_code_raw'] = b7['b7q4']
b7['b7q7_paid_out_rs'] = pd.to_numeric(b7['b7q7'], errors='coerce')
b7['b7q8_imputed_rs'] = pd.to_numeric(b7['b7q8'], errors='coerce')

has_crop_key = b7['b7q3'].fillna('').str.strip().ne('') & b7['b7q4'].fillna('').str.strip().ne('')
is_cand_22 = b7['b7q1'].fillna('').str.strip().eq('22')
b7['expense_classification'] = np.where(
    has_crop_key, 'CANDIDATE_CROP_SPECIFIC',
    np.where(is_cand_22, 'CANDIDATE_SUMMARY_B7Q1_22', 'CANDIDATE_SHARED_HOUSEHOLD')
)
b7['processing_run_id'] = RUN_ID

p_exp_clean = OUT_NSS / 'nss_input_expenses_clean.parquet'
b7.to_parquet(p_exp_clean, index=False)

b7_crop_sub = b7[b7['expense_classification'] == 'CANDIDATE_CROP_SPECIFIC'].copy()
b7_crop_agg = b7_crop_sub.groupby(
    ['original_hhid', 'candidate_canonical_household_id', 'verified_canonical_household_id', 'visit_no', 'household_linkage_status', 'b7q3_crop_srl_raw', 'b7q4_crop_code_raw'],
    as_index=False
).agg(
    crop_paid_out_rs=('b7q7_paid_out_rs', lambda x: x.sum(min_count=1)),
    crop_imputed_rs=('b7q8_imputed_rs', lambda x: x.sum(min_count=1)),
    n_crop_expense_rows=('b7q1', 'count'),
    n_paid_out_observed=('b7q7_paid_out_rs', 'count'),
    n_paid_out_missing=('b7q7_paid_out_rs', lambda x: int(x.isna().sum())),
    n_imputed_observed=('b7q8_imputed_rs', 'count'),
    n_imputed_missing=('b7q8_imputed_rs', lambda x: int(x.isna().sum())),
)
b7_crop_agg['expense_completeness_status'] = np.where(
    (b7_crop_agg['n_paid_out_observed'] == b7_crop_agg['n_crop_expense_rows']) & (b7_crop_agg['n_imputed_observed'] == b7_crop_agg['n_crop_expense_rows']),
    'COMPLETE_BOTH',
    np.where(b7_crop_agg['n_paid_out_observed'] > 0, 'PARTIAL_PAID_OUT_OBSERVED', 'ALL_MISSING_PAID_OUT')
)
b7_crop_agg['expense_classification_status'] = 'CANDIDATE_CROP_SPECIFIC_UNVERIFIED_ITEM_CODES'
b7_crop_agg['processing_run_id'] = RUN_ID

# Check match against Block 6 individual crops
b6_indiv_keys = set(zip(b6[~b6['is_summary_row']]['original_hhid'], b6[~b6['is_summary_row']]['visit_no'], b6[~b6['is_summary_row']]['b6q1'].str.strip(), b6[~b6['is_summary_row']]['b6q2'].str.strip()))
b7_crop_agg['matched_to_block6_crop'] = [
    (r.original_hhid, r.visit_no, r.b7q3_crop_srl_raw.strip(), r.b7q4_crop_code_raw.strip()) in b6_indiv_keys
    for r in b7_crop_agg.itertuples()
]

p_exp_crop = OUT_NSS / 'nss_crop_expenses_aggregated.parquet'
b7_crop_agg.to_parquet(p_exp_crop, index=False)

b7_shared = b7[b7['expense_classification'] == 'CANDIDATE_SHARED_HOUSEHOLD'].copy()
p_exp_shared = OUT_NSS / 'nss_household_shared_expenses.parquet'
b7_shared.to_parquet(p_exp_shared, index=False)

b7_unres = b7[b7['expense_classification'] == 'CANDIDATE_SUMMARY_B7Q1_22'].copy()
p_exp_unres = OUT_NSS / 'nss_unresolved_expenses.parquet'
b7_unres.to_parquet(p_exp_unres, index=False)

# ============================================================================
# 5. Block 15: Technical Advice (Correction 2: raw clean + nullable sum(min_count=1))
# ============================================================================
b15 = pd.concat([
    load_nss_tg("Visit 1 Level 17 (Block 15) access to technical advice related to the agricultural activity undertook by the household during the period July - December 2018.csv", "Block 15", "Visit 1"),
    load_nss_tg("Visit 2  Level 17 (Block 15) access to technical advice related to the agricultural activity undertook by the household during the period July - December 2018.csv", "Block 15", "Visit 2"),
], ignore_index=True)
b15 = attach_verified_hhid(b15)
b15['accessed'] = b15['b15q3'].str.strip().map({'1': 1, '2': 0}).astype('Int64')
b15['adopted'] = b15['b15q5'].str.strip().map({'1': 1, '2': 0}).astype('Int64')
b15['advice_adoption_status'] = np.where(
    (b15['accessed'] == 0).fillna(False), 'NOT_APPLICABLE_NOT_ACCESSED',
    np.where((b15['adopted'] == 1).fillna(False), 'ACCESSED_AND_ADOPTED',
             np.where((b15['adopted'] == 0).fillna(False), 'ACCESSED_NOT_ADOPTED', 'UNKNOWN_MISSING'))
)
b15['processing_run_id'] = RUN_ID
p_adv_raw = OUT_NSS / 'nss_technical_advice_clean.parquet'
b15.to_parquet(p_adv_raw, index=False)

b15_agg = b15.groupby(
    ['original_hhid', 'candidate_canonical_household_id', 'verified_canonical_household_id', 'visit_no', 'household_linkage_status'],
    as_index=False
).agg(
    any_advice_accessed=('accessed', lambda x: int(x.max()) if x.notna().any() else pd.NA),
    n_advice_sources_accessed=('accessed', lambda x: x.sum(min_count=1)),
    any_advice_adopted=('adopted', lambda x: int(x.max()) if x.notna().any() else pd.NA),
    n_advice_sources_adopted=('adopted', lambda x: x.sum(min_count=1)),
    n_advice_rows=('b15q1', 'count'),
    n_adopted_observed=('adopted', 'count'),
    n_adopted_missing=('adopted', lambda x: int(x.isna().sum())),
)
b15_agg['any_advice_accessed'] = b15_agg['any_advice_accessed'].astype('Int64')
b15_agg['n_advice_sources_accessed'] = b15_agg['n_advice_sources_accessed'].astype('Int64')
b15_agg['any_advice_adopted'] = b15_agg['any_advice_adopted'].astype('Int64')
b15_agg['n_advice_sources_adopted'] = b15_agg['n_advice_sources_adopted'].astype('Int64')
b15_agg['advice_feature_status'] = 'CONDITIONAL_SOURCE_CODES_UNRESOLVED'
b15_agg['processing_run_id'] = RUN_ID
p_adv = OUT_NSS / 'nss_technical_advice_aggregated.parquet'
b15_agg.to_parquet(p_adv, index=False)

# ============================================================================
# 6. Block 14: MSP Awareness
# ============================================================================
b14 = pd.concat([
    load_nss_tg("Visit 1 Level 16 (Block 14) awareness about Minimum Support Price (MSP).csv", "Block 14", "Visit 1"),
    load_nss_tg("Visit 2 Level 16 (Block 14) awareness about Minimum Support Price (MSP).csv", "Block 14", "Visit 2"),
], ignore_index=True)
b14 = attach_verified_hhid(b14)
b14['msp_aware_binary'] = b14['b14q3'].str.strip().map({'1': 1, '2': 0}).astype('Int64')
b14['processing_run_id'] = RUN_ID
p_msp = OUT_NSS / 'nss_msp_awareness_clean.parquet'
b14.to_parquet(p_msp, index=False)

# ============================================================================
# 7. Block 16: Crop Loss & Integrated Retrospective Loss (Corrections 3, 4, 8)
# ============================================================================
b16 = pd.concat([
    load_nss_tg("Visit 1 Level 18 (Block 16) particulars of other aspects of farming during the period July - December 2018.csv", "Block 16", "Visit 1"),
    load_nss_tg("Visit 2 Level 18 (Block 16) particulars of other aspects of farming during the period July - December 2018.csv", "Block 16", "Visit 2"),
], ignore_index=True)
b16 = attach_verified_hhid(b16)
b16['reported_loss_binary'] = b16['b16q6'].str.strip().map({'1': 1, '2': 0}).astype('Int64')
cause_map = {
    '1': 'DROUGHT_INADEQUATE_RAINFALL',
    '2': 'DISEASE_INSECT_ANIMAL',
    '3': 'FLOOD',
    '4': 'OTHER_NATURAL_CAUSES',
    '9': 'OTHER_CAUSES'
}
b16['reported_loss_cause'] = np.where(
    b16['reported_loss_binary'] == 0, 'NO_REPORTED_LOSS',
    b16['b16q7'].astype(str).str.strip().map(cause_map).fillna('UNKNOWN')
)
group_map = {
    'NO_REPORTED_LOSS': 'NO_REPORTED_LOSS',
    'DROUGHT_INADEQUATE_RAINFALL': 'REPORTED_NATURAL_FACTOR_LOSS',
    'FLOOD': 'REPORTED_NATURAL_FACTOR_LOSS',
    'OTHER_NATURAL_CAUSES': 'REPORTED_NATURAL_FACTOR_LOSS',
    'DISEASE_INSECT_ANIMAL': 'DISEASE_INSECT_ANIMAL_LOSS',
    'OTHER_CAUSES': 'OTHER_UNSPECIFIED_LOSS'
}
b16['reported_loss_group'] = b16['reported_loss_cause'].map(group_map).fillna('UNKNOWN')
b16['reported_natural_factor_loss'] = (b16['reported_loss_group'] == 'REPORTED_NATURAL_FACTOR_LOSS').astype(int)
b16['confirmed_human_error'] = pd.NA
b16['processing_run_id'] = RUN_ID

p_loss = OUT_NSS / 'nss_crop_losses_clean.parquet'
b16.to_parquet(p_loss, index=False)

# Explicit validated joins with cardinality checks (Correction 4)
b6_indiv = b6[~b6['is_summary_row']].copy()
assert b6_indiv.duplicated(subset=['original_hhid', 'visit_no', 'b6q1', 'b6q2']).sum() == 0
assert b16.duplicated(subset=['original_hhid', 'visit_no', 'b16q1', 'b16q2']).sum() == 0
assert b15_agg.duplicated(subset=['original_hhid', 'visit_no']).sum() == 0
assert b7_crop_agg.duplicated(subset=['original_hhid', 'visit_no', 'b7q3_crop_srl_raw', 'b7q4_crop_code_raw']).sum() == 0

retro = b16.merge(
    b6_indiv[['original_hhid', 'visit_no', 'b6q1', 'b6q2', 'b6q3', 'b6q4_irrigated_area_acres', 'b6q6_unirrigated_area_raw', 'b6q8_total_prod_raw']],
    left_on=['original_hhid', 'visit_no', 'b16q1', 'b16q2'],
    right_on=['original_hhid', 'visit_no', 'b6q1', 'b6q2'],
    how='left', validate='one_to_one'
).merge(
    b15_agg[['original_hhid', 'visit_no', 'any_advice_accessed', 'n_advice_sources_accessed', 'any_advice_adopted', 'n_advice_sources_adopted', 'n_adopted_observed', 'n_adopted_missing', 'advice_feature_status']],
    on=['original_hhid', 'visit_no'],
    how='left', validate='many_to_one'
).merge(
    b7_crop_agg[['original_hhid', 'visit_no', 'b7q3_crop_srl_raw', 'b7q4_crop_code_raw', 'crop_paid_out_rs', 'crop_imputed_rs', 'n_crop_expense_rows', 'n_paid_out_observed', 'n_paid_out_missing', 'n_imputed_observed', 'n_imputed_missing', 'expense_completeness_status', 'expense_classification_status']],
    left_on=['original_hhid', 'visit_no', 'b16q1', 'b16q2'],
    right_on=['original_hhid', 'visit_no', 'b7q3_crop_srl_raw', 'b7q4_crop_code_raw'],
    how='left', validate='one_to_one'
)
assert len(retro) == 2098, f"Expected 2098 retro rows, got {len(retro)}"
assert retro['verified_canonical_household_id'].notna().all()

p_retro = OUT_NSS / 'nss_reported_loss_analysis.parquet'
retro.to_parquet(p_retro, index=False)

non_nat = retro[retro['reported_natural_factor_loss'] == 0].copy()
assert len(non_nat) == 1273, f"Expected 1273 non-nat rows, got {len(non_nat)}"
non_nat['subset_label'] = 'NSS_NON_NATURAL_REPORTED_LOSS_ANALYSIS_SUBSET'
non_nat['selection_bias_warning'] = 'Excludes natural-factor losses; NOT a human-error or avoidable-loss dataset'
p_nonnat = OUT_NSS / 'nss_non_natural_loss_subset.parquet'
non_nat.to_parquet(p_nonnat, index=False)

# ============================================================================
# 8. Correction 6: Record Lineage Bridge
# ============================================================================
bridge_frames = []
for tbl_name, df_src, kcols, method in [
    ("nss_crop_expenses_aggregated", b7_crop_sub, ['original_hhid', 'visit_no', 'b7q3_crop_srl_raw', 'b7q4_crop_code_raw'], "Block7_crop_sum_min_count_1"),
    ("nss_technical_advice_aggregated", b15, ['original_hhid', 'visit_no'], "Block15_hh_visit_agg_nullable"),
    ("nss_reported_loss_analysis", b16, ['original_hhid', 'visit_no', 'b16q1', 'b16q2'], "Block16_base_loss_record"),
]:
    sub = df_src[kcols + ['source_file', 'source_row_id', 'source_sha256']].copy()
    sub['target_table'] = tbl_name
    sub['target_key'] = sub[kcols].astype(str).agg('|'.join, axis=1)
    sub['processing_run_id'] = RUN_ID
    sub['transformation_method'] = method
    bridge_frames.append(sub[['target_table', 'target_key', 'source_file', 'source_row_id', 'source_sha256', 'processing_run_id', 'transformation_method']])

lineage_bridge = pd.concat(bridge_frames, ignore_index=True)
p_bridge = OUT_NSS / 'nss_record_lineage_bridge.parquet'
lineage_bridge.to_parquet(p_bridge, index=False)

# Loss distribution CSV
loss_dist = b16.groupby(['reported_loss_group', 'reported_loss_cause'], as_index=False).size().rename(columns={'size': 'Telangana_Records'})
loss_dist.to_csv(REPORTS / 'nss_loss_distribution.csv', index=False)

# ============================================================================
# 9. Correction 11: Automated Read-Back Validation Assertions
# ============================================================================
for p_chk, exp_n in [
    (p_hh, 1270), (p_hhv, 2530), (p_land, 7356), (p_crop, 3663), (p_val, 3663),
    (p_exp_clean, 15068), (p_exp_crop, 2116), (p_exp_shared, 11404), (p_exp_unres, 1548),
    (p_adv_raw, 32208), (p_adv, 2013), (p_msp, 1916), (p_loss, 2098),
    (p_retro, 2098), (p_nonnat, 1273), (p_bridge, len(lineage_bridge))
]:
    df_rb = pd.read_parquet(p_chk)
    assert len(df_rb) == exp_n, f"{p_chk.name}: {len(df_rb)} != {exp_n}"
    if 'verified_canonical_household_id' in df_rb.columns:
        assert df_rb['verified_canonical_household_id'].notna().all(), f"{p_chk.name} has null verified_canonical_household_id"

df_exp_rb = pd.read_parquet(p_exp_crop)
assert int(df_exp_rb['crop_paid_out_rs'].isna().sum()) == 184, "Expected 184 all-missing paid-out groups!"
assert int(df_exp_rb['crop_imputed_rs'].isna().sum()) == 1827, "Expected 1827 all-missing imputed groups!"

df_adv_rb = pd.read_parquet(p_adv)
assert int(df_adv_rb['any_advice_adopted'].isna().sum()) == 833, "Expected 833 all-missing adoption HH-visits!"

df_ret_rb = pd.read_parquet(p_retro)
assert int(df_ret_rb['any_advice_adopted'].isna().sum()) == 605, "Expected 605 missing any_advice_adopted in retro!"
assert df_ret_rb['confirmed_human_error'].isna().all(), "confirmed_human_error must be all null!"

print("ALL READ-BACK ASSERTIONS PASSED!")
print(f"RUN_ID={RUN_ID} | 16 NSS Parquets validated | Exp_NaNs(paid=184, imp=1827) | Adv_NaNs(agg=833, retro=605)")

# Save source-specific manifest & reconciliation entries to JSON for Step 3
import json
meta = {
    'run_id': RUN_ID,
    'nss_sources': [
        {k: (str(v) if isinstance(v, Path) else v) for k, v in s.items()} for s in nss_sources
    ],
    'outputs': {p.name: {'path': str(p), 'sha256': file_sha256(p), 'rows': len(pd.read_parquet(p))} for p in sorted(OUT_NSS.glob('*.parquet'))}
}
Path(r'C:\Users\Asus\.gemini\antigravity\brain\b617c927-00e8-46d7-a105-8deec7d521c7\scratch\nss_run_meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
