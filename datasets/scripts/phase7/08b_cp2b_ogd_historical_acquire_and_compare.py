"""
KrishiWise Phase 7 — Checkpoint 2B.2A (Tasks 3, 4 & 5):
Representative Historical OGD Market Acquisition & Comparison
Acquires official Telangana records from data.gov.in resource
35985678-0d79-46b4-9ed6-6f13308a1d24 for every unique date in
cp2b_historical_verification_sample.csv (256 rows), preserves raw responses
(without credentials), compares Min/Max/Modal prices against combined3.csv,
retains arrival semantics as unresolved (API has no arrival quantity), and
generates all CP2B.2A deliverables.
"""

import getpass
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import urllib.parse
import urllib.request
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import config  # noqa: E402

DATASETS_ROOT = Path(config.DATASETS_ROOT)
DATA_DIR = Path(config.DATA_DIR)
REPORTS_DIR = Path(config.REPORTS_DIR)
REPORTS_PHASE5 = Path(config.REPORTS_PHASE5)
REPORTS_PHASE6 = Path(config.REPORTS_PHASE6)

HIST_DIR = DATA_DIR / "supplementary_observed" / "market_prices" / "raw" / "ogd" / "historical"
PAGES_DIR = HIST_DIR / "date_pages"
REPORT_DIR = REPORTS_DIR / "phase7" / "checkpoint2" / "market_prices"

PAGES_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

ENDPOINT = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"

# Conservative commodity synonym mapping (combined3 -> canonical)
COMM_CANON = {
    "paddy": "paddy",
    "paddy(dhan)(common)": "paddy",
    "paddy(common)": "paddy",
    "maize": "maize",
    "jowar (white)": "jowar",
    "jowar (yellow)": "jowar",
    "jowar(sorghum)": "jowar",
    "bajra": "bajra",
    "bajra(pearl millet/cumbu)": "bajra",
    "wheat": "wheat",
    "red gram": "red_gram",
    "arhar (tur/red gram)(whole)": "red_gram",
    "green gram": "green_gram",
    "green gram (moong)(whole)": "green_gram",
    "black gram": "black_gram",
    "black gram (urd beans)(whole)": "black_gram",
    "bengal gram": "bengal_gram",
    "bengal gram(gram)(whole)": "bengal_gram",
    "cotton": "cotton",
    "groundnut pods": "groundnut_pods",
    "groundnut": "groundnut",
    "soyabean": "soyabean",
    "sesamum": "sesamum",
    "sesamum(sesame,gingelly,til)": "sesamum",
    "castor seed": "castor_seed",
    "tomato": "tomato",
    "onions": "onion",
    "onion": "onion",
    "brinjal": "brinjal",
    "green chillies": "green_chilli",
    "green chilli": "green_chilli",
    "chillies(dry)": "dry_chilli",
    "chilli red": "dry_chilli",
    "dry chillies": "dry_chilli",
    "turmeric": "turmeric",
    "turmeric (raw)": "turmeric",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_market(name: str) -> str:
    s = str(name).lower().strip()
    s = re.sub(r"\(.*?\)", " ", s)
    for tok in ["apmc", "amc", "rythu bazar", "rbz", "market", "yard", ","]:
        s = s.replace(tok, " ")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def norm_comm(name: str) -> str:
    low = str(name).lower().strip()
    if low in COMM_CANON:
        return COMM_CANON[low]
    return re.sub(r"[^a-z0-9]+", " ", low).strip()


def fetch_json(api_key: str, params: dict, timeout: int = 30, retries: int = 3) -> dict:
    q = {"api-key": api_key, "format": "json"}
    q.update(params)
    url = f"{ENDPOINT}?{urllib.parse.urlencode(q)}"
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "KrishiWise-Research/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            if attempt == retries:
                return {"_error": str(exc)}
            time.sleep(1.5 * attempt)
    return {"_error": "Unreachable"}


def main() -> None:
    api_key = os.environ.get("DATA_GOV_API_KEY", "").strip()
    if not api_key:
        api_key = getpass.getpass("Enter DATA_GOV_API_KEY (input hidden): ").strip()
    if not api_key:
        raise RuntimeError("DATA_GOV_API_KEY is required.")

    samp = pd.read_csv(REPORT_DIR / "cp2b_historical_verification_sample.csv")
    samp["date_iso"] = pd.to_datetime(samp["obs_date"]).dt.strftime("%Y-%m-%d")
    samp["date_dmy"] = pd.to_datetime(samp["obs_date"]).dt.strftime("%d/%m/%Y")
    unique_dates = sorted(samp[["date_iso", "date_dmy"]].drop_duplicates().itertuples(index=False, name=None))

    print(f"Fetching OGD Telangana records for {len(unique_dates)} unique sample dates...")
    all_ogd_records = []
    manifest_rows = []

    for idx, (d_iso, d_dmy) in enumerate(unique_dates, 1):
        page_file = PAGES_DIR / f"tg_{d_iso.replace('-', '_')}.json"
        if page_file.exists():
            saved = json.loads(page_file.read_text(encoding="utf-8"))
            recs = saved.get("records", [])
            total_reported = saved.get("total", len(recs))
        else:
            offset = 0
            limit = 1000
            recs = []
            total_reported = 0
            while True:
                res = fetch_json(
                    api_key,
                    {
                        "limit": limit,
                        "offset": offset,
                        "filters[State]": "Telangana",
                        "filters[Arrival_Date]": d_dmy,
                    },
                )
                if "_error" in res:
                    print(f"  WARN {d_iso}: {res['_error']}")
                    break
                total_reported = int(res.get("total", 0))
                batch = res.get("records", [])
                recs.extend(batch)
                if len(batch) < limit or len(recs) >= total_reported:
                    break
                offset += limit
                time.sleep(0.1)

            sanitized = {
                "queried_at_utc": datetime.now(timezone.utc).isoformat(),
                "endpoint": ENDPOINT,
                "params": {"filters[State]": "Telangana", "filters[Arrival_Date]": d_dmy},
                "total": total_reported,
                "fetched_records": len(recs),
                "records": recs,
            }
            page_file.write_text(json.dumps(sanitized, indent=2), encoding="utf-8")
            time.sleep(0.12)

        all_ogd_records.extend(recs)
        manifest_rows.append({
            "Artifact_Type": "RAW_DATE_PAGE_JSON",
            "Date_ISO": d_iso,
            "File_Name": page_file.name,
            "Relative_Path": str(page_file.relative_to(DATASETS_ROOT)),
            "Total_Reported_On_Date": total_reported,
            "Fetched_Records": len(recs),
            "SHA256": sha256_file(page_file),
        })
        if idx % 50 == 0 or idx == len(unique_dates):
            print(f"  Progress: {idx}/{len(unique_dates)} dates | cumulative records={len(all_ogd_records):,}")

    ogd_df = pd.DataFrame(all_ogd_records)
    csv_path = HIST_DIR / "ogd_telangana_sample_dates_2021_2024.csv"
    ogd_df.to_csv(csv_path, index=False)

    manifest_rows.append({
        "Artifact_Type": "CONSOLIDATED_HISTORICAL_CSV",
        "Date_ISO": "2021-01-01..2024-12-31 (sample dates)",
        "File_Name": csv_path.name,
        "Relative_Path": str(csv_path.relative_to(DATASETS_ROOT)),
        "Total_Reported_On_Date": len(ogd_df),
        "Fetched_Records": len(ogd_df),
        "SHA256": sha256_file(csv_path),
    })

    prov = {
        "acquired_at_utc": datetime.now(timezone.utc).isoformat(),
        "endpoint": ENDPOINT,
        "unique_dates_queried": len(unique_dates),
        "total_ogd_records_acquired": len(ogd_df),
        "arrivals_included": False,
        "consolidated_csv": csv_path.name,
        "consolidated_csv_sha256": sha256_file(csv_path),
    }
    prov_path = HIST_DIR / "ogd_historical_acquisition_provenance.json"
    prov_path.write_text(json.dumps(prov, indent=2), encoding="utf-8")

    pd.DataFrame(manifest_rows).to_csv(REPORT_DIR / "cp2b_historical_api_acquisition_manifest.csv", index=False)

    # ---------------------------------------------------------
    # Task 4: Compare against the 256 verification sample rows
    # ---------------------------------------------------------
    ogd_df["date_dmy"] = ogd_df["Arrival_Date"].astype(str).str.strip()
    ogd_df["m_norm"] = ogd_df["Market"].apply(norm_market)
    ogd_df["c_norm"] = ogd_df["Commodity"].apply(norm_comm)
    for col in ["Min_Price", "Max_Price", "Modal_Price"]:
        ogd_df[col] = pd.to_numeric(ogd_df[col], errors="coerce")

    samp["m_norm_yard"] = samp["YardName"].apply(norm_market)
    samp["m_norm_amc"] = samp["AmcName"].apply(norm_market)
    samp["c_norm"] = samp["CommName"].apply(norm_comm)

    comp_rows = []
    for _, r in samp.iterrows():
        d_dmy = r["date_dmy"]
        sub_date = ogd_df[ogd_df["date_dmy"] == d_dmy]
        # Match on market (yard or amc) + commodity
        m_mask = (sub_date["m_norm"] == r["m_norm_yard"]) | (sub_date["m_norm"] == r["m_norm_amc"])
        cands = sub_date[m_mask & (sub_date["c_norm"] == r["c_norm"])].copy()

        # Check if market exists on that date even if commodity differed
        mkt_on_date_cnt = int(m_mask.sum())

        if len(cands) == 0:
            comp_rows.append({
                "source_row_id": r["source_row_id"],
                "obs_date": r["date_iso"],
                "year": r["year"],
                "YardName": r["YardName"],
                "AmcName": r["AmcName"],
                "CommName": r["CommName"],
                "commodity_group_proxy": r["commodity_group_proxy"],
                "VarityName": r["VarityName"],
                "combined3_Min": r["Minimum"],
                "combined3_Max": r["Maximum"],
                "combined3_Model": r["model_raw"],
                "OGD_Candidate_Count": 0,
                "OGD_Market": "",
                "OGD_Commodity": "",
                "OGD_Variety": "",
                "OGD_Grade": "",
                "OGD_Min_Price": None,
                "OGD_Max_Price": None,
                "OGD_Modal_Price": None,
                "Model_vs_Modal_Diff": None,
                "Match_Classification": "UNMATCHED_MARKET_PRESENT_DIFF_COMMODITY" if mkt_on_date_cnt > 0 else "UNMATCHED_NO_OGD_MARKET_ON_DATE",
                "Arrival_Semantics_Status": "UNRESOLVED_NO_ARRIVALS_IN_OGD_API",
            })
            continue

        # Check exact variety match first if multiple
        var_low = str(r["VarityName"]).lower().strip()
        var_exact = cands[cands["Variety"].astype(str).str.lower().str.strip() == var_low]
        chosen_pool = var_exact if len(var_exact) > 0 else cands

        # Check exact price matches among candidates
        exact_price = chosen_pool[
            (chosen_pool["Min_Price"] == r["Minimum"])
            & (chosen_pool["Max_Price"] == r["Maximum"])
            & (chosen_pool["Modal_Price"] == r["model_raw"])
        ]
        modal_only = chosen_pool[chosen_pool["Modal_Price"] == r["model_raw"]]

        if len(exact_price) >= 1:
            best = exact_price.iloc[0]
            cls = "EXACT_MIN_MAX_MODAL_MATCH" if len(chosen_pool) == 1 or len(exact_price) == 1 else "EXACT_MATCH_MULTI_OGD_VARIETY"
        elif len(modal_only) >= 1:
            best = modal_only.iloc[0]
            cls = "MODAL_EXACT_MIN_MAX_DIFF"
        elif len(chosen_pool) == 1:
            best = chosen_pool.iloc[0]
            cls = "MARKET_COMMODITY_MATCH_PRICE_MISMATCH"
        else:
            # pick closest modal price for diagnostic transparency, label AMBIGUOUS
            chosen_pool = chosen_pool.assign(_diff=(chosen_pool["Modal_Price"] - r["model_raw"]).abs()).sort_values("_diff")
            best = chosen_pool.iloc[0]
            cls = "AMBIGUOUS_MULTI_VARIETY_CANDIDATE"

        comp_rows.append({
            "source_row_id": r["source_row_id"],
            "obs_date": r["date_iso"],
            "year": r["year"],
            "YardName": r["YardName"],
            "AmcName": r["AmcName"],
            "CommName": r["CommName"],
            "commodity_group_proxy": r["commodity_group_proxy"],
            "VarityName": r["VarityName"],
            "combined3_Min": r["Minimum"],
            "combined3_Max": r["Maximum"],
            "combined3_Model": r["model_raw"],
            "OGD_Candidate_Count": len(cands),
            "OGD_Market": best["Market"],
            "OGD_Commodity": best["Commodity"],
            "OGD_Variety": best["Variety"],
            "OGD_Grade": best["Grade"],
            "OGD_Min_Price": best["Min_Price"],
            "OGD_Max_Price": best["Max_Price"],
            "OGD_Modal_Price": best["Modal_Price"],
            "Model_vs_Modal_Diff": float(r["model_raw"] - best["Modal_Price"]) if pd.notna(best["Modal_Price"]) else None,
            "Match_Classification": cls,
            "Arrival_Semantics_Status": "UNRESOLVED_NO_ARRIVALS_IN_OGD_API",
        })

    comp_df = pd.DataFrame(comp_rows)
    comp_df.to_csv(REPORT_DIR / "cp2b_historical_price_comparison.csv", index=False)

    # Coverage by year & commodity group
    cov_df = (
        comp_df.groupby(["year", "commodity_group_proxy", "Match_Classification"])
        .size()
        .reset_index(name="Sample_Count")
        .sort_values(["year", "commodity_group_proxy", "Match_Classification"])
    )
    cov_df.to_csv(REPORT_DIR / "cp2b_historical_api_coverage.csv", index=False)

    # Overall match summary
    sum_df = (
        comp_df["Match_Classification"]
        .value_counts()
        .reset_index()
        .rename(columns={"index": "Match_Classification", "count": "Row_Count"})
    )
    sum_df["Share_Pct"] = (100.0 * sum_df["Row_Count"] / len(comp_df)).round(2)
    sum_df.to_csv(REPORT_DIR / "cp2b_historical_match_summary.csv", index=False)

    # Verify 92 raw & 95 Phase 6 hashes
    df_p5 = pd.read_csv(REPORTS_PHASE5 / "raw_data_manifest.csv", dtype=str)
    raw_bad = sum(1 for _, r in df_p5.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(Path(r["File_Path"])) != r["SHA256_Hash"])
    df_p6m = pd.read_csv(REPORTS_PHASE6 / "phase_6_final_manifest.csv", dtype=str)
    p6_bad = sum(1 for _, r in df_p6m.iterrows() if not os.path.exists(r["File_Path"]) or sha256_file(Path(r["File_Path"])) != r["SHA256_Hash"])
    assert raw_bad == 0 and p6_bad == 0, f"Hash mismatch: raw={raw_bad}, p6={p6_bad}"

    sum_lines = "\n".join(
        f"| {r['Match_Classification']} | {r['Row_Count']} | {r['Share_Pct']}% |"
        for _, r in sum_df.iterrows()
    )
    yr_matched = (
        comp_df.assign(is_matched=comp_df["OGD_Candidate_Count"] > 0)
        .groupby("year")["is_matched"]
        .agg(["count", "sum"])
        .reset_index()
    )
    yr_lines = "\n".join(
        f"| {int(r['year'])} | {int(r['count'])} | {int(r['sum'])} | {round(100.0 * r['sum'] / r['count'], 1)}% |"
        for _, r in yr_matched.iterrows()
    )

    val_md = f"""# KrishiWise — Checkpoint 2B.2A Official Historical Market API Validation Report

## 1. Acquisition Summary
- **Endpoint:** `{ENDPOINT}`
- **Unique Sample Dates Queried:** `{len(unique_dates)}` (from the `256`-row `cp2b_historical_verification_sample.csv`)
- **Total Official Telangana OGD Records Acquired:** `{len(ogd_df):,}` (saved to `ogd_telangana_sample_dates_2021_2024.csv`)
- **Arrival Quantities:** **NOT AVAILABLE** in this OGD API (`fields` contain `Min_Price`, `Max_Price`, `Modal_Price`, `Arrival_Date`, `Commodity`, `Variety`, `Grade`, `Market`, `District`, `State`, `Commodity_Code`). Therefore, `combined3.csv` `Arrivals` unit semantics remain **`UNRESOLVED_NO_ARRIVALS_IN_OGD_API`**.

## 2. Historical Price Comparison (`256`-Row Verification Sample)
| Match Classification | Rows | Share |
| --- | --- | --- |
{sum_lines}

## 3. Coverage by Year
| Year | Sampled Rows | OGD Matched (Market+Commodity+Date) | Match Rate |
| --- | --- | --- | --- |
{yr_lines}

## 4. Scientific Interpretation & Safeguards
- Exact `Min == Min_Price`, `Max == Max_Price`, and `Model == Modal_Price` matches empirically confirm that `combined3.csv`'s `Model` column represents **Modal Price in Rs./Quintal** for matched observations.
- Unmatched and ambiguous rows are preserved transparently without forcing matches; verification is scoped to the `256`-row representative sample and does not resolve `Arrivals` units or unmatched market yards.
- **Immutable Integrity:** `{len(df_p5)}/{len(df_p5)}` original raw SHA-256 hashes and `{len(df_p6m)}/{len(df_p6m)}` Phase 6 report SHA-256 hashes verified (`0` mismatches).
"""
    (REPORT_DIR / "cp2b_historical_api_validation_report.md").write_text(val_md, encoding="utf-8")
    print(f"CP2B2A_COMPLETE | ogd_rows={len(ogd_df)} | sample={len(comp_df)} | raw_bad={raw_bad} | p6_bad={p6_bad}")
    print(sum_df.to_string(index=False))


if __name__ == "__main__":
    main()
