"""
KrishiWise Phase 7 — Checkpoint 2D (Task 2): Acquire Authoritative NSS 77th Round Docs
Downloads all 8 official MoSPI NADA Catalog 157 related-materials files
(Schedule 33.1 questionnaire, Instructions Vol I & II, Visit 1 & 2 READMEs,
DPD Estimation Procedure, State_77.xlsx, NIC amendment) with valid SSL,
preserving original filenames and recording SHA-256 hashes.
"""

import hashlib
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import config  # noqa: E402

DATASETS_ROOT = Path(config.DATASETS_ROOT)
DATA_DIR = Path(config.DATA_DIR)
REPORTS_DIR = Path(config.REPORTS_DIR)

RAW_NSS_DOC_DIR = DATA_DIR / "supplementary_observed" / "nss_documentation" / "raw"
REPORT_DIR = REPORTS_DIR / "phase7" / "checkpoint2" / "nss_documentation"
RAW_NSS_DOC_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

DOCS = [
    ("6478", "TP_Sch_33_1_NSS_77th_round_final_26_09_2019.pdf", "Schedule 33.1 Questionnaire (NSS 77th Round Final)"),
    ("6445", "README77331_V1m.pdf", "Visit 1 Data Layout & Multiplier README"),
    ("6446", "README77331_V2m.pdf", "Visit 2 Data Layout & Multiplier README"),
    ("6444", "Estimation_procedure_NSS77_DPD.pdf", "DPD Official Estimation Procedure & Weighting Formula (NSS 77th)"),
    ("6443", "77th_V_I_Final.pdf", "Instructions to Field Staff Vol. I (NSS 77th Round)"),
    ("2009", "77th_V_IIFinal.pdf", "Instructions to Field Staff Vol. II (NSS 77th Round)"),
    ("6442", "State_77.xlsx", "NSS 77th Round State Code Table"),
    ("2012", "nic_amendment_2008.pdf", "NIC 2008 Amendment Reference"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    rows = []
    ts_now = datetime.now(timezone.utc).isoformat()
    for did, fname, desc in DOCS:
        url = f"https://microdata.gov.in/NADA/index.php/catalog/157/download/{did}"
        dest = RAW_NSS_DOC_DIR / fname
        if dest.exists() and dest.stat().st_size > 0:
            status = "ALREADY_PRESENT"
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (KrishiWise-Research)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                dest.write_bytes(r.read())
            status = f"DOWNLOADED_HTTP_{r.status}"
        rows.append({
            "NADA_Download_ID": did,
            "File_Name": fname,
            "Source_URL": url,
            "Relative_Path": str(dest.relative_to(DATASETS_ROOT)),
            "File_Size_Bytes": dest.stat().st_size,
            "SHA256": sha256_file(dest),
            "Acquisition_Timestamp_UTC": ts_now,
            "Status": status,
            "Description": desc,
        })
        print(f"  {fname}: {status} ({dest.stat().st_size:,} bytes)")

    pd.DataFrame(rows).to_csv(REPORT_DIR / "cp2d_nss_document_acquisition_manifest.csv", index=False)
    print(f"ACQUIRED {len(rows)}/8 NSS 77th Round documents.")


if __name__ == "__main__":
    main()
