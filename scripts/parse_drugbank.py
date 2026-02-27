"""
parse_drugbank.py
Parses the DrugBank vocabulary CSV and creates a clean drug name reference file.

Source: d:\\SCare\\Datasets\\drugbank_all_drugbank_vocabulary.csv\\drugbank vocabulary.csv
Run from: d:\\SCare\\ScriptCare\\
"""

import csv
import json
from pathlib import Path

SRC_CSV  = Path(r"d:\SCare\ScriptCare\data\raw\drugbank\drugbank_vocabulary.csv")
OUT_DIR  = Path(r"d:\SCare\ScriptCare\data\raw\drugbank")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_drugbank(csv_path: Path) -> list[dict]:
    rows = []
    with open(csv_path, newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def build_clean_records(rows: list[dict]) -> list[dict]:
    """Extract drug names and synonyms from DrugBank vocab."""
    clean = []
    seen  = set()

    for row in rows:
        # DrugBank vocabulary columns vary; try common column names
        name_fields = [
            row.get("Common name", ""),
            row.get("Name", ""),
            row.get("Drug Name", ""),
        ]
        synonyms_raw = row.get("Synonyms", "")

        primary = next((n.strip() for n in name_fields if n.strip()), "")
        if not primary:
            continue

        if primary.upper() not in seen:
            seen.add(primary.upper())
            clean.append({
                "name"    : primary,
                "cas"     : row.get("CAS", "").strip(),
                "formula" : row.get("Formula", "").strip(),
                "drugbank_id": row.get("DrugBank ID", "").strip(),
            })

        # Add synonyms as separate entries
        if synonyms_raw:
            for syn in synonyms_raw.split("|"):
                syn = syn.strip()
                if syn and syn.upper() not in seen:
                    seen.add(syn.upper())
                    clean.append({
                        "name"    : syn,
                        "cas"     : row.get("CAS", "").strip(),
                        "formula" : "",
                        "drugbank_id": row.get("DrugBank ID", "").strip(),
                    })

    return clean


def build_name_only_list(records: list[dict]) -> list[str]:
    """Simple sorted list of drug names for quick reference."""
    return sorted({r["name"] for r in records if r["name"]})


def main():
    print("=" * 55)
    print("DrugBank Vocabulary Parser")
    print("=" * 55)

    if not SRC_CSV.exists():
        print(f"[ERROR] Source CSV not found: {SRC_CSV}")
        print("  Run scripts/integrate_datasets.py first.")
        return

    print(f"Loading {SRC_CSV} …")
    raw_rows = load_drugbank(SRC_CSV)
    print(f"  Loaded {len(raw_rows)} rows")

    print("Extracting drug names & synonyms …")
    records = build_clean_records(raw_rows)
    print(f"  → {len(records)} unique entries (incl. synonyms)")

    # Save full clean CSV
    out_csv = OUT_DIR / "drug_names.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "cas", "formula", "drugbank_id"])
        writer.writeheader()
        writer.writerows(records)
    print(f"Saved: {out_csv}")

    # Save name-only JSON list
    names = build_name_only_list(records)
    out_json = OUT_DIR / "drug_names_list.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(names, f, indent=2)
    print(f"Saved: {out_json}  ({len(names)} names)")

    print("\nDone! Next: run scripts/fetch_fda_drugs.py then scripts/merge_drug_databases.py")


if __name__ == "__main__":
    main()
