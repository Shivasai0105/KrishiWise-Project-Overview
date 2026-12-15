"""
KrishiWise Phase 7 — OGD REST API Acquisition: District-wise, Season-wise Crop Production (1997+)
Script: 03_acquire_ogd_crop_production.py
Resource: https://data.gov.in/resource/district-wise-season-wise-crop-production-statistics-1997
Endpoint: https://api.data.gov.in/resource/35be999b-0208-4354-b557-f6ca9a5355de
Never prints, logs, or commits DATA_GOV_API_KEY.
"""
import getpass
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
import pandas as pd

_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _SCRIPTS_ROOT not in sys.path:
    sys.path.insert(0, _SCRIPTS_ROOT)

from config import DATASETS_ROOT, DATA_DIR

ENDPOINT = "https://api.data.gov.in/resource/35be999b-0208-4354-b557-f6ca9a5355de"
OUT_DIR = os.path.join(DATA_DIR, "supplementary_observed", "crop_production", "raw", "ogd")
RAW_PAGES_DIR = os.path.join(OUT_DIR, "raw_pages")
REPORTS_P7 = os.path.join(DATASETS_ROOT, "reports", "phase7", "checkpoint2")

for d in [OUT_DIR, RAW_PAGES_DIR, REPORTS_P7]:
    os.makedirs(d, exist_ok=True)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def get_api_key() -> str:
    key = os.environ.get("DATA_GOV_API_KEY", "").strip()
    if not key:
        key = getpass.getpass("Enter DATA_GOV_API_KEY (input hidden): ").strip()
    if not key:
        raise RuntimeError("DATA_GOV_API_KEY is required and was not provided.")
    return key


def fetch_page(api_key: str, limit: int, offset: int, state_filter: str = None, max_retries: int = 5) -> dict:
    params = {
        "api-key": api_key,
        "format": "json",
        "limit": str(limit),
        "offset": str(offset),
    }
    if state_filter:
        params["filters[state_name]"] = state_filter
    url = f"{ENDPOINT}?{urllib.parse.urlencode(params)}"

    for attempt in range(1, max_retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": "KrishiWise-Phase7/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < max_retries:
                wait_s = min(60, 2 ** attempt)
                print(f"HTTP {e.code} on offset={offset}; retrying in {wait_s}s (attempt {attempt}/{max_retries})...")
                time.sleep(wait_s)
                continue
            raise RuntimeError(f"HTTP {e.code} on offset={offset}: {e.reason}") from None
        except Exception as e:
            if attempt < max_retries:
                wait_s = min(30, 2 ** attempt)
                print(f"Network error on offset={offset}: {type(e).__name__}; retrying in {wait_s}s...")
                time.sleep(wait_s)
                continue
            raise RuntimeError(f"Request failed on offset={offset}: {type(e).__name__}") from None


def main():
    api_key = get_api_key()
    acq_ts = datetime.now(timezone.utc).isoformat()

    # 1. Test API with 10 records (no filter)
    print("Step 1: Testing API with 10 records...")
    test_resp = fetch_page(api_key, limit=10, offset=0)
    with open(os.path.join(OUT_DIR, "ogd_test_10_records.json"), "w", encoding="utf-8") as f:
        json.dump(test_resp, f, indent=2)

    fields = [fld.get("id") for fld in test_resp.get("field", [])]
    total_all = int(test_resp.get("total", 0))
    print(f"Schema fields ({len(fields)}): {fields} | Total national records: {total_all:,}")

    # 2. Verify Telangana-specific filtering
    print("Step 2: Verifying filters[state_name]=Telangana...")
    tg_probe = fetch_page(api_key, limit=10, offset=0, state_filter="Telangana")
    tg_total = int(tg_probe.get("total", 0))
    tg_recs_probe = tg_probe.get("records", [])
    print(f"Telangana filtered total={tg_total:,}, probe returned={len(tg_recs_probe)}")
    if tg_total == 0 or not tg_recs_probe:
        raise RuntimeError("Telangana filter returned 0 records; verify exact state_name spelling on endpoint.")

    # 3. Paginate all Telangana records (limit=1000)
    limit = 1000
    offset = 0
    all_tg_records = []
    page_hashes = []
    page_num = 0
    while offset < tg_total:
        page_num += 1
        resp = fetch_page(api_key, limit=limit, offset=offset, state_filter="Telangana")
        recs = resp.get("records", [])
        if not recs:
            break
        page_path = os.path.join(RAW_PAGES_DIR, f"ogd_telangana_page_{page_num:03d}_offset_{offset}.json")
        with open(page_path, "w", encoding="utf-8") as f:
            json.dump(resp, f, indent=2)
        page_hashes.append({
            "file": os.path.basename(page_path),
            "offset": offset,
            "count": len(recs),
            "sha256": sha256_file(page_path),
        })
        all_tg_records.extend(recs)
        offset += len(recs)
        time.sleep(0.3)

    assert len(all_tg_records) == tg_total, f"Pagination mismatch: fetched {len(all_tg_records)} != total {tg_total}"

    # 4. Save consolidated CSV preserving original field names & values
    df_tg = pd.DataFrame(all_tg_records)
    csv_path = os.path.join(OUT_DIR, "ogd_telangana_crop_production_1997_onward.csv")
    df_tg.to_csv(csv_path, index=False)
    csv_sha = sha256_file(csv_path)

    # 5. Profile & compare with existing historical datasets
    exact_dups = int(df_tg.duplicated().sum())
    years = sorted(pd.to_numeric(df_tg.get("crop_year", pd.Series(dtype=float)), errors="coerce").dropna().astype(int).unique().tolist())
    n_dist = int(df_tg["district_name"].nunique()) if "district_name" in df_tg.columns else 0
    n_crop = int(df_tg["crop"].nunique()) if "crop" in df_tg.columns else 0
    seasons = df_tg["season"].value_counts(dropna=False).to_dict() if "season" in df_tg.columns else {}
    nulls = df_tg.isna().sum().to_dict()

    # Compare with Indian_crop_production_yield_dataset.csv (Telangana)
    icp_path = os.path.join(DATASETS_ROOT, "Indian_crop_production_yield_dataset.csv")
    df_icp = pd.read_csv(icp_path, low_memory=False)
    tg_icp = df_icp[df_icp["State_Name"].astype(str).str.strip().str.upper() == "TELANGANA"]

    prov = {
        "source_resource_page": "https://data.gov.in/resource/district-wise-season-wise-crop-production-statistics-1997",
        "api_endpoint": ENDPOINT,
        "acquisition_timestamp_utc": acq_ts,
        "total_national_records_reported": total_all,
        "telangana_records_reported": tg_total,
        "telangana_records_fetched": len(df_tg),
        "exact_duplicates_in_fetched": exact_dups,
        "consolidated_csv_path": csv_path,
        "consolidated_csv_sha256": csv_sha,
        "years_covered": years,
        "unique_districts": n_dist,
        "unique_crops": n_crop,
        "seasons": seasons,
        "null_counts": nulls,
        "existing_icp_telangana_rows": int(len(tg_icp)),
        "existing_icp_years": sorted(tg_icp["Crop_Year"].unique().tolist()),
        "raw_pages": page_hashes,
    }
    prov_path = os.path.join(OUT_DIR, "ogd_acquisition_provenance.json")
    with open(prov_path, "w", encoding="utf-8") as f:
        json.dump(prov, f, indent=2)

    # Write Markdown report
    rep_path = os.path.join(REPORTS_P7, "ogd_crop_production_acquisition_report.md")
    with open(rep_path, "w", encoding="utf-8") as f:
        f.write(f"""# KrishiWise — OGD REST API Crop Production Acquisition Report

- **Acquisition Timestamp (UTC):** `{acq_ts}`
- **Endpoint:** `{ENDPOINT}`
- **Consolidated CSV:** `{csv_path}` (`SHA-256: {csv_sha}`)
- **Records:** `{len(df_tg):,}` Telangana records fetched (reported total: `{tg_total:,}`, national total: `{total_all:,}`, exact duplicates: `{exact_dups}`)
- **Coverage:** Years `{min(years) if years else 'N/A'}–{max(years) if years else 'N/A'}` (`{len(years)}` years), `{n_dist}` districts, `{n_crop}` crops, seasons `{seasons}`
- **Comparison with `Indian_crop_production_yield_dataset.csv`:** Existing Telangana rows = `{len(tg_icp):,}` (`{min(prov['existing_icp_years'])}–{max(prov['existing_icp_years'])}`).
""")

    print(f"OGD ACQUISITION COMPLETE! Rows={len(df_tg):,} | Years={min(years)}-{max(years)} | CSV SHA={csv_sha[:12]}...")


if __name__ == "__main__":
    main()
