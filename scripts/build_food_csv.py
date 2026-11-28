"""Builds backend/data/foods.csv from USDA FoodData Central downloads
(public domain, values per 100 g):

  - SR Legacy: ~7,800 basic foods and ingredients ("eggs, raw")
  - Survey (FNDDS): ~5,400 foods as people eat them, incl. mixed dishes
    ("chicken curry", "rice, fried, nfs", sandwiches, takeaway)

    python scripts/build_food_csv.py path/to/sr_legacy.zip path/to/survey_fndds.zip

`kind` is "ingredient" or "dish"; nutrition_category uses the same 7
labels as the DistilBERT classifier.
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
    # The Survey (FNDDS) download uses the older nutrient numbers instead.
    "208": "calories", "203": "protein", "205": "carbs",
    "204": "fat", "291": "fiber", "269": "sugar",
}
FIELDS = ["name", "calories", "protein", "carbs", "fat", "fiber", "sugar", "nutrition_category", "kind"]


def category(n):
    if n["protein"] >= 20: return "high_protein"
    if n["fat"] >= 20: return "high_fat"
    if n["sugar"] >= 15: return "high_sugar"
    if n["fiber"] >= 6: return "high_fiber"
    if n["carbs"] >= 50: return "high_carbohydrate"
    if n["calories"] <= 80: return "low_calorie"
    return "balanced"


def read_zip(zip_path):
    """{fdc_id: (name, {nutrient: value})} for one FoodData Central zip."""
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
    return {i: (n, values.get(i, {})) for i, n in names.items()}


def main(zip_paths, out=Path(__file__).resolve().parent.parent / "backend" / "data" / "foods.csv"):
    foods = {}  # lower-cased name -> row (first source wins on duplicates)
    for zip_path in zip_paths:
        kind = "dish" if "survey" in Path(zip_path).name.lower() or "fndds" in Path(zip_path).name.lower() else "ingredient"
        for name, v in read_zip(zip_path).values():
            if "calories" not in v:
                continue
            n = {k: round(v.get(k, 0.0), 1) for k in NUTRIENTS.values()}
            foods.setdefault(name.lower(), {"name": name.lower(), **n,
                                            "nutrition_category": category(n), "kind": kind})
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for key in sorted(foods):
            w.writerow(foods[key])
    kinds = defaultdict(int)
    for r in foods.values():
        kinds[r["kind"]] += 1
    print(f"wrote {len(foods)} foods to {out} ({dict(kinds)})")


if __name__ == "__main__":
    main(sys.argv[1:])
