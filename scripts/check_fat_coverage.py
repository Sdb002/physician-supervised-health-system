"""How far the food tables could supply saturated fat and cholesterol: a
feasibility check, not a data change (the food table carries neither).

For each food of data/food/bd_food.csv, where a value could come from:

  own                 the row's own table reports it under the row's own code:
                      FCTB 2013 Annex 2 ("Fatty acids of selected foods",
                      FASAT) for an FCTB row, IFCT 2017's saturated fatty acids
                      or cholesterol for an IFCT row, USDA SR28 for a USDA row;
  plant (zero)        cholesterol only: a plant food has none;
  IFCT same species   an IFCT 2017 row of the same species (scientific name,
                      genus and species) reports it;
  USDA same species   an SR28 food with that scientific name (FOOD_DES SciName)
                      reports it;
  none                no match. A same-species match is a candidate, not a
                      value: the food's form (raw, dried, cooked) and portion
                      still have to be checked by hand before one is used.

Writes thesis/results/fat_coverage_by_food.csv (one row per food) and
thesis/results/fat_coverage_summary.csv (the counts, and for the recipes the
share of each recipe's fat whose ingredient has a saturated-fat source).

Usage (the PDF of scripts/extract_fctb.py and the downloads of
scripts/extract_folate.py):
  .venv\\Scripts\\python.exe scripts\\check_fat_coverage.py FCTB_PDF IFCT_COMPOSITIONS_CSV SR28_DIR
"""

import csv
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_fctb import _CODE, _words  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FOODS = PROJECT_ROOT / "data" / "food" / "bd_food.csv"
RAW = PROJECT_ROOT / "data" / "food" / "raw" / "Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv"
INGREDIENTS = PROJECT_ROOT / "data" / "recipe" / "recipe_ingredients.csv"
RESULTS = PROJECT_ROOT / "thesis" / "results"

ANIMAL_GROUPS = {"fish", "meat", "egg", "dairy"}
ANIMAL_WORDS = ("ghee", "butter", "lard", "cream", "khoa", "paneer")
LEVELS = ["own", "plant (zero)", "IFCT same species", "USDA same species", "none"]


def _read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _species(name: str) -> str:
    words = [w for w in re.sub(r"[^a-z ]", " ", (name or "").lower()).split()
             if w not in ("var", "l", "linn", "sp", "spp")]
    return " ".join(words[:2]) if len(words) >= 2 else ""


def fctb_fatty_acid_codes(pdf_path: Path) -> set[str]:
    """The FCTB codes listed in Annex 2 (the pages whose header has FASAT)."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(str(pdf_path))
    codes = set()
    for number in range(len(pdf)):
        page = pdf[number]
        if "FASAT" not in re.sub(r"\s+", "", page.get_textpage().get_text_range()):
            continue
        codes.update(w["s"] for w in _words(page) if _CODE.match(w["s"]))
    return codes


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    fctb_fat = fctb_fatty_acid_codes(Path(argv[1]))
    ifct = _read(Path(argv[2]))
    sr28 = Path(argv[3])

    def reported(value: str) -> bool:
        return bool((value or "").strip())

    ifct_by_code = {r["code"]: r for r in ifct}
    ifct_by_species = defaultdict(list)
    for row in ifct:
        for part in re.split(r"[;,/&]| and ", row["scie"] or ""):
            if _species(part):
                ifct_by_species[_species(part)].append(row)
    sci = {}
    with open(sr28 / "FOOD_DES.txt", encoding="latin-1") as f:
        for line in f:
            fields = [x.strip("~") for x in line.rstrip("\r\n").split("^")]
            sci[fields[0]] = fields[9]
    usda = defaultdict(set)
    with open(sr28 / "NUT_DATA.txt", encoding="latin-1") as f:
        for line in f:
            fields = line.split("^", 3)
            if fields[1].strip("~") in ("606", "601"):
                usda[fields[0].strip("~")].add(fields[1].strip("~"))
    usda_by_species = defaultdict(list)
    for ndb, name in sci.items():
        if _species(name):
            usda_by_species[_species(name)].append(ndb)

    raw = {f"F{int(r['No.']):03d}": r for r in _read(RAW)}
    foods = _read(FOODS)
    rows = []
    for food in foods:
        source = raw[food["food_id"]]
        table, code = source["Source"].strip(), source["Source Ref"].strip()
        species = _species(source["Scientific Name"])
        animal = (food["food_group"] in ANIMAL_GROUPS
                  or any(w in food["name_en"].lower() for w in ANIMAL_WORDS))
        found = {}
        for key, ifct_column, usda_number in (("sfa", "fasat", "606"), ("chol", "cholc", "601")):
            level = "none"
            if table == "FCTB 2013" and key == "sfa" and code in fctb_fat:
                level = "own"
            elif table == "IFCT 2017" and reported(ifct_by_code.get(code, {}).get(ifct_column)):
                level = "own"
            elif table == "USDA SR Legacy":
                level = "own"  # SR28 reports both for its spices and herbs
            if level == "none" and key == "chol" and not animal:
                level = "plant (zero)"
            if level == "none" and species:
                if any(reported(r.get(ifct_column)) for r in ifct_by_species.get(species, [])):
                    level = "IFCT same species"
                elif any(usda_number in usda[n] for n in usda_by_species.get(species, [])):
                    level = "USDA same species"
            found[key] = level
        rows.append({"food_id": food["food_id"], "name_en": food["name_en"],
                     "food_group": food["food_group"], "fat_g": food["fat_g"],
                     "bangladeshi": "bangladeshi" in food["tags"].split("|"),
                     "animal": animal, "sfa_source": found["sfa"], "chol_source": found["chol"]})

    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "fat_coverage_by_food.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary = []
    for scope, chosen in (("all foods", rows),
                          ("bangladeshi pool", [r for r in rows if r["bangladeshi"]]),
                          ("fat >= 3 g/100 g", [r for r in rows if float(r["fat_g"] or 0) >= 3]),
                          ("animal foods", [r for r in rows if r["animal"]])):
        for key in ("sfa", "chol"):
            counts = Counter(r[f"{key}_source"] for r in chosen)
            for level in LEVELS:
                if counts[level]:
                    summary.append({"scope": scope, "measure": f"{key} foods: {level}",
                                    "value": counts[level], "of": len(chosen)})

    by_id = {r["food_id"]: r for r in rows}
    fat = defaultdict(lambda: [0.0, 0.0])
    for ingredient in _read(INGREDIENTS):
        food = by_id[ingredient["food_id"]]
        grams = float(ingredient["qty_g"] or 0) * float(food["fat_g"] or 0) / 100
        fat[ingredient["recipe_id"]][0] += grams
        if food["sfa_source"] != "none":
            fat[ingredient["recipe_id"]][1] += grams
    shares = [covered / total for total, covered in fat.values() if total > 0]
    summary += [
        {"scope": "recipes", "measure": "median share of a recipe's fat with an sfa source",
         "value": round(statistics.median(shares), 3), "of": len(shares)},
        {"scope": "recipes", "measure": "recipes with >= 95% of their fat covered",
         "value": sum(s >= 0.95 for s in shares), "of": len(shares)},
    ]
    with open(RESULTS / "fat_coverage_summary.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["scope", "measure", "value", "of"])
        writer.writeheader()
        writer.writerows(summary)
    for line in summary:
        print(f"{line['scope']:>18} | {line['measure']}: {line['value']} of {line['of']}")
    print(f"FCTB Annex 2 foods: {len(fctb_fat)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
