"""
fetch_fda_drugs.py
Downloads FDA-approved drug names via OpenFDA API and saves clean reference files.

API Key: i0JHO7TTZmMwAHMcAIqZQLd61H8bdyQE3iVPMraP
Run from: d:\\SCare\\ScriptCare\\
"""

import json
import csv
import time
import requests
from pathlib import Path

# ── Config ───────────────────────────────────────────────────────────────────
FDA_API_KEY = "i0JHO7TTZmMwAHMcAIqZQLd61H8bdyQE3iVPMraP"
FDA_BASE    = "https://api.fda.gov"
OUT_DIR     = Path(r"d:\SCare\ScriptCare\data\raw\openfda")
OUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "ScriptCare-Research/1.0"}


# ── Helper ───────────────────────────────────────────────────────────────────
def fda_get(endpoint: str, params: dict) -> dict | None:
    params["api_key"] = FDA_API_KEY
    url = f"{FDA_BASE}{endpoint}"
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 429:
            print("[RATE LIMIT] waiting 60s …")
            time.sleep(60)
            return fda_get(endpoint, {k: v for k, v in params.items() if k != "api_key"})
        else:
            print(f"[HTTP {resp.status_code}] {resp.text[:200]}")
            return None
    except Exception as e:
        print(f"[ERROR] {e}")
        return None


# ── 1. Fetch generic names (count endpoint) ──────────────────────────────────
def fetch_generic_names(limit=1000) -> list[str]:
    print("[1/4] Fetching generic drug names …")
    data = fda_get("/drug/label.json", {"count": "openfda.generic_name.exact", "limit": limit})
    if not data:
        return []
    names = [item["term"] for item in data.get("results", [])]
    print(f"      → {len(names)} generic names")
    return names


# ── 2. Fetch brand names (count endpoint) ────────────────────────────────────
def fetch_brand_names(limit=1000) -> list[str]:
    print("[2/4] Fetching brand drug names …")
    data = fda_get("/drug/label.json", {"count": "openfda.brand_name.exact", "limit": limit})
    if not data:
        return []
    names = [item["term"] for item in data.get("results", [])]
    print(f"      → {len(names)} brand names")
    return names


# ── 3. Fetch NDC product details (paginated) ─────────────────────────────────
def fetch_ndc_products(total=5000) -> list[dict]:
    print("[3/4] Fetching NDC product records …")
    records = []
    limit = 100
    skip = 0
    while len(records) < total:
        data = fda_get("/drug/ndc.json", {"limit": limit, "skip": skip})
        if not data or not data.get("results"):
            break
        batch = data["results"]
        records.extend(batch)
        skip += limit
        print(f"      fetched {len(records)} …", end="\r")
        time.sleep(0.5)   # be polite to API
    print(f"\n      → {len(records)} NDC records")
    return records


# ── 4. Build clean drug name list ────────────────────────────────────────────
def build_clean_csv(generic: list[str], brand: list[str], ndc: list[dict]) -> list[dict]:
    seen = set()
    rows = []

    for name in generic:
        key = name.strip().upper()
        if key and key not in seen:
            seen.add(key)
            rows.append({"type": "generic", "name": name.strip(), "brand": "", "manufacturer": ""})

    for name in brand:
        key = name.strip().upper()
        if key and key not in seen:
            seen.add(key)
            rows.append({"type": "brand", "name": name.strip(), "brand": "", "manufacturer": ""})

    for rec in ndc:
        generic_n = rec.get("generic_name", "").strip()
        brand_n   = rec.get("brand_name", "").strip()
        manuf     = rec.get("labeler_name", "").strip()

        for val, typ in [(generic_n, "generic"), (brand_n, "brand")]:
            key = val.upper()
            if val and key not in seen:
                seen.add(key)
                rows.append({"type": typ, "name": val, "brand": brand_n, "manufacturer": manuf})

    return rows


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    print("=" * 55)
    print("OpenFDA Drug Database Downloader")
    print("=" * 55)

    generic = fetch_generic_names(limit=1000)
    time.sleep(1)
    brand   = fetch_brand_names(limit=1000)
    time.sleep(1)
    ndc     = fetch_ndc_products(total=3000)

    # Raw JSON dump
    raw_path = OUT_DIR / "drugs_raw.json"
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({"generic_names": generic, "brand_names": brand, "ndc_records": ndc}, f, indent=2)
    print(f"\n[4/4] Saved raw JSON → {raw_path}")

    # Clean CSV
    rows = build_clean_csv(generic, brand, ndc)
    csv_path = OUT_DIR / "drug_names_clean.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["type", "name", "brand", "manufacturer"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"      Saved clean CSV  → {csv_path}  ({len(rows)} unique entries)")

    # Summary
    print("\n── Summary ──")
    print(f"  Generic names : {len(generic)}")
    print(f"  Brand names   : {len(brand)}")
    print(f"  NDC records   : {len(ndc)}")
    print(f"  Total unique  : {len(rows)}")
    print("\nDone! Next: run scripts/parse_drugbank.py")


if __name__ == "__main__":
    main()
