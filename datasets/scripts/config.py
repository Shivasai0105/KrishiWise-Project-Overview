"""
KrishiWise Shared Project-Root Configuration
Provides portable, relative path resolution across all pipeline scripts
without hardcoded drive letters. Override via KRISHIWISE_DATASETS_ROOT if needed.
"""
import os

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
DATASETS_ROOT = os.environ.get(
    "KRISHIWISE_DATASETS_ROOT",
    os.path.abspath(os.path.join(SCRIPTS_DIR, "..")),
)
PROJECT_ROOT = os.path.abspath(os.path.join(DATASETS_ROOT, ".."))

DATA_DIR = os.path.join(DATASETS_ROOT, "data")
RAW_NSS_DIR = os.path.join(DATASETS_ROOT, "Data_in_CSV")
REPORTS_DIR = os.path.join(DATASETS_ROOT, "reports")
REPORTS_PHASE3 = os.path.join(REPORTS_DIR, "phase3")
REPORTS_PHASE5 = os.path.join(REPORTS_DIR, "phase5")
REPORTS_PHASE6 = os.path.join(REPORTS_DIR, "phase6")
DUCKDB_PATH = os.path.join(DATA_DIR, "analytical", "krishiwise_analytical.duckdb")
