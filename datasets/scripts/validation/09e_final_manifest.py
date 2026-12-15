"""
KrishiWise Phase 6 — Final Report Manifest Generator (Task 5)
Script: 09e_final_manifest.py
Generates phase_6_final_manifest.csv LAST, excluding itself from its own hash inventory,
and verifies every listed file exists and matches its recorded SHA-256 hash.
"""
import hashlib
import os
import pandas as pd


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REPORTS = os.path.join(BASE, "reports", "phase6")
MANIFEST_PATH = os.path.join(REPORTS, "phase_6_final_manifest.csv")

rows = []
for fn in sorted(os.listdir(REPORTS)):
    if fn == "phase_6_final_manifest.csv":
        continue
    fp = os.path.join(REPORTS, fn)
    if os.path.isfile(fp):
        rows.append([fn, fp, sha256_file(fp), os.path.getsize(fp)])

df = pd.DataFrame(rows, columns=["Report_File", "File_Path", "SHA256_Hash", "Size_Bytes"])
df.to_csv(MANIFEST_PATH, index=False)

# Verify every listed file exists and matches its recorded SHA-256
df_back = pd.read_csv(MANIFEST_PATH)
for _, r in df_back.iterrows():
    assert os.path.exists(r["File_Path"]), f"Missing manifest file: {r['File_Path']}"
    assert sha256_file(r["File_Path"]) == r["SHA256_Hash"], f"Hash mismatch: {r['File_Path']}"

print(f"09e_final_manifest.py COMPLETE! Verified {len(df_back)} report files (self-excluded).")
