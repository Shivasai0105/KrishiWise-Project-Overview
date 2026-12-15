# KrishiWise — Data Lineage, Provenance & Preservation Design (Phase 5 — Corrected)

## 1. Centralized Lineage Architecture (`record_lineage` & `lineage_source_links`)
- **`record_lineage`:** Tracks `lineage_id`, `target_table`, `target_record_id`, `processing_run_id`, `transformation_method`, `observation_period`, `publication_date` (nullable—never invented), `record_origin` (`OFFICIAL_SURVEY`, `OBSERVED`, `FARMER_REPORTED`, `REGIONAL_AGGREGATE`, `DERIVED`, `ESTIMATE`, `USER_PROVIDED`, `KNOWLEDGE_BASE`, `EXPERIMENTAL`, `SYNTHETIC`, `UNVERIFIED`), and `verification_status`.
- **`lineage_source_links`:** Supports many-to-one provenance (`1` derived record linked to `N` raw source rows via `source_id`, `source_table`, `source_row_id`, `raw_file_hash`, `source_version`).

## 2. Raw Data Preservation
All `92` raw workspace and extracted `Data_in_CSV/` files remain unchanged against [raw_data_manifest.csv](file:///D:/final%20year%20project/datasets/reports/phase5/raw_data_manifest.csv) SHA-256 hashes.
