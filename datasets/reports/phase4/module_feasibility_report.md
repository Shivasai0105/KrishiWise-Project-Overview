# KrishiWise — Module Feasibility Report (Phase 4)

> [!NOTE]
> **Provisional Module Alignment:** Because standalone original abstract and approved module descriptions remain absent from `D:\final year project\datasets`, feasibility is assessed against the 9 provisional technical modules established in Phase 3.

## 1. Module-Wise Feasibility Summary

| # | Provisional Module | Feasibility Status | Candidate Telangana Data | Key Prerequisites & Limitations |
|---|---|---|---|---|
| 1 | **Crop Recommendation** (Comp. A) | `KNOWLEDGE_BASE_DEPENDENT` & `PARTIALLY_FEASIBLE` | `soil_features_district.csv` (33 dist), `Test.csv` (2,718 rows, 12 dist, unverified), `Nutrient.csv` (2026–27 prior) | Farm NPK & residual NPK missing; no verified longitudinal rotation panel; requires Phase 7 PJTSAU suitability & rotation KB (`KB-001`, `KB-002`) + optional user NPK. |
| 2 | **Yield Prediction** (Comp. B) | `FEASIBLE_WITH_CONDITIONS` | `Indian_crop_production_yield_dataset.csv` (10,234–10,253 rows, 1997–2019), `crop_yield.csv` (`397` Telangana rows, 10 cols), `climate_features` (1997–2015), `soil_features` | Must normalize cotton bales & coconut nuts; align 10 vs 33 district boundaries; resolve 2016–2019 climate cutoff; do not double-count overlapping files; district/state resolution only. |
| 3 | **Market Price Prediction** (Comp. C) | `FEASIBLE_WITH_CONDITIONS` | `combined3.csv` (414,348 raw rows, 2021–2024), `Crop_Season_Wise_Price_Arrival_*.csv` (2023–26) | Must map 147 AMCs to Telangana districts, verify price/arrival units & `Model` header, clean 809 `Model<=0` & 6,687 bound violations; 2021–24 historical window. |
| 4 | **Cost Estimation** (Comp. D) | `PARTIALLY_FEASIBLE` | `Data_in_CSV.zip` Block 7 (15,068 Telangana rows, 2018–19) + Block 6 (3,663 rows) | Must verify `b7q1` item codes & `b6q4`/`b6q6` area units; 2018–19 vintage only (current 2024–26 costs missing; CACP benchmarks needed). |
| 5 | **Profitability Calculation** (Comp. E) | `FEASIBLE_WITH_CONDITIONS` | Deterministic from Comp. B, C, D outputs | Strictly depends on Comp. B, C, D unit alignment (`1 t = 10 qtl`); must separate paid-out vs comprehensive costs and propagate uncertainty. |
| 6 | **Natural-Factor Risk** (Comp. F) | `FEASIBLE_WITH_CONDITIONS` | `climate_features` (1997–2015 seasonal), `rainfall_districtwise_daily_imd.csv` (Aug–Dec 2026 daily), NSS `b16q7` (825 natural loss obs) | `RS-Session-251` excluded (0 Telangana rows); 1997–2015 seasonal aggregates support seasonal proxies only (daily dry-spell/heat-event counts unsupported without daily historical data); 2026 rainfall strictly isolated. |
| 7 | **Loss Analysis & Association Rules** (Comp. G & H) | `FEASIBLE_WITH_CONDITIONS` (Reported Loss / Risk Assoc.) / `NOT_CURRENTLY_FEASIBLE` (Confirmed Human Error) | `Data_in_CSV.zip` Block 16 (2,098 Telangana rows: 936 no loss, 825 natural, 299 bio, 38 other) | Retrospective 2018–19 classification & non-causal association rules are feasible after `HHID` grouping & Block 15/7 aggregation; **confirmed human-error attribution is unsupported**. |
| 8 | **Fertilizer & Pesticide Recommendation** (Comp. J) | `KNOWLEDGE_BASE_DEPENDENT` | `Nutrient.csv` (2026–27 state prior), `soil.csv` (unverified denominator) | Actual farm dosages missing; `data_core.csv` is experimental only; requires Phase 7 PJTSAU/ICAR/CIBRC rule base (`KB-003`, `KB-004`). |
| 9 | **Recommendation Engine** (Phase 9) | `FEASIBLE_WITH_CONDITIONS` | Integrated outputs of Modules 1–8 | Must surface data-availability warnings, regional-vs-measured indicators, and uncertainty bands. |

## 2. Unsupported vs. Simulation-Only Objectives
- **`NOT_CURRENTLY_FEASIBLE`:** Confirmed real-world individual human-error attribution (`PRM-080`) and quantified real-world avoidable crop loss (`PRM-079`, `PRM-077`, `PRM-078`).
- **`SIMULATION_ONLY` (Phase 7):** Post-harvest residual nutrient balances (`PRM-041..043`) and hypothetical under/over-application or irrigation-deficit stress scenarios (`PRM-057`, `PRM-060`, `PRM-064`, `PRM-079`).
