# KrishiWise — Phase 7 Synthetic Scenario Eligibility Plan (Authoritative)

## 1. Residual Nutrient Balance Scenario (PRM-041..043)
- **Scientific Objective:** Bound post-harvest plant-available residual N, P, K sensitivity when measured post-harvest soil tests are absent.
- **Governing Model:** `Residual_Available_Pool = Initial_Available_Pool + Fertilizer_Available_Addition + Biological_Fixation - Crop_Removal - Bounded_Losses`
- **Critical Pool Distinction:** Explicitly separates **total nutrient stock** (e.g. district total N in `g/kg`), **plant-available pools** (`kg/ha` from farmer soil test), **fertilizer additions**, **crop uptake**, **crop removal**, **biological N fixation (BNF)**, **soil transformations**, and **leaching/volatilization losses**. Incompatible pools MUST NOT be subtracted.
- **Physical Constraints & Calibration:** Non-negative residual pools, bounded by ICAR/PJTSAU crop removal coefficients; calibrated against published regional trial ranges.
- **Prohibited Interpretations:** Must NOT be presented as a validated Telangana farm nutrient prediction model or real measured soil test.

## 2. Fertilizer Response & Irrigation Sensitivity Scenarios
- **Scientific Objective:** Explore bounded yield/profit sensitivity to N/P/K and irrigation regimes under missing farm-level trial data.
- **Governing Model:** Diminishing-returns Mitscherlich / quadratic-plateau response curves (never assuming monotonic infinite yield increase with higher fertilizer/pesticide).
- **Prohibited:** Generating synthetic market prices (`combined3.csv`) or synthetic `confirmed_human_error` ground-truth labels.
