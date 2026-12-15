"""
KrishiWise Phase 7 — Checkpoint 2: Additional Real-Data & Authoritative Documentation Registry
Script: 02_source_discovery_registry.py
Version: 1.0
Uses shared datasets/scripts/config.py. Saves deliverables under reports/phase7/checkpoint2/.
Does NOT download or integrate datasets.
"""
import os
import sys
import pandas as pd

_SCRIPTS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _SCRIPTS_ROOT not in sys.path:
    sys.path.insert(0, _SCRIPTS_ROOT)

from config import DATASETS_ROOT

CP2_DIR = os.path.join(DATASETS_ROOT, "reports", "phase7", "checkpoint2")
os.makedirs(CP2_DIR, exist_ok=True)

sources = [
    [
        "SRC-P7-01",
        "UPAg (Unified Portal for Agricultural Statistics) — MoA&FW",
        "https://upag.gov.in",
        "Interactive Reports -> Area, Production & Yield (Complete APY District Level)",
        "200 OK (Verified)",
        "District Area (ha), Production (tonnes/bales), Yield (t/ha); crop & season",
        "Telangana (all districts); multi-year including 2020+",
        "CSV / Excel via portal export",
        "No auth for public reports; interactive portal export",
        "Gap 1 (Modern Telangana 2020+ yield) & Gap 2 (2013-19 unit reconciliation)",
        "Requires checking crop-specific Cotton (170 kg bales) & Coconut (nuts) unit notes",
        "RECOMMENDED_PRIORITY_1",
    ],
    [
        "SRC-P7-02",
        "Directorate of Economics & Statistics (DES), Govt. of Telangana",
        "https://des.telangana.gov.in",
        "Publications -> Statistical Abstract of Telangana / Season & Crop Reports",
        "200 OK (Verified)",
        "District-wise Area, Production, Yield, Land Use, Irrigation",
        "Telangana (33 districts); annual series",
        "PDF / Excel",
        "No auth required",
        "Gap 1 (Modern Telangana district yield) & Gap 2 (official state unit conventions)",
        "Statistical Abstract tables often published as PDFs requiring structured extraction",
        "RECOMMENDED_PRIORITY_1",
    ],
    [
        "SRC-P7-03",
        "Telangana Open Data Portal",
        "https://data.telangana.gov.in",
        "Portal dataset search (Crop Area / District Agriculture / Boundaries)",
        "200 OK (Verified)",
        "District/Mandal crop area, production, and administrative datasets",
        "Telangana (33 districts); variable years",
        "CSV / JSON / Excel",
        "No auth required for public datasets",
        "Gap 1 (Modern Telangana yield) & Gap 5 (33-district / mandal mappings)",
        "Dataset temporal currency varies by department upload",
        "RECOMMENDED_PRIORITY_1",
    ],
    [
        "SRC-P7-04",
        "Open Government Data (OGD) Platform India",
        "https://www.data.gov.in/",
        "Portal search (District Season and Crop wise Area Production and Yield Telangana)",
        "200 OK (Verified)",
        "District-Season-Crop Area, Production, Yield",
        "Telangana & India; historical + recent snapshots",
        "CSV / JSON / API",
        "API key optional for bulk API; CSV public",
        "Gap 2 (Historical 1997-2019 DES unit verification)",
        "Verify whether specific OGD uploads match original DES tonnes vs 2013+ scale",
        "RECOMMENDED_PRIORITY_2",
    ],
    [
        "SRC-P7-05",
        "AGMARKNET — Directorate of Marketing & Inspection (DMI)",
        "https://agmarknet.gov.in",
        "Market Directory & Price/Arrival Reports (State=Telangana)",
        "200 OK (Verified)",
        "Modal/Min/Max Price (Rs/Quintal), Arrivals (Tonnes), Market/AMC Directory",
        "Telangana regulated mandis; daily series",
        "HTML / Excel / CSV export",
        "No auth for public reports",
        "Gap 3 (combined3.csv Model semantics, INR/qtl & arrival units, 169 market-yard locations)",
        "Requires exact yard-name matching to the 169 unresolved yards in combined3.csv",
        "RECOMMENDED_PRIORITY_1",
    ],
    [
        "SRC-P7-06",
        "Commission for Agricultural Costs and Prices (CACP) — MoA&FW",
        "https://cacp.da.gov.in",
        "Price Policy Reports (Kharif & Rabi Crops) -> Cost of Cultivation Appendices",
        "200 OK (Verified; replaces legacy cacp.dacnet.nic.in)",
        "Cost A2, Cost A2+FL, Cost C2 (Rs/ha & Rs/qtl), Yield, MSP",
        "Telangana (CCS via PJTAU) & India; annual Kharif/Rabi",
        "PDF",
        "No auth required",
        "Gap 4 (Telangana Cost A2+FL, C2, C3 benchmarks across major crops)",
        "State-level CCS averages, not farm-level; Cost C3 requires explicit 10% managerial rule check",
        "RECOMMENDED_PRIORITY_1",
    ],
    [
        "SRC-P7-07",
        "MoSPI Microdata Portal — NSS 77th Round Catalog 157 (Schedule 33.1)",
        "https://microdata.gov.in/NADA/index.php/catalog/157",
        "https://microdata.gov.in/NADA/index.php/catalog/157 (Study Description & PDFs)",
        "200 OK (Verified)",
        "Schedule 33.1 Visit 1 & 2 questionnaires, Block 7/15/16 codebooks, MLT/NSC weights",
        "All India & Telangana (State=36); Jan-Dec 2019",
        "PDF / DDI XML / Microdata docs",
        "Free registration required for microdata zip; documentation pages public",
        "Gap 6 (Unresolved NSS Block 7/15/16 codes & MLT/NSC survey weighting formulas)",
        "Does not add PRM-080 human-error labels (still unsupported)",
        "RECOMMENDED_PRIORITY_1",
    ],
    [
        "SRC-P7-08",
        "Telangana State Portal — Districts Directory",
        "https://www.telangana.gov.in",
        "Districts section (33 Telangana districts)",
        "200 OK (Verified)",
        "Official 33-district administrative list & parent district reorganization context",
        "Telangana (33 districts)",
        "HTML",
        "No auth required",
        "Gap 5 (10 historical vs 33 modern district mapping verification)",
        "Administrative list only; polygon shapefile needed separately for spatial weighting",
        "RECOMMENDED_PRIORITY_2",
    ],
    [
        "SRC-P7-09",
        "Local Government Directory (LGD) — Ministry of Panchayati Raj",
        "https://lgdirectory.gov.in",
        "Download Directory -> District/Sub-district LGD codes (Telangana)",
        "SSL_CERT_EXPIRED (Observed 2026-12-03)",
        "Official LGD codes for 33 districts, mandals, and historical hierarchy",
        "Telangana",
        "CSV / Excel / PDF",
        "No auth required (browser SSL override or mirror needed while cert expired)",
        "Gap 5 (Authoritative LGD code & boundary hierarchy)",
        "Currently unreachable via strict TLS due to expired SSL certificate",
        "DEFERRED_PENDING_SSL_OR_MIRROR",
    ],
    [
        "SRC-P7-10",
        "PJTAU (formerly PJTSAU) — Dept. of Agricultural Economics",
        "https://pjtau.edu.in",
        "Research & Cost of Cultivation Scheme / Package of Practices",
        "SSL_CERT_EXPIRED (Observed 2026-12-03); legacy pjtsau.edu.in timed out",
        "Telangana Cost of Cultivation primary data & crop Package of Practices",
        "Telangana",
        "HTML / PDF",
        "No auth required",
        "Gap 4 (Telangana CCS costs) & future KB checkpoints",
        "Direct portal currently fails strict TLS verification",
        "DEFERRED_PENDING_SSL_OR_MIRROR",
    ],
]

cols = [
    "Source_ID", "Source_Name", "Verified_URL", "Direct_Download_or_Navigation",
    "HTTP_Accessibility_Check", "Available_Parameters_and_Units", "Geo_Temporal_Coverage",
    "File_Format", "Auth_or_Permission", "Project_Gap_Resolved", "Scientific_Limitations",
    "Acquisition_Recommendation",
]
df_src = pd.DataFrame(sources, columns=cols)
df_src.to_csv(os.path.join(CP2_DIR, "phase7_cp2_acquisition_registry.csv"), index=False)

with open(os.path.join(CP2_DIR, "phase7_cp2_source_discovery_report.md"), "w", encoding="utf-8") as f:
    f.write("""# KrishiWise — Phase 7 Checkpoint 2: Authoritative Source Discovery Report

- **Verification Date:** 2026-12-03
- **Live Accessibility Method:** Direct HTTP `GET` checks (zero guessed download links; zero datasets downloaded).

## 1. Live Accessible (`200 OK`) Official Sources
1. **Modern & Historical Yield (`Gap 1` & `Gap 2`):**
   - `UPAg` (`https://upag.gov.in`) — `200 OK`
   - `DES Telangana` (`https://des.telangana.gov.in`) — `200 OK`
   - `Telangana Open Data` (`https://data.telangana.gov.in`) — `200 OK`
   - `OGD India` (`https://www.data.gov.in/`) — `200 OK`
2. **Market Price Definitions, Units & Yard Locations (`Gap 3`):**
   - `AGMARKNET` (`https://agmarknet.gov.in`) — `200 OK`
3. **Telangana Cultivation Costs A2+FL / C2 / C3 (`Gap 4`):**
   - `CACP` (`https://cacp.da.gov.in`) — `200 OK` (migrated from legacy `cacp.dacnet.nic.in`)
4. **Telangana District Mappings (`Gap 5`):**
   - `Telangana State Portal` (`https://www.telangana.gov.in`) & `Telangana Open Data` (`https://data.telangana.gov.in`) — `200 OK`
5. **NSS 77th Round Codebook & Weights (`Gap 6`):**
   - `MoSPI Microdata Catalog 157` (`https://microdata.gov.in/NADA/index.php/catalog/157`) — `200 OK`

## 2. Observed Unavailable / Legacy Domains (Documented Honestly)
- `ecostat.telangana.gov.in`, `cacp.dacnet.nic.in`, `eands.dacnet.nic.in`: DNS `getaddrinfo failed` (replaced by `des.telangana.gov.in` and `cacp.da.gov.in`).
- `lgdirectory.gov.in` & `pjtau.edu.in`: Expired SSL certificates (`CERTIFICATE_VERIFY_FAILED`); `desagri.gov.in` & `pjtsau.edu.in` timed out.

## 3. Recommended Acquisition Sequence (Next Checkpoint)
1. **Batch A (Documentation & Codebooks — Zero Schema Risk):** Download NSS Catalog 157 Schedule 33.1 PDFs (`SRC-P7-07`) and CACP Kharif/Rabi Cost of Cultivation appendices (`SRC-P7-06`).
2. **Batch B (Market & Yield Verification):** Export AGMARKNET Telangana Market Directory & sample daily report (`SRC-P7-05`) to verify `combined3.csv` `Model` & yard names, and export UPAg / DES Telangana 2013–2025 district APY (`SRC-P7-01`, `SRC-P7-02`).
3. **Batch C (Boundaries):** Acquire Telangana 33-district & mandal spatial/LGD table (`SRC-P7-03`, `SRC-P7-08`).
""")

print(f"PHASE 7 CP-02 COMPLETE! Registered {len(df_src)} sources ({(df_src['HTTP_Accessibility_Check'].str.startswith('200 OK')).sum()} live 200 OK).")
