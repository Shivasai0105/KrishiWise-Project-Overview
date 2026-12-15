# KrishiWise — Phase 7 Checkpoint 2: Authoritative Source Discovery Report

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
