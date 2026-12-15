# KrishiWise — Data Gap Report (Phase 4)

## 1. Overall Parameter Availability (Verified Phase 3 Baseline = 109 Unique Parameters)

| Availability Status | Count | Share | Interpretation |
|---|---:|---:|---|
| Available | `37` | 33.9% | Directly observed or exported; still subject to temporal/geographical/unit checks |
| Derivable | `3` | 2.8% | Derivable mathematically from compatible fields (`crop_duration_days`, `historical_yield_lag_t_ha`, `paid_out/comprehensive_cost`) |
| Partial | `24` | 22.0% | Present with unresolved NSS codebook labels (`b7q1`, `b7q5`, `b7q6`, `b5q14`, `b6q4/6`, `MLT/NSC`) or partial geographic coverage (`Test.csv` 12 districts) |
| Unverified | `12` | 11.0% | Present in files with unverified units/denominators/provenance (`combined3.csv` prices/arrivals, `soil.csv` micronutrients, `FarmID`, `Soil_Type`) |
| Missing | `14` | 12.8% | Absent in real Telangana data (farm NPK, residual NPK, irrigation qty, seed rate, actual fert/pest qty, loss qty/pct, avoidable loss, confirmed human error) |
| Knowledge-Base Required | `10` | 9.2% | Requires validated ICAR/PJTSAU/CIBRC rules in Phase 7 |
| Model-Generated | `9` | 8.3% | Outputs computed in Phase 8/9 (`expected_yield`, `predicted_price`, `expected_profit`, risk scores, `final_recommended_crop`) |
| **Total** | **109** | **100.0%** | Detailed per-parameter audit in [data_gap_analysis.csv](file:///D:/final%20year%20project/datasets/reports/phase4/data_gap_analysis.csv) |

---

## 2. Deep-Dive on the 11 Critical Agricultural Gaps

### Gap 1 — Farm-Level Nitrogen, Phosphorus & Potassium (N, P, K)
- **Finding:** Measured Telangana farm-level plant-available NPK is **Missing**. `soil_features_district.csv` provides district-level *total* N (`g/kg`), not plant-available N (`kg/ha`); `Nutrient.csv` provides **2026–27 state-level** SHC classification counts (`77,416` samples, 1 Telangana row); `WISE_CSV.zip` has only `10` candidate profiles (`EXK` is method-dependent); experimental datasets (`dataset.csv`, `data_core.csv`) are unverified/non-Telangana.
- **Restrictions Enforced:** Never derive exact farm NPK from state deficiency percentages, never combine unrelated soil samples, and never use 2026–27 `Nutrient.csv` for 1997–2019 historical records.
- **Strategy:** Accept optional farmer Soil Health Card input at inference (Strategy 8) with explicit fallback to 2026–27 regional priors (Strategy 5) and UI uncertainty warnings.

### Gap 2 — Residual Nutrients After Harvesting
- **Finding:** Post-harvest measured residual N, P, K (`PRM-041..043`) are **Missing** across all datasets.
- **Nutrient Balance Feasibility:** A mass-balance estimate (`Residual = Initial + Applied + Legume_BNF − Crop_Uptake − Losses`) is scientifically defensible **only as an explicitly labelled Phase 7 simulation** using ICAR/IPNI/PJTSAU nutrient removal coefficients, distinguishing total stock from plant-available pools. It must never be claimed as equivalent to a post-harvest soil test.

### Gap 3 — Previous Crop & Crop Rotation
- **Finding:** `Test.csv` (`2,718` rows, 12 Telangana districts, `2,066` Rabi / `652` Kharif) contains `CLast`, `Crop`, `CNext`, `FarmID`, `SDate`, `HDate`. Diagnostic inspection shows `CLast == Crop` in `30` rows and `Crop == CNext` in `0` rows (e.g., `Pea → Paddy → Lentil`). Upstream provenance is unverified, and it is **not** a verified multi-year longitudinal farm panel. NSS households may report multiple crops in a visit, but these cannot be assumed to be same-plot rotations.
- **Strategy:** Use `Test.csv` strictly as a secondary unverified sequence benchmark; build a validated PJTSAU/ICAR crop-rotation knowledge base (`KB-002`) in Phase 7. Never equate `CNext` or `dominant_crop` with optimal rotation.

### Gap 4 — Fertilizer Application
- **Finding:** Physical fertilizer type, nutrient composition, dosage (`kg/ha`), and timing are **Missing** in real Telangana data. NSS Block 7 (`b7q7`, `b7q8`) records *expenditure* (INR) only, and `b7q1` item codes need 77th Round manual confirmation. Workspace `crop_yield.csv` (`19,689` rows, `10` columns incl. `annual_rainfall` & `crop_year`, sha256 prefix `ab9bc356b1f8107d`, `crop_yield(1).csv` not separately on disk) contains **`397` Telangana records**, but its state-level fertilizer and pesticide consumption values must not be interpreted as measured farm-level application quantities. `data_core.csv` (`8,000` rows) is experimental/unverified.
- **Strategy:** Use PJTSAU STCR fertilizer rules (`KB-003`) as the primary recommendation mechanism; simulate under/over-application scenarios in Phase 7 (`Synthetic-Only`).

### Gap 5 — Pesticide Application
- **Finding:** Active ingredient, formulation, dosage, timing, and target pest are **Missing** in real farm records (NSS Block 7 records expenditure only; Block 16 `b16q7 == 2` records `299` disease/insect/animal loss occurrences without chemical details).
- **Strategy:** Do not infer pesticide dosage from expenditure. Build a CIBRC/PJTSAU-validated rule-based pesticide knowledge base (`KB-004`) in Phase 7 with approved crop-pest pairings, dosage, pre-harvest intervals (PHI), and safety warnings.

### Gap 6 — Irrigation & Seed Management
- **Finding:** NSS Block 5 (`b5q12`) provides binary irrigation status; `b5q14` irrigation source codes need 77th Round codebook labels; `Test.csv` provides `IrriType`/`IrriSource`/`IrriCount` (unverified); actual irrigation depth (`mm`) and seed rate (`kg/ha`) are **Missing** in real Telangana data.
- **Strategy:** Use NSS `b5q12` + Phase 7 `crop_water_req_mm` (`KB-001`); allow optional farmer inputs at inference. Never automatically interpret water scarcity as a farmer mistake.

### Gap 7 — Expected Yield & Yield Shortfall
- **Finding:** Rolling historical district-crop-season yield baselines (lagged `t-1..t-3`) and ML-predicted expected yield (Component B) are feasible from `Indian_crop_production_yield_dataset.csv` (`10,234–10,253` Telangana rows, 1997–2019) + `climate_features_district_year_season.csv` (1997–2015).
- **Shortfall Formula:** `Yield shortfall = Expected − Actual`; `Relative shortfall (%) = ((Expected − Actual) / Expected) × 100` (only when `Expected > 0` and units match). Retain negative differences for performance tracking or truncate for loss-only indicators; never interpret every shortfall as an avoidable human error.

### Gap 8 — Confirmed Human-Factor Crop Losses (Critical Research Gap)
- **Verified Telangana NSS Block 16 Counts (`2,098` total):** No loss (`936`), Drought/inadequate rainfall (`771`), Disease/insect/animal (`299`), Flood (`19`), Other natural (`35`: `30` V1, `5` V2), Other unspecified (`38`). Natural-factor losses (`1, 3, 4`) = `825` observations.
- **Three Distinct Objectives:**
  - *Objective A (Reported crop loss classification):* **Feasible with conditions** (retrospective 2018–19 classification of No loss / Natural / Biological / Other).
  - *Objective B (Management-risk association):* **Feasible with conditions** (statistical associations between `b7q5`, `b7q6`, `b5q12`, `b15q3/5`, `b7q7` and loss—explicitly non-causal).
  - *Objective C (Confirmed avoidable human-error attribution):* **NOT_CURRENTLY_FEASIBLE** on real data (no expert-annotated farm audit labels exist). Avoidable loss quantification is **SIMULATION_ONLY** in Phase 7. Never relabel the `299` biological or `38` other-cause rows as human errors.

### Gap 9 — Cultivation Cost & Profitability
- **Finding:** NSS Block 7 (`15,068` Telangana rows, 2018–19) supports historical paid-out (`b7q7`) and imputed (`b7q8`) cost benchmarks once `b7q1` item codes and `b6q4`/`b6q6` area units are verified. Current (2024–26) Telangana crop-specific costs are **Missing** (require CACP `SRC-004` benchmarks or explicitly labelled inflation-adjusted estimates). Paid-out and comprehensive costs must remain separate.

### Gap 10 — Market Price Data
- **Diagnostic Audit of `combined3.csv` (`414,348` rows, 2021–2024, 110 commodities):**
  - Explicit `State`/`District` columns are absent (147 AMCs; Telangana attribution inferred).
  - Price/arrival units and `Model` = modal price require verification.
  - Quality issues found: `809` rows with `Model <= 0` and `6,687` rows violating `Minimum <= Model <= Maximum`.
- **Conclusion:** All `414,348` rows cannot be claimed usable; historical forecasting (2021–2024) is feasible after Phase 6 cleaning and AMC-to-district mapping.

### Gap 11 — Natural-Factor Assessment
- **Finding:** `climate_features_district_year_season.csv` (1997–2015, 19 seasonal years) supports **seasonal** rainfall departure and **seasonal** temperature anomalies only. **Seasonal aggregate rainfall cannot establish consecutive daily dry spells, and seasonal average temperature cannot establish actual daily heat-stress event counts.** Historical daily dry-spell and daily heat-stress event counts are therefore marked **unsupported** on currently available 1997–2015 data (requiring `SRC-007` IMD or `SRC-008` NASA POWER daily series), and only justified seasonal proxies are used for 1997–2015. `rainfall_districtwise_daily_imd.csv` (19 Aug–2 Dec 2026) supports 2026 daily indicators only and remains strictly separated from 1997–2019 historical records. Weather anomalies are meteorological risk proxies, not confirmed crop damage (informed by [Integrated_Drought_Diagnostics_in_Telangana_1981-2.pdf](file:///D:/final%20year%20project/datasets/Integrated_Drought_Diagnostics_in_Telangana_1981-2.pdf)).
