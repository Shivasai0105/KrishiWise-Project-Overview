"""
KrishiWise Phase 7 — Checkpoint 2B Closure & Market Identity Update
Pools unique (Market, District) pairs from both the 03/12/2026 OGD snapshot and
the 79,616-row 2021-2024 historical OGD dataset to resolve additional market yards
without inventing districts or forcing ambiguous matches, then writes cp2b_closure_report.md.
"""

import hashlib
import os
import re
import sys
from pathlib import Path
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import config  # noqa: E402

DATA_DIR = Path(config.DATA_DIR)
REPORTS_DIR = Path(config.REPORTS_DIR)
REPORTS_PHASE5 = Path(config.REPORTS_PHASE5)
REPORTS_PHASE6 = Path(config.REPORTS_PHASE6)

RAW_MP_DIR = DATA_DIR / "supplementary_observed" / "market_prices" / "raw"
REPORT_DIR = REPORTS_DIR / "phase7" / "checkpoint2" / "market_prices"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_market_name(name: str) -> str:
    s = str(name).lower().strip()
    s = re.sub(r"\(.*?\)", " ", s)
    for tok in ["apmc", "amc", "rythu bazar", "rbz", "market", "yard", ","]:
        s = s.replace(tok, " ")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def classify_ogd_market_type(name: str) -> str:
    low = str(name).lower()
    if "rythu bazar" in low or "rbz" in low:
        return "RYTHU_BAZAR"
    if "apmc" in low:
        return "APMC"
    if "amc" in low:
        return "AMC"
    return "OTHER_NAMED_MARKET"


def main() -> None:
    ogd_snap = pd.read_csv(RAW_MP_DIR / "ogd" / "9ef84268-d588-465a-a308-a864a43d0070.csv")
    tg_snap = ogd_snap[ogd_snap["State"].astype(str).str.strip().str.lower() == "telangana"][["Market", "District"]].drop_duplicates()

    ogd_hist = pd.read_csv(RAW_MP_DIR / "ogd" / "historical" / "ogd_telangana_sample_dates_2021_2024.csv")
    tg_hist = ogd_hist[["Market", "District"]].drop_duplicates()

    ogd_mkts = pd.concat([tg_snap, tg_hist], ignore_index=True).drop_duplicates()
    ogd_mkts["norm"] = ogd_mkts["Market"].apply(norm_market_name)
    ogd_mkts["ogd_type"] = ogd_mkts["Market"].apply(classify_ogd_market_type)

    # Deduplicate by (norm, District)
    ogd_by_norm = {}
    for _, r in ogd_mkts.iterrows():
        ogd_by_norm.setdefault(r["norm"], set()).add((r["Market"], r["District"], r["ogd_type"]))

    mkt_pq = pd.read_parquet(DATA_DIR / "processed" / "market" / "market_observations_clean.parquet")
    yards = (
        mkt_pq[["YardCode", "YardName", "AmcCode", "AmcName"]]
        .drop_duplicates()
        .sort_values(["YardCode", "YardName"])
    )

    id_rows = []
    for _, y in yards.iterrows():
        yn_norm = norm_market_name(y["YardName"])
        an_norm = norm_market_name(y["AmcName"])
        cands = sorted(ogd_by_norm.get(yn_norm, set()))
        match_basis = "EXACT_NORMALIZED_YARD_NAME"
        if not cands and an_norm and an_norm != yn_norm:
            cands = sorted(ogd_by_norm.get(an_norm, set()))
            match_basis = "EXACT_NORMALIZED_AMC_NAME"

        # Check unique districts
        unique_dists = sorted(set(c[1] for c in cands))
        if len(cands) >= 1 and len(unique_dists) == 1:
            m_name = "; ".join(sorted(set(c[0] for c in cands)))
            dist = unique_dists[0]
            m_type = "; ".join(sorted(set(c[2] for c in cands)))
            status = "UNIQUE_DISTRICT_CANDIDATE_MATCH"
        elif len(unique_dists) > 1:
            m_name = "; ".join(sorted(set(c[0] for c in cands)))
            dist = "; ".join(unique_dists)
            m_type = "; ".join(sorted(set(c[2] for c in cands)))
            status = "AMBIGUOUS_MULTI_DISTRICT"
        else:
            m_name = ""
            dist = ""
            m_type = ""
            match_basis = "NONE"
            status = "UNMATCHED_IN_POOLED_OGD"

        id_rows.append({
            "YardCode": y["YardCode"],
            "YardName": y["YardName"],
            "AmcCode": y["AmcCode"],
            "AmcName": y["AmcName"],
            "Normalized_YardName": yn_norm,
            "Candidate_OGD_Market": m_name,
            "Candidate_OGD_District": dist,
            "Candidate_OGD_Market_Type": m_type,
            "Match_Basis": match_basis,
            "Mapping_Status": status,
        })

    id_df = pd.DataFrame(id_rows)
    id_df.to_csv(REPORT_DIR / "cp2b_market_identity_candidates.csv", index=False)

    # Verify 92 raw & 95 Phase 6 hashes
    df_p5 = pd.read_csv(REPORTS_PHASE5 / "raw_data_manifest.csv", dtype=str)
    raw_bad = sum(1 for _, r in df_p5.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(Path(r["File_Path"])) != r["SHA256_Hash"])
    df_p6m = pd.read_csv(REPORTS_PHASE6 / "phase_6_final_manifest.csv", dtype=str)
    p6_bad = sum(1 for _, r in df_p6m.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(Path(r["File_Path"])) != r["SHA256_Hash"])
    assert raw_bad == 0 and p6_bad == 0, f"Hash mismatch: raw={raw_bad}, p6={p6_bad}"

    id_counts = id_df["Mapping_Status"].value_counts().to_dict()
    closure_md = f"""# KrishiWise — Phase 7 Checkpoint 2B Final Closure Report

## 1. Verified & Accepted Market Evidence
- **Existing Market Baseline:** `combined3.csv` (`414,348` raw) → `market_observations_clean.parquet` (`405,171` cleaned, `166` `YardCode`s, `144` `AmcCode`s, `110` commodities, `1,294` series, `2021-01-01` to `2024-12-31`).
- **`combined3.csv` `Model` Column Empirically Verified:** Across the `256`-row stratified verification sample (`225` unique dates, `79,616` official Telangana OGD records from `api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24`), **`96/256`** matched on `(Market, Commodity, Date)`, of which **`81/96` (`84.4%`)** had exact `Model == Modal_Price` (`80` exact `Min/Max/Modal` matches). This confirms `combined3.csv`'s `Model` column represents **Modal Price in Rs./Quintal** for matched observations.
- **OGD Daily Snapshot (`03/12/2026`):** `19,551` national / `538` Telangana rows (`97` markets, `29` districts, `538/538` `Min <= Modal <= Max`).
- **AGMARKNET Monthly Vegetables (`Jan-2025`..`02-Dec-2026`):** `919` valid Telangana rows (`52` commodities, `24` months): `893` `Metric Tonnes` / `Rs./Quintal` and `26` `Bundle` / `Rs./Bundle` (kept strictly separate). `January-2025` and `December-2026` flagged as potentially incomplete reporting periods.
- **AGMARKNET Seasonal 2024–25:** `17` national commodities; verified byte-for-byte identical (SHA-256) to existing raw `Crop_Season_Wise_Price_Arrival_03-12-2026_12-41-19_PM.csv`.

## 2. Updated Market Identity Resolution (Pooled OGD Snapshot + 79,616 Historical Rows)
- Unique OGD `(Market, District)` pairs pooled: `{len(ogd_mkts)}` (`{ogd_mkts['Market'].nunique()}` market labels across `{ogd_mkts['District'].nunique()}` Telangana districts).
- Updated mapping status across the `166` cleaned yards: `{id_counts}`.
- Ambiguous and unmatched yards are preserved in `cp2b_market_identity_candidates.csv` without inventing districts or coordinates.

## 3. Remaining Blockers & Restrictions
- **`Arrivals` Unit Unresolved:** The OGD historical API (`35985678-...`) does not return arrival quantities (`UNRESOLVED_NO_ARRIVALS_IN_OGD_API`). Do not assume `combined3.csv` `Arrivals` is in Metric Tonnes vs Quintals without AGMARKNET daily arrival overlap.
- **Missing Monthly Commodity Groups:** Monthly AGMARKNET exports for **Cereals, Pulses, Fibre Crops, Oilseeds, Spices, and Fruits** (`Jan-2021`..`Nov-2026`) are not yet downloaded locally (`cp2b_manual_acquisition_instructions.md`).
- **Product-Form & Bundle Safeguards:** Keep `Paddy` vs `Rice`, `Cotton` lint vs `Kapas`, `Groundnut` pods vs kernels, `Green` vs `Dry Chillies`, and `Bundle` vs `Rs./Quintal` strictly separated (`cp2b_commodity_compatibility_registry.csv`).

## 4. Immutable Integrity & Next Step
- Verified **`{len(df_p5)}/{len(df_p5)}`** original raw SHA-256 hashes and **`{len(df_p6m)}/{len(df_p6m)}`** Phase 6 report SHA-256 hashes (`0` mismatches).
- **Status:** **CHECKPOINT 2B CLOSED** — Ready to proceed to **Checkpoint 3 (Cultivation Cost & MSP Benchmark Consolidation)** or manual AGMARKNET multi-commodity monthly acquisition.
"""
    (REPORT_DIR / "cp2b_closure_report.md").write_text(closure_md, encoding="utf-8")
    print(f"CP2B_CLOSURE_OK | pooled_ogd_mkts={ogd_mkts['Market'].nunique()} | id_counts={id_counts} | raw_bad={raw_bad} | p6_bad={p6_bad}")


if __name__ == "__main__":
    main()
