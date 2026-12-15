# KrishiWise — Module Parameter Mapping (Phase 3 — Final Corrected)

> [!CAUTION]
> **Unresolved Blocker & Provisional Module Alignment (Correction 1):** No separate original KrishiWise project abstract or approved module/submodule description document was located in `D:\final year project\datasets`. Therefore, module alignment in this document and in [parameter_coverage_summary.csv](file:///D:/final%20year%20project/datasets/reports/phase3/parameter_coverage_summary.csv) is **PROVISIONAL**, mapping technical Components A–J from the Master Plan to provisional modules without replacing or altering the approved project objectives.

## 1. Provisional Module Alignment & Parameter Counts

Global unique conceptual parameters: **109** (`PRM-001`..`PRM-109`). Parameters supporting multiple modules are mapped independently to each relevant module in [parameter_mapping.csv](file:///D:/final%20year%20project/datasets/reports/phase3/parameter_mapping.csv) (181 module-specific rows).

| Provisional Project Module | Mapped Technical Component(s) | Unique Conceptual Parameters | Primary Real Telangana Sources | Key Gaps / Carried to Phase 4 |
| :--- | :--- | :--- | :--- | :--- |
| **Crop Recommendation** *(Provisional)* | Component A + Component I (XAI) | `46` | `soil_features_district.csv`, `Nutrient.csv` (2026–27 context only), `Test.csv` (12 districts, unverified), `WISE_CSV.zip` (10 candidate profiles) | Farm NPK (`PRM-031..033`), Residual NPK (`PRM-041..043`), Verified multi-year rotation, Agronomic KB (`PRM-017`, `PRM-018`) |
| **Yield Prediction** *(Provisional)* | Component B + Component I (XAI) | `33` | `Indian_crop_production_yield_dataset.csv`, `crop_long_1997_2015.csv`, `climate_features_district_year_season.csv`, `crop_yield(1).csv` / `crop_yield.csv` | Cotton/coconut unit normalization; Irrigation quantity (`PRM-057`) missing |
| **Market Price Prediction** *(Provisional)* | Component C + Component I (XAI) | `9` | `combined3.csv` (2021–2024), `Crop_Season_Wise_Price_Arrival_*.csv` (2023–26) | `combined3.csv` lacks explicit State/District and price/arrival units (`UNVERIFIED`) |
| **Cost Estimation** *(Provisional)* | Component D | `18` | `Data_in_CSV.zip` (Block 7 Level 08 + Block 6, 2018–19) | `b7q1` item codes unresolved (marked `Partial`); 2024–26 Telangana costs missing |
| **Profitability Calculation** *(Provisional)* | Component E | `11` | Outputs of Components B, C, D; NSS Block 6 (`b6q20`, `b6q22`) | Unit-consistent equations (`Area × Pred_Yield × 10 × Pred_Price − Total_Cost`); paid-out vs. comprehensive separate |
| **Natural-Factor Risk** *(Provisional)* | Component F | `15` | `climate_features_district_year_season.csv` (1997–2015), `rainfall_districtwise_daily_imd.csv` (Aug–Dec 2026) | `RS-Session-251-AU3068-Annexure-I.csv` **excluded** (0 Telangana rows; external reference only) |
| **Loss Analysis** *(Provisional)* | Component G + Component H + Component I (XAI) | `22` | `Data_in_CSV.zip` (NSS 77th Round Blocks 1, 5, 6, 7, 14, 15, 16; `2,098` Telangana rows) | Confirmed human error (`PRM-080`), avoidable loss (`PRM-079`), loss qty/pct (`PRM-077`, `PRM-078`) **missing** |
| **Fertilizer & Pesticide Recommendation** *(Provisional)* | Component J | `20` | `Nutrient.csv` (2026–27 state prior), `soil.csv` (unverified denominator) | Requires Phase 7 Agronomic Knowledge Base (`PRM-061..067`, `PRM-108`) |
| **Recommendation Engine** *(Provisional)* | Phase 9 Integration & Ranking | `6` | Integrated model & KB outputs | Outputs `final_recommended_crop`, `expected_profit_rs`, risk scores, `prediction_uncertainty` |

---

## 2. NSS 77th Round Verification Status

- **Verified Variables & Counts:** `b16q6` (`1`=Loss [`1,162`], `2`=No loss [`936`] → `1`/`0`) and `b16q7` (`1`=Inadequate rainfall/drought [`771`], `2`=Disease/insect/animal [`299`], `3`=Flood [`19`], `4`=Other natural causes [`35`: `30` V1, `5` V2], `9`=Other causes [`38`]; `825` natural-factor total across `2,098` Telangana observations) are verified via MoSPI Catalog 157 (`V362`/`V702`).
- **Unresolved NSS Definitions/Units Carried to Phase 4:**
  - `b7q1` (22 input item codes), `b7q5` (procurement agency codes), `b7q6` (input quality/adequacy labels), `b5q14` (irrigation source codes), `b15q1` (advice source codes).
  - `b6q4` and `b6q6` area units (acres vs. ha unverified) — **no area conversions applied until verified**.
  - `b6q18` selling rate unit depends on `b6q3` (`1`=kg, `2`=number, `-`=unverified) — **do NOT assume all `b6q18` values are Rs/kg**.
  - `MLT` / `NSC` survey weight scaling formula requires official MoSPI 77th Round layout confirmation.
