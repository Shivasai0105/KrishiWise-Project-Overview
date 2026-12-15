# KrishiWise — DuckDB Read-Only Validation Report

- **Database:** `data/analytical/krishiwise_analytical.duckdb` (`DuckDB v2.0.1`)
- **Mode:** `read_only=True` (created separately by `09c_build_duckdb.py`)
- **Views Validated:** `12/12` across `4` isolated schemas; `confirmed_human_error IS NOT NULL` = `0`.
- **Note:** Analytical DuckDB views only — NOT a production recommendation backend.
