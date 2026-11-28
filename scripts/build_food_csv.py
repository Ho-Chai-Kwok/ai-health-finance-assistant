"""Builds backend/data/foods.csv from the USDA FoodData Central "SR Legacy"
download (public domain, ~7,800 foods, values per 100 g).

    python scripts/build_food_csv.py path/to/FoodData_Central_sr_legacy_food_csv_*.zip

nutrition_category uses the same 7 labels as the DistilBERT classifier.
"""
import csv
import io
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

NUTRIENTS = {  # FoodData Central nutrient ids
    "1008": "calories",  # Energy (kcal)
    "1003": "protein",
    "1005": "carbs",     # Carbohydrate, by difference
    "1004": "fat",       # Total lipid
    "1079": "fiber",
    "2000": "sugar",     # Sugars, total
}
FIELDS = ["name", "calories", "protein", "carbs", "fat", "fiber", "sugar", "nutrition_category"]


def category(n):
    if n["protein"] >= 20: return "high_protein"
    if n["fat"] >= 20: return "high_fat"
    if n["sugar"] >= 15: return "high_sugar"
    if n["fiber"] >= 6: return "high_fiber"
    if n["carbs"] >= 50: return "high_carbohydrate"
    if n["calories"] <= 80: return "low_calorie"
    return "balanced"


def main(zip_path, out=Path(__file__).resolve().parent.parent / "backend" / "data" / "foods.csv"):
    with zipfile.ZipFile(zip_path) as z:
        def rows(suffix):
            name = next(n for n in z.namelist() if n.endswith(suffix))
            return csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8"))

        names = {r["fdc_id"]: r["description"] for r in rows("/food.csv")}
        values = defaultdict(dict)
        for r in rows("/food_nutrient.csv"):
            key = NUTRIENTS.get(r["nutrient_id"])
            if key:
                values[r["fdc_id"]][key] = float(r["amount"] or 0)

    out.parent.mkdir(parents=True, exist_ok=True)
    kept = 0
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for fdc_id, name in sorted(names.items(), key=lambda kv: kv[1].lower()):
            v = values.get(fdc_id, {})
            if "calories" not in v:
                continue
            n = {k: round(v.get(k, 0.0), 1) for k in NUTRIENTS.values()}
            w.writerow({"name": name.lower(), **n, "nutrition_category": category(n)})
            kept += 1
    print(f"wrote {kept} foods to {out}")


if __name__ == "__main__":
    main(sys.argv[1])
