import os, duckdb
from pathlib import Path

root = Path(r'D:\final year project\datasets')
dirs = [
    'data/raw', 'data/staging', 'data/interim',
    'data/processed/crop_production', 'data/processed/climate',
    'data/processed/soil', 'data/processed/market',
    'data/processed/nss', 'data/processed/economics',
    'data/processed/experimental', 'data/processed/reference',
    'data/analytical', 'data/quarantine', 'data/rejected',
    'data/splits', 'data/synthetic',
    'database/schema', 'scripts/preprocessing',
    'reports/phase6/eda', 'logs'
]
for d in dirs:
    (root / d).mkdir(parents=True, exist_ok=True)

# Initialize krishiwise.duckdb with Phase 5 schema
db_path = root / 'database' / 'krishiwise.duckdb'
if db_path.exists():
    db_path.unlink()
sql = (root / 'reports' / 'phase5' / 'database_schema.sql').read_text(encoding='utf-8')
conn = duckdb.connect(str(db_path))
conn.execute(sql)
tbls = conn.execute("SHOW TABLES").fetchall()
conn.close()
print(f"Initialized directories ({len(dirs)}) and DuckDB ({db_path}) with {len(tbls)} tables.")
