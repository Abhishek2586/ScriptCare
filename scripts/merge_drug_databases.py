"""
merge_drug_databases.py
Merges DrugBank + OpenFDA drug name lists into a single unified reference database.
Run from: d:\\SCare\\ScriptCare\\
"""

import csv
import json
from pathlib import Path

DRUGBANK_CSV = Path(r"d:\SCare\ScriptCare\data\raw\drugbank\drug_names.csv")
FDA_CSV      = Path(r"d:\SCare\ScriptCare\data\raw\openfda\drug_names_clean.csv")
OUT_DIR      = Path(r"d:\SCare\ScriptCare\data\raw")
MERGED_CSV   = OUT_DIR / "drug_reference_db.csv"
MERGED_JSON  = OUT_DIR / "drug_names_all.json"


def load_csv_names(path: Path, name_col: str = "name") -> set[str]:
    if not path.exists():
        print(f"[WARN] Not found: {path}")
        return set()
    names = set()
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            n = row.get(name_col, "").strip()
            if n:
                names.add(n)
    return names


def main():
    print("=" * 55)
    print("Drug Database Merger")
    print("=" * 55)

    db_names  = load_csv_names(DRUGBANK_CSV, "name")
    fda_names = load_csv_names(FDA_CSV, "name")

    print(f"DrugBank entries : {len(db_names)}")
    print(f"FDA entries      : {len(fda_names)}")

    merged = sorted(db_names | fda_names, key=str.casefold)
    print(f"Merged unique    : {len(merged)}")

    # Save CSV
    with open(MERGED_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["drug_name"])
        for name in merged:
            writer.writerow([name])
    print(f"Saved: {MERGED_CSV}")

    # Save JSON (flat list for synthetic generator)
    with open(MERGED_JSON, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2)
    print(f"Saved: {MERGED_JSON}  ({len(merged)} entries)")

    # Top 500 most common (just alphabetical for now, sorted)
    top500_path = OUT_DIR / "drug_names_top500.json"
    with open(top500_path, "w", encoding="utf-8") as f:
        json.dump(merged[:500], f, indent=2)
    print(f"Saved: {top500_path}  (first 500 for synthetic generation)")

    print("\nDone!")


if __name__ == "__main__":
    main()
