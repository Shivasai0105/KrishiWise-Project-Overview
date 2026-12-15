# KrishiWise — Checkpoint 8: Analytical Dataset Construction & Splitting Report

- **Run ID:** `RUN_SPLIT_20261203_214808` | **Script:** `scripts/splitting/08_analytical_datasets_and_splits.py` (v1.0)
- **Parquet Outputs Created & Validated:** `29` Parquets across `data/analytical/final/`, `data/splits/real/`, `data/splits/conditional/`, and `data/splits/experimental/`.
- **B1 Yield (`8,650` eligible / `320` excluded):** Train `4,421`, Validation `767`, Test `3,462` (0 obs_id overlap; strict chronological ordering).
- **NSS Reported Loss (`2,098` obs / `958` unique canonical HHs):** Train `670` HHs (`1514` obs), Validation `144` HHs (`272` obs), Test `144` HHs (`312` obs) — **0 household overlap**; inherited by `1,273` non-natural subset, `2,098` association transactions, and `2,116` partial cost records.
- **Experimental Deduplicated Crop Rec (`7,165` rows / `6,814` unique FVs):** Train `5,009`, Val `1,068`, Test `1,088` — **0 feature_vector_id overlap**; `6,500`-row non-conflicting cohort saved separately.
- **Blocked Tasks:** Market price forecasting (`405,171` rows) & profit-oriented recommendation remain **BLOCKED** (no split files created).
