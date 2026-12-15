"""
KrishiWise Phase 6 — Configurable DuckDB Analytical Database Builder
Script: 09c_build_duckdb.py
Accepts --project-root (defaults relative to script location; no hardcoded D: path).
Creates 12 isolated views across 4 schemas. Routine validation in 09_final_validation.py
connects read-only and never deletes or modifies the database.
"""
import argparse
import os
import duckdb


def build_duckdb(project_root: str):
    data_dir = os.path.join(project_root, "data")
    db_path = os.path.join(data_dir, "analytical", "krishiwise_analytical.duckdb")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    con = duckdb.connect(db_path)
    for schema in ["real_analytical", "real_interim_context", "conditional_research", "experimental_isolated"]:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")

    views = [
        ("real_analytical", "yield_b1_analytical", os.path.join(data_dir, "analytical", "final", "yield_b1_analytical.parquet")),
        ("real_analytical", "yield_b1_train", os.path.join(data_dir, "splits", "real", "yield_b1_train.parquet")),
        ("real_analytical", "yield_b1_validation", os.path.join(data_dir, "splits", "real", "yield_b1_validation.parquet")),
        ("real_analytical", "yield_b1_test", os.path.join(data_dir, "splits", "real", "yield_b1_test.parquet")),
        ("real_analytical", "nss_reported_loss_analytical", os.path.join(data_dir, "analytical", "final", "nss_reported_loss_analytical.parquet")),
        ("real_analytical", "nss_non_natural_loss_partitioned", os.path.join(data_dir, "splits", "real", "nss_non_natural_loss_partitioned.parquet")),
        ("real_analytical", "nss_partial_cost_partitioned", os.path.join(data_dir, "splits", "real", "nss_partial_cost_partitioned.parquet")),
        ("real_interim_context", "regional_soil_context", os.path.join(data_dir, "interim", "regional_soil_context.parquet")),
        ("real_interim_context", "recent_rainfall_context", os.path.join(data_dir, "interim", "recent_rainfall_context.parquet")),
        ("real_interim_context", "historical_climate_context", os.path.join(data_dir, "interim", "historical_climate_context.parquet")),
        ("conditional_research", "yield_b2_conditional_analytical", os.path.join(data_dir, "splits", "conditional", "yield_b2_conditional_analytical.parquet")),
        ("experimental_isolated", "exp_crop_rec_dedup_train", os.path.join(data_dir, "splits", "experimental", "exp_crop_rec_dedup_train.parquet")),
    ]
    for sch, vname, ppath in views:
        if not os.path.exists(ppath):
            raise FileNotFoundError(f"Missing Parquet for DuckDB view {sch}.{vname}: {ppath}")
        ppath_sql = ppath.replace("'", "''")
        con.execute(f"CREATE VIEW {sch}.{vname} AS SELECT * FROM read_parquet('{ppath_sql}');")

    con.close()
    print(f"DuckDB built successfully at {db_path} with {len(views)} views across 4 isolated schemas.")


if __name__ == "__main__":
    default_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    parser = argparse.ArgumentParser(description="Build KrishiWise analytical DuckDB database")
    parser.add_argument("--project-root", default=default_root, help="Project root directory")
    args = parser.parse_args()
    build_duckdb(args.project_root)
