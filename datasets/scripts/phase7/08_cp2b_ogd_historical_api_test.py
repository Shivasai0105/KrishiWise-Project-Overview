"""
KrishiWise Phase 7 — Checkpoint 2B.2A (Task 1 & 2): OGD Historical API Feasibility Test
Tests https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24
using DATA_GOV_API_KEY (from env or getpass), inspects schema, checks Telangana
filtering, probes dates from 2021, 2022, 2023, and 2024, and checks whether
arrival quantities are included. Never prints, logs, or saves the API key.
"""

import getpass
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import urllib.parse
import urllib.request

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import config  # noqa: E402

DATA_DIR = Path(config.DATA_DIR)
REPORTS_DIR = Path(config.REPORTS_DIR)
HIST_DIR = DATA_DIR / "supplementary_observed" / "market_prices" / "raw" / "ogd" / "historical"
REPORT_DIR = REPORTS_DIR / "phase7" / "checkpoint2" / "market_prices"

HIST_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

ENDPOINT = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"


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

    # 1. Retrieve 10 national records
    res10 = fetch_json(api_key, {"limit": 10, "offset": 0})
    if "_error" in res10:
        raise RuntimeError(f"API probe failed: {res10['_error']}")

    fields = [f.get("id") for f in res10.get("field", [])]
    total_nat = res10.get("total", 0)
    records10 = res10.get("records", [])

    # Save sanitized 10-record probe (never includes api-key)
    sanitized_10 = {
        "queried_at_utc": datetime.now(timezone.utc).isoformat(),
        "endpoint": ENDPOINT,
        "params": {"format": "json", "limit": 10, "offset": 0},
        "total": total_nat,
        "count": res10.get("count"),
        "fields": res10.get("field", []),
        "records": records10,
    }
    (HIST_DIR / "ogd_historical_api_test_10.json").write_text(
        json.dumps(sanitized_10, indent=2), encoding="utf-8"
    )

    # Identify exact field name for State and Arrival_Date
    state_field = next((f for f in fields if f.lower() == "state"), "State")
    date_field = next((f for f in fields if "date" in f.lower()), "Arrival_Date")
    has_arrivals = any("arrival" in f.lower() and "date" not in f.lower() for f in fields)

    # 2. Test Telangana filter
    tg_probe = fetch_json(api_key, {"limit": 10, "offset": 0, f"filters[{state_field}]": "Telangana"})
    tg_total = tg_probe.get("total", 0)
    tg_sample = tg_probe.get("records", [])

    # 3. Probe 1 date from each year 2021..2024 using sample dates
    import pandas as pd
    samp = pd.read_csv(REPORT_DIR / "cp2b_historical_verification_sample.csv")
    year_probes = []
    for yr in [2021, 2022, 2023, 2024]:
        sub = samp[samp["year"] == yr]
        dt_iso = str(sub["obs_date"].iloc[0])[:10]
        dt_dmy = datetime.strptime(dt_iso, "%Y-%m-%d").strftime("%d/%m/%Y")
        p_res = fetch_json(
            api_key,
            {
                "limit": 10,
                "offset": 0,
                f"filters[{state_field}]": "Telangana",
                f"filters[{date_field}]": dt_dmy,
            },
        )
        year_probes.append({
            "Year": yr,
            "Sample_Date_DMY": dt_dmy,
            "Total_TG_Records_On_Date": p_res.get("total", 0),
            "Returned_Count": len(p_res.get("records", [])),
            "First_Record_Market": p_res.get("records", [{}])[0].get("Market", "") if p_res.get("records") else "",
            "Error": p_res.get("_error", ""),
        })

    # Write feasibility test report
    probe_lines = "\n".join(
        f"| {r['Year']} | {r['Sample_Date_DMY']} | {r['Total_TG_Records_On_Date']} | {r['Returned_Count']} | {r['First_Record_Market']} | {r['Error'] or 'OK'} |"
        for r in year_probes
    )
    rep_md = f"""# KrishiWise — CP2B.2A OGD Historical API Feasibility Test Report

- **Endpoint:** `{ENDPOINT}`
- **Tested At (UTC):** `{sanitized_10['queried_at_utc']}`
- **Total National Records Reported:** `{total_nat:,}`
- **Actual Schema Fields ({len(fields)}):** `{fields}`
- **Arrival Quantity Field Included?:** `{'YES' if has_arrivals else 'NO — only Arrival_Date, Min_Price, Max_Price, Modal_Price (no arrival quantity)'}`
- **Telangana Filter (`filters[{state_field}]=Telangana`):** Total Telangana records = `{tg_total:,}` (probe returned `{len(tg_sample)}` records)

## Historical Date Probes (2021–2024)
| Year | Sample Date (DD/MM/YYYY) | Total TG Records | Returned | First Market | Status |
| --- | --- | --- | --- | --- | --- |
{probe_lines}
"""
    (REPORT_DIR / "cp2b_historical_api_test_report.md").write_text(rep_md, encoding="utf-8")
    print(f"TEST_OK | total_nat={total_nat} | tg_total={tg_total} | has_arrivals={has_arrivals} | fields={fields}")
    for r in year_probes:
        print(f"  Year {r['Year']} ({r['Sample_Date_DMY']}): total={r['Total_TG_Records_On_Date']}, ret={r['Returned_Count']}")


if __name__ == "__main__":
    main()
