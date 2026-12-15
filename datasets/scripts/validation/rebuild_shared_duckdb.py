"""
KrishiWise — Portable Analytical DuckDB Builder for Curated Sharing Snapshot
Rebuilds datasets/data/analytical/krishiwise_analytical.duckdb using relative
paths (or --project-root) without modifying the original 09c_build_duckdb.py.
Creates all available views for included non-restricted Parquet datasets, and
explicitly reports any views skipped because restricted/excluded Parquets
(e.g., NSS microdata or unverified experimental data) are not present locally.
"""
import argparse
import os
import duckdb


def build_shared_duckdb(project_root: str):
    data_dir = os.path.join(project_root, "data")
    db_path = os.path.join(data_dir, "analytical", "krishiwise_analytical.duckdb")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    con = duckdb.connect(db_path)
    for schema in ["real_analytical", "real_interim_context", "conditional_research", "experimental_isolated"]:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")

    views = [
        ("real_analytical", "yield_b1_analytical", os.path.join(data_dir, "analytical", "final", "yield_b1_analytical.parquet"), True),
        ("real_analytical", "yield_b1_train", os.path.join(data_dir, "splits", "real", "yield_b1_train.parquet"), True),
        ("real_analytical", "yield_b1_validation", os.path.join(data_dir, "splits", "real", "yield_b1_validation.parquet"), True),
        ("real_analytical", "yield_b1_test", os.path.join(data_dir, "splits", "real", "yield_b1_test.parquet"), True),
        ("real_analytical", "nss_reported_loss_analytical", os.path.join(data_dir, "analytical", "final", "nss_reported_loss_analytical.parquet"), False),
        ("real_analytical", "nss_non_natural_loss_partitioned", os.path.join(data_dir, "splits", "real", "nss_non_natural_loss_partitioned.parquet"), False),
        ("real_analytical", "nss_partial_cost_partitioned", os.path.join(data_dir, "splits", "real", "nss_partial_cost_partitioned.parquet"), False),
        ("real_interim_context", "regional_soil_context", os.path.join(data_dir, "interim", "regional_soil_context.parquet"), True),
        ("real_interim_context", "recent_rainfall_context", os.path.join(data_dir, "interim", "recent_rainfall_context.parquet"), True),
        ("real_interim_context", "historical_climate_context", os.path.join(data_dir, "interim", "historical_climate_context.parquet"), True),
        ("conditional_research", "yield_b2_conditional_analytical", os.path.join(data_dir, "splits", "conditional", "yield_b2_conditional_analytical.parquet"), True),
        ("experimental_isolated", "exp_crop_rec_dedup_train", os.path.join(data_dir, "splits", "experimental", "exp_crop_rec_dedup_train.parquet"), False),
    ]

    created = []
    skipped = []
    for sch, vname, ppath, required in views:
        if not os.path.exists(ppath):
            if required:
                raise FileNotFoundError(f"Missing required Parquet for view {sch}.{vname}: {ppath}")
            skipped.append(f"{sch}.{vname}")
            continue
        ppath_sql = os.path.abspath(ppath).replace("'", "''")
        con.execute(f"CREATE VIEW {sch}.{vname} AS SELECT * FROM read_parquet('{ppath_sql}');")
        created.append(f"{sch}.{vname}")

    con.close()
    print(f"Portable DuckDB built at {db_path}")
    print(f"Created views ({len(created)}): {created}")
    if skipped:
        print(f"Skipped restricted/external views ({len(skipped)}): {skipped}")


if __name__ == "__main__":
    default_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    parser = argparse.ArgumentParser(description="Build portable KrishiWise analytical DuckDB")
    parser.add_argument("--project-root", default=default_root, help="Path to datasets root directory")
    args = parser.parse_args()
    build_shared_duckdb(args.project_root)
