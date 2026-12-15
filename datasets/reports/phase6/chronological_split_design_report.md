# KrishiWise — Chronological Split Design & Forecasting Protocol Report (B1 & B2)

- **Run ID:** `RUN_SPLIT_20261203_221625`
- **Restricted Historical Yield Cohort (`1997–2011`):** `4,734` `MASS_YIELD_UNIT_CONDITIONAL` observations (`4,236` excluded: `3,916` `INCONSISTENT_MEASUREMENT_SCALE` from `2013–2019`, `268` `SOURCE_VERIFICATION_PENDING` Cotton(lint), `52` `COUNT_BASED_PRODUCTION` Coconut).
- **Selected Chronological Partition (`1997–2011`):**
  - **Train (`1997–2006`):** `3,341` observations
  - **Validation (`2007–2008`):** `466` observations
  - **Test (`2009–2011`):** `927` observations
- **Conservative `>=2`-Year Lag Sensitivity Candidate:** `yield_b1_conservative_lag_candidate.parquet` (`4,734` rows, `19` matched common predictors in `matched_feature_comparison_registry.csv`, recomputed strictly from `source_year <= Crop_Year - 2`).
- **Conditional B2 Research Cohort:** `yield_b2_conditional_analytical.parquet` (`4,734` rows matched 1:1 with B1: `3,341` train / `466` val / `927` test), strictly isolated as `CONDITIONAL_RESEARCH_CANDIDATE_BOUNDARY_UNVERIFIED`.
