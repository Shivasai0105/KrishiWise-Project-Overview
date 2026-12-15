"""
KrishiWise Phase 7 — Checkpoint 2F (Task 2): Telangana Horticulture Workbook Extraction
Inventories all 50 worksheets across the 4 official horticulture Excel workbooks
(2021-22 through 2024-25), extracts all district-level OPEN and POLYHOUSE crop
blocks with original units (Acres, MTs, Lakh Nos., Lakh Cut Flowers, Lakh Nuts),
distinguishes district detail rows from State Total rows, preserves bearing/non-bearing
area where present, and saves a standardized candidate Parquet.
"""

import re
import sys
from pathlib import Path
import openpyxl
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import config  # noqa: E402

DATA_DIR = Path(config.DATA_DIR)
REPORTS_DIR = Path(config.REPORTS_DIR)

HORT_RAW = DATA_DIR / "supplementary_observed" / "crop_production" / "raw" / "horticulture"
HORT_PROC = DATA_DIR / "supplementary_observed" / "crop_production" / "processed" / "horticulture"
REPORT_DIR = REPORTS_DIR / "phase7" / "checkpoint2" / "integration"

HORT_PROC.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

WORKBOOKS = [
    ("Area_Production 2021-22.xlsx", "2021-22", "Total Horticulture OPEN ", "POLYHOUSE "),
    ("AreaProduction 2022-23.xlsx", "2022-23", "Total Horticulture OPEN ", "POLYHOUSE "),
    ("HorticultureAreaProduction2023-24.xlsx", "2023-24", "Total Horticulture OPEN ", "POLYHOUSE "),
    ("HorticultureAreaProduction2024-25.xlsx", "2024-25", "OPEN CROPS", "POLYHOUSE CROPS"),
]

ACRE_TO_HA = 0.40468564224


def classify_sheet(sh: str, open_sh: str, poly_sh: str) -> str:
    if sh == open_sh:
        return "PRIMARY_DISTRICT_DETAIL_OPEN"
    if sh == poly_sh:
        return "PRIMARY_DISTRICT_DETAIL_POLYHOUSE"
    low = sh.lower()
    if "abstract" in low or "state" in low or "a& p" in low or "a&p" in low or "total area" in low or "24-25" in low:
        return "SUMMARY_ABSTRACT_EQUIVALENT"
    if "(ha)" in low or "ha)" in low:
        return "UNIT_CONVERTED_EQUIVALENT_HA"
    return "SUBSET_CATEGORY_SHEET_EQUIVALENT"


def infer_prod_unit(crop_name: str, header_unit: str) -> str:
    low_c = crop_name.lower()
    low_h = header_unit.lower()
    if "lakh cut" in low_h or "cut flower" in low_c or "rose" in low_c or "gerbera" in low_c or "orchid" in low_c or "carnation" in low_c or "lil" in low_c or "chrysanthemum" in low_c or "marigold" in low_c:
        if "lakh" in low_h:
            return "Lakh Cut Flowers"
    if "lakh" in low_h and "nut" in low_h:
        return "Lakh Nuts"
    if "lakh" in low_h and "lea" in low_h:
        return "Lakh Leaves"
    if "lakh" in low_h:
        return header_unit.strip()
    if "coconut" in low_c or "betel" in low_c:
        return "Check_Count_Unit_Lakh_Nos"
    return "MTs"


def extract_detail_sheet(ws, wb_name: str, yr: str, mode: str, sh_name: str) -> list[dict]:
    rows_out = []
    area_unit = "Acres"
    prod_unit_hdr = "MTs"
    cur_crop = ""
    col_map = {}  # role -> col_idx (0-based)

    for r_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
        vals = [str(v).strip().replace("\n", " ") if v is not None else "" for v in row]
        non_empty = [(i, v) for i, v in enumerate(vals) if v != ""]
        if not non_empty:
            continue

        joined = " ".join(v for _, v in non_empty)
        low_j = joined.lower()

        if "area in acre" in low_j:
            area_unit = "Acres"
            continue
        if "area in ha" in low_j or "area in hectare" in low_j:
            area_unit = "Hectares"
            continue
        if "production in" in low_j and "district" not in low_j and "sl." not in low_j:
            prod_unit_hdr = joined.split("Production in")[-1].strip() or "MTs"
            continue

        # Detect Crop: header
        crop_match = None
        for _, v in non_empty:
            if v.lower().startswith("crop:"):
                crop_match = v.split(":", 1)[1].strip()
                break
        if crop_match:
            cur_crop = crop_match
            col_map = {}
            continue

        # Detect table column header row
        if any(v.lower() == "district" or v.lower().startswith("district") for _, v in non_empty):
            col_map = {}
            for ci, v in non_empty:
                vl = v.lower()
                if "district" in vl:
                    col_map["district"] = ci
                elif "bearing" in vl and "non" not in vl:
                    col_map["bearing"] = ci
                elif "non" in vl and "bearing" in vl:
                    col_map["non_bearing"] = ci
                elif "total" in vl and "area" in vl:
                    col_map["area"] = ci
                elif vl == "area" or "area" in vl:
                    col_map.setdefault("area", ci)
                elif "yield" in vl or "productivity" in vl:
                    col_map["productivity"] = ci
                elif "prod" in vl:
                    col_map["production"] = ci
            continue

        # Parse data row if cur_crop and district column mapped
        if cur_crop and "district" in col_map:
            d_idx = col_map["district"]
            d_val = vals[d_idx] if d_idx < len(vals) else ""
            if not d_val:
                continue
            d_low = d_val.lower()
            if d_low in ("district", "sl. no.", "sl.no.") or d_low.startswith("crop:"):
                continue

            is_total = "total" in d_low or "telangana" in d_low or "grand" in d_low
            row_type = "STATE_TOTAL" if is_total else "DISTRICT_DETAIL"

            def get_num(key: str):
                if key not in col_map:
                    return None
                ci = col_map[key]
                if ci >= len(row) or row[ci] is None:
                    return None
                num = pd.to_numeric(row[ci], errors="coerce")
                return float(num) if pd.notna(num) else None

            area_val = get_num("area")
            prod_val = get_num("production")
            bear_val = get_num("bearing")
            non_bear_val = get_num("non_bearing")
            y_val = get_num("productivity")

            if area_val is None and prod_val is None and bear_val is None:
                continue

            p_unit = infer_prod_unit(cur_crop, prod_unit_hdr)
            area_ha = area_val * ACRE_TO_HA if (area_val is not None and area_unit == "Acres") else area_val
            prod_mt = prod_val if p_unit == "MTs" else None

            rows_out.append({
                "agricultural_year": yr,
                "cultivation_mode": mode,
                "crop_name_raw": cur_crop,
                "district_raw": d_val,
                "row_type": row_type,
                "area_raw": area_val,
                "area_unit_raw": area_unit,
                "area_ha_standardized": round(area_ha, 4) if area_ha is not None else None,
                "bearing_area_raw": bear_val,
                "non_bearing_area_raw": non_bear_val,
                "production_raw": prod_val,
                "production_unit_raw": p_unit,
                "production_mt_mass_only": prod_mt,
                "productivity_raw": y_val,
                "source_workbook": wb_name,
                "source_sheet": sh_name,
                "source_row": r_idx,
                "verification_status": "OFFICIAL_TG_HORTICULTURE_WORKBOOK",
            })
    return rows_out


def main() -> None:
    inv_rows = []
    all_records = []

    for wb_name, yr, open_sh, poly_sh in WORKBOOKS:
        wb_path = HORT_RAW / wb_name
        wb = openpyxl.load_workbook(wb_path, read_only=True, data_only=True)
        for sh in wb.sheetnames:
            ws = wb[sh]
            cls = classify_sheet(sh, open_sh, poly_sh)
            inv_rows.append({
                "Workbook": wb_name,
                "Agricultural_Year": yr,
                "Sheet_Name": sh,
                "Approx_Max_Row": ws.max_row,
                "Approx_Max_Col": ws.max_column,
                "Classification": cls,
                "Extracted_In_Primary_Parquet": cls.startswith("PRIMARY_DISTRICT_DETAIL"),
            })
            if sh == open_sh:
                all_records.extend(extract_detail_sheet(ws, wb_name, yr, "OPEN", sh))
            elif sh == poly_sh:
                all_records.extend(extract_detail_sheet(ws, wb_name, yr, "POLYHOUSE", sh))
        wb.close()

    inv_df = pd.DataFrame(inv_rows)
    assert len(inv_df) == 50, f"Expected 50 worksheets, got {len(inv_df)}"
    inv_df.to_csv(REPORT_DIR / "cp2f_horticulture_workbook_inventory.csv", index=False)

    hort_df = pd.DataFrame(all_records)
    out_pq = HORT_PROC / "telangana_horticulture_2021_25_standardized_candidate.parquet"
    hort_df.to_parquet(out_pq, index=False)

    n_dist_rows = int((hort_df["row_type"] == "DISTRICT_DETAIL").sum())
    n_state_rows = int((hort_df["row_type"] == "STATE_TOTAL").sum())
    by_yr = hort_df.groupby(["agricultural_year", "cultivation_mode"]).size().to_dict()
    by_unit = hort_df["production_unit_raw"].value_counts().to_dict()

    rep_md = f"""# KrishiWise — CP2F Horticulture Workbook Extraction Report

- **Workbooks Audited:** `4` (`2021-22` to `2024-25`), **`50`** worksheets total (`cp2f_horticulture_workbook_inventory.csv`).
- **Primary Detail Sheets Extracted (`8` sheets: `OPEN` & `POLYHOUSE` across 4 years):**
  - Total Extracted Rows: **`{len(hort_df):,}`** (`DISTRICT_DETAIL`: `{n_dist_rows:,}`, `STATE_TOTAL`: `{n_state_rows:,}` kept strictly separate).
  - Distinct Crops: **`{hort_df['crop_name_raw'].nunique()}`** | Distinct District Labels: **`{hort_df[hort_df['row_type']=='DISTRICT_DETAIL']['district_raw'].nunique()}`**.
  - Breakdown by Year & Mode: `{by_yr}`
  - Production Units Preserved: `{by_unit}` (count-based units kept separate from `MTs` in `production_mt_mass_only`).
- **Standardized Candidate Saved:** `datasets/data/supplementary_observed/crop_production/processed/horticulture/{out_pq.name}`
"""
    (REPORT_DIR / "cp2f_horticulture_extraction_report.md").write_text(rep_md, encoding="utf-8")
    print(f"HORT_OK | sheets={len(inv_df)} | rows={len(hort_df)} | dist={n_dist_rows} | state={n_state_rows} | crops={hort_df['crop_name_raw'].nunique()}")


if __name__ == "__main__":
    main()
