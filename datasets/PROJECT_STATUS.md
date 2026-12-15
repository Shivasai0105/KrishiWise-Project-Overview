# KrishiWise — Project Status

- **Current Phase:** Phase 7 — Agronomic Knowledge Base and Scientifically Justified Scenario Design (**Checkpoint 5.1 Nutrient Requirements & Removal Source Discovery Complete; Ready for Review Before CP5.2**)
- **Last Updated:** 2026-12-12

## Phase 7 Progress
- **Checkpoint 1 (`01_phase7_init_and_prioritization.py`):** Completed.
- **Checkpoint 2A–2F (`02`..`15`):** Closed & Verified.
- **Checkpoint 3.1 & 3.1A (`16`, `17`):** Closed & Verified.
- **Checkpoint 3.2 (`18`):** Closed & Verified (`53` extracted candidates; `3/3` files unchanged).
- **Checkpoint 3.3 (`19`):** Closed & Verified (`53` reconciled candidates; `8/8` CP3.3 artifacts unchanged).
- **Checkpoint 3.4 (`20`):** Closed & Verified (`11` tables, `23` files unchanged).
- **Checkpoint 3.5 (`21`):** Closed & Verified (`structured_kb_v2/` unchanged).
- **Checkpoint 4.1 (`22`):** Closed & Verified (`17` CP4.1 artifacts unchanged).
- **Checkpoint 4.2 (`23`):** Closed & Verified (`8` CP4.2 datasets & `17` CP4.2 reports unchanged).
- **Checkpoint 4.3 (`24`):** Closed & Verified (`12` reconciled datasets & `18` reports unchanged).
- **Checkpoint 4.4 (`25`):** Closed & Verified (`39` `structured_kb/` files unchanged).
- **Checkpoint 4.5 (`26`):** Closed & Verified (`39` `structured_kb_v2/` files unchanged).
- **Checkpoint 5.1 Nutrient Requirements & Removal Source Discovery (`27_cp5_1_nutrient_source_discovery.py`):** Completed:
  - **CP4 Handover & Parameter Scope:** Verified `5` CP4 nutrient mechanism records (`ROT-EV-0022..0025, 0027`, flagging `ROT-EV-0027` saline-soil restriction & unresolved weight basis) and mapped `16` original nutrient/soil parameters (`PRM-026`, `PRM-029..043`), keeping `PRM-060..063` strictly separated for CP7.
  - **Scientific Semantics & Schema:** Defined `17` distinct nutrient concepts (`cp5_nutrient_semantics_registry.csv`), `20` nutrient dimensions, STCR coefficient semantics (`NR`, `Cs`, `Cf`, `Co`), `P2O5->P` (`0.4364`) & `K2O->K` (`0.8301`) stoichiometric conversions, biomass weight-basis safeguards, and `40`-field extraction schema.
  - **Source & Core 30 Matrix:** Indexed `7` *Vyavasaya Padipantalu* 2026 nutrient articles (`Feb p.22, 35`, `May p.29`, `Jun p.18, 35`, `Sep p.36`, `Oct p.15`), `TNAU_AGRI_2020` (`19` STCR pages, `E3`), `TNAU_HORT_2020` (`E3`), and `ICAR_KHARIF_2025` (`4` fert pages -> CP7). Core 30 matrix: `26` `SUPPORTING_NON_REGIONAL_EVIDENCE`, `3` `NOT_YET_LOCATED` (Soybean), `1` `MEASUREMENT_BASIS_UNRESOLVED` (Paddy N).
  - **Deliverables & Integrity:** Generated all `21` CP5.1 reports under `reports/phase7/checkpoint5/nutrient_requirements/`; verified `92/92` raw, `95/95` Phase 6, `109/109` params, `59,472` splits, `282/282` CP2F, `5/5` CP3.1A, CP3 `v1`/`v2`/`v2_1`, and CP4 `v1`/`v2` hashes (`0` mismatches).
- **Upcoming Roadmap Checkpoints:**
  - **CP5.2:** Evidence-Backed Nutrient Requirements & Removal Extraction
  - **CP4:** Crop rotation | **CP5:** Nutrient requirements & removal | **CP6:** Residual nutrient scenario design | **CP7:** Fertilizer KB | **CP8:** Pest & pesticide KB | **CP9:** Management & loss sensitivity | **CP10:** Scenario generation | **CP11–CP12:** DuckDB KB Integration & Final Handover.

## Next Recommended Action
- Independent review of [cp5_1_source_discovery_report.md](file:///D:/final%20year%20project/datasets/reports/phase7/checkpoint5/nutrient_requirements/cp5_1_source_discovery_report.md) and [cp5_2_extraction_execution_plan.md](file:///D:/final%20year%20project/datasets/reports/phase7/checkpoint5/nutrient_requirements/cp5_2_extraction_execution_plan.md) before beginning **CP5.2**.

## Phase 6 Progress
- **Checkpoints 1–9 & Final Handover Synchronization:** Completed and validated (`0` critical technical failures; `0` raw SHA-256 mismatches across `92/92` files).
  - **Script Ownership Fixed:** `09d_rebuild_registries_and_plans.py` (v2.0) is the authoritative writer of all 7 parameter/feature/Phase 7 plan files; `09b_handover_deliverables.py` (v2.0) reads without overwriting (all 7 SHA-256 hashes verified identical before & after `09b`).
  - **Computed Validation (`09_final_validation.py` v2.1, exit code `0`):** **`7` `PASS`** (`CHK-001` 92/92 raw hashes, `CHK-002` 90 Parquets full-schema lifecycle inventory, `CHK-003` 41/41 source reconciliation w/ 0 discrepancies, `CHK-004` 49,010 NSS lineage w/ `(source_file, HHID, source_row_id)` 0 orphans, `CHK-005` 12/12 partition manifest + direct HH/FV 0 overlap, `CHK-006` 12/12 allowlist & leakage audit, `CHK-007` 12-view DuckDB read-only vs Parquet count match), **`0` `FAIL`**, **`1` `WARNING`** (`CHK-009` post-2012 yield scale), **`2` `BLOCKED`** (`CHK-008` market forecasting, `CHK-010` confirmed human-error ground truth).
  - **Final Manifest (`09e_final_manifest.py`):** `phase_6_final_manifest.csv` generated last, self-excluded, verifying all `95` Phase 6 report files; summary in `phase6_handover_sync_report.md`.

## Next Recommended Action
- Final Phase 6 sign-off and progression to **Phase 7 — Agronomic Knowledge Base, Missing Parameter Resolution & Scenario Design**.
