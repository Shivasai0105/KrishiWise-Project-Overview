# KrishiWise — Database Architecture Report (Phase 5 — Corrected)

> [!NOTE]
> **Provisional Module Alignment:** Grounded in [abstract_1.0.pdf](file:///D:/final%20year%20project/datasets/abstract_1.0.pdf); formal module/submodule boundaries remain provisional pending a standalone module specification document.

## 1. Engine & Schema Summary (`database_schema.sql` — 79 Tables, 540 Columns)
- **Analytical Engine Validated:** **DuckDB `2.0.1`** in-memory (`79` tables created, `0` syntax errors).
- **Application Engine Validated:** **SQLite** in-memory (`79` tables, `540` columns, `5` indexes, `0` syntax errors).
- **Centralized Lineage:** `record_lineage` and `lineage_source_links` added to Domain A (`8` Metadata & Provenance tables total) so every derived/processed record traces to its raw file hash, source row, processing run, observation period, and publication date.
- **Temporal & Boundary Metadata:** `boundary_version_id`, `source_vintage`, and `observation_period` added to crop production, district soil, and seasonal climate tables.
- **Empty Schemas:** Domain K (`10` Agronomic KB tables with `rule_version`, `geographical_applicability`, `effective_from`/`to`, `regulatory_status`) and Domain L (`6` Synthetic tables with `is_synthetic = 1`).
