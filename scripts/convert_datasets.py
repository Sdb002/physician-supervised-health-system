"""Convert the raw food, recipe and exercise datasets into the app's canonical CSVs.

Inputs (raw exports — never hand-edited; every change to a source value is a
documented, logged correction below):
  data/food/raw/Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv
      700 foods, per 100 g edible portion, compiled from FCTB 2013 (381 rows),
      IFCT 2017 (294), USDA SR Legacy (23) and literature (2).
  data/food/raw/fctb_printed.csv
      what FCTB 2013 itself prints for each of its 381 foods, read from the
      book (written by scripts/extract_fctb.py); see correction 7.
  data/food/raw/folate_sources.csv
      the folate each of those tables reports, by its own food code, which
      the compiled file left out (written by scripts/extract_folate.py).
  data/recipe/raw/bd_recipes_250.csv, bd_recipe_ingredients_250.csv,
  bd_recipe_steps_250.csv
      Verbatim CSV exports of the Recipes / Ingredients / Steps sheets of
      data/recipe/raw/Bangladeshi_Recipe_Dataset_250.xlsx (the master workbook,
      which also holds the method, Sources, retention/yield factor tables and
      the FCTB cooked-dish benchmark). Each ingredient's food_no is the No. of
      a row in the food file above.
  data/lifestyle/raw/exercise_safety_dataset.csv
      408 exercises from 88 cited sources (NHS, AAOS OrthoInfo, NIA, ACE,
      the 2024 Compendium...), each rated safe / modify / avoid for 12 body
      regions and five conditions, with dose, method, an easier version,
      safety notes and a demonstration video. Read with
  data/reference/exercise_met.yaml
      the 2024 Compendium MET of each exercise that has one.
  data/lifestyle/raw/exercise_names_bn.csv
      a Bangla name for each exercise, written for this project (2026-11-21;
      not reviewed by a native-speaking clinician), keyed by exercise_id and
      checked against the English name.

Outputs:
  data/food/bd_food.csv                schema: data/food/schema.md
  data/food/corrections_log.csv        every source cell this script changed
  data/recipe/recipes.csv              schema: data/recipe/schema.md
  data/recipe/recipe_ingredients.csv
  data/recipe/recipe_steps.csv
  data/lifestyle/exercises.csv         schema: data/lifestyle/schema.md

Run from the project root:  .venv\\Scripts\\python.exe scripts\\convert_datasets.py
then validate:              .venv\\Scripts\\python.exe scripts\\validate_datasets.py

Conversion decisions (documented so they can be audited/revised):
- IDs: food_id = "F" + the source No. zero-padded (F001-F700), so every food
  traces back to its source row and to the recipe workbook's food_no.
  recipe_id keeps the source id (BDR-001..BDR-250).
- Blank (not reported) and "Tr" (trace) become 0.0 — conservative for
  ranking: a food earns no credit for an unmeasured nutrient. The column
  not_reported (engine 0.18.0) names the nutrients of a food that no source
  gives, so an unknown can be told from a measured zero.
- Values FCTB prints in brackets ("alternative analytical method or low
  quality", e.g. mola's vitamin A [2680]) are kept, without the brackets.
- folate_ug is the folate the row's own table reports for its code
  (data/food/raw/folate_sources.csv): FCTB 2013's "Folate" column (296 of its
  381 foods), IFCT 2017's total folates, and USDA SR28's folate
  DFE for the USDA rows. FCTB and IFCT give total food folate, which is the
  same number in ug DFE for a food without added folic acid (IOM 1998). No
  value is borrowed from another food or table; the two literature rows and
  the FCTB foods without one stay at 0.
- The 28 IFCT 2017 cultivar rows (Brinjal-1..21, Chillies, green-1..7) are
  left out: they are one food each for a recommender, already covered by
  FCTB rows (F089 brinjal, F124 green chilli) and IFCT's own all-varieties
  mean (F288), and no recipe uses them.
- Names: FCTB's "*" cooked-dish marker is dropped ("Lentil, boiled* (without
  salt)" -> "Lentil, boiled (without salt)"). name_bn is the Bangla-script name
  where the source has one, otherwise the Roman transliteration.
- food_group comes from the source Category (Leafy Vegetables and Roots &
  Tubers -> vegetable; Nuts & Seeds and Beverages -> other). In Sugars &
  Miscellaneous only sugar, honey, jaggery and sugarcane juice are "sweet";
  salt, baking powder, betel leaves and toddy are "other".
- Tags are derived, not hand-curated. Thresholds per 100 g:
    iron_rich       iron_mg      >= 3
    calcium_rich    calcium_mg   >= 120     (15% of 800 mg NRV)
    potassium_rich  potassium_mg >= 300     (15% of 2000 mg NRV)
    high_sodium     sodium_mg    >= 400     (~FDA "high": 20% of 2300 mg DV);
                    also a dried fish whose sodium no source reports (F457):
                    dried fish is often salted, so an unknown is not read as low
    high_fat        fat_g        >= 17.5    (UK FSA traffic-light "high")
    high_fiber      fiber_g      >= 6       (EU "high fibre" claim)
    high_protein    protein_g    >= 10
    lean            fish/meat with protein_g >= 15 and fat_g <= 5
  Group/category tags: leafy_green, fruit, dairy, oil, probiotic (yogurt/doi
  by name), high_sugar (sweet group, sugary beverages, sweetened condensed
  milk). Two tags are new with this dataset:
    added_sugar      the foods the recipe workbook classes as added sugar
                     (sugar, honey, jaggery x3, sweetened condensed milk);
                     src/diet/recipe.py uses it for the WHO 10%-of-energy
                     free-sugars rule on recipes
    brewed_beverage  tea and coffee *powder*: dry concentrates brewed from a
                     few grams, so their per-100 g values (6040 mg potassium
                     for tea powder) say nothing about a cup. The recommender
                     label penalizes them like spices.
    bangladeshi      listed in the Food Composition Table for Bangladesh 2013
                     or used in a household recipe of the recipe dataset. Only
                     these are recommended on their own (top foods, meal
                     plan): the IFCT/USDA rows were compiled to fill nutrient
                     gaps and include foods rarely eaten in Bangladesh (Indian
                     millets, marine fish, offal). Every row still supplies
                     recipe nutrients and stays in the physician's plan editor.

Corrections — each one fixes a source value that is demonstrably wrong; all
are written cell by cell to data/food/corrections_log.csv. Correction 7 runs
first and settles every value FCTB prints; 1, 3, 4 and 6 only reach cells that
FCTB leaves blank (CorrectionLog.set stops the run otherwise):
 7. FCTB's own values restored (engine 0.18.0). FCTB prints each food in three
    tables (energy and macronutrients, minerals, vitamins). The compiled file
    had dropped a food's row of a table when one of its cells is blank (mola
    lost 767 mg of calcium because its copper is blank) and 22 complete
    mineral rows too, 13 of them on one page. Some of what it dropped it
    filled from IFCT 2017: hog plum's vitamin C read 2.26 mg, the European
    plum's, instead of 77. Two rows were garbled (dried lotus seeds shifted by
    a column, bay leaf a row of 1s). Every FCTB row now has what the book
    prints under its code (data/food/raw/fctb_printed.csv), whatever the
    compiled file said. Until 0.18.0 corrections 1 and 4 repaired ten of
    these rows one by one, some with values from other tables.
 1. Wrong-food gap fills reverted to "not reported". The source filled gaps of
    FCTB from IFCT 2017 rows of a *different food*, matched on the English
    name: amaranth stem from amaranth seed, bel (FCTB "Wood apple", Aegle
    marmelos) from IFCT's "Wood apple", which is kodbel (Limonia acidissima),
    hog plum (Spondias pinnata) from plum (Prunus domestica), dried fesha
    (Setipinna phasa) from fresh Indian anchovy (Stolephorus indicus), bacha
    (Eutropiichthys vacha) from a sea catfish (Tachysurus thalassinus) and
    gold-spot mullet (Liza parsia) from grey mullet (Mugil cephalus). The
    species of all 14 fills that reach a cell FCTB leaves blank were compared
    (engine 0.18.0); the other eight are the same species and stay, named in
    the row's source.
 2. IFCT vitamin A stored as beta-carotene. For every IFCT plant row the
    source's "Vit A (ug RAE)" equals its beta-carotene-equivalent column
    (120/120 rows), i.e. the /12 retinol-activity conversion was never applied
    — for 73 of those rows the stored "RAE" would need more beta-carotene than
    the food's total carotenoids, which is impossible. FCTB rows are correct
    (RAE = beta-carotene eq / 12). Fixed by RAE = beta-carotene eq / 12. Dairy
    rows (khoa, paneer) are left alone: their retinol cannot be reconstructed.
 3. The same unconverted IFCT value reached FCTB rows through gap fills that
    list "Vit A" (e.g. boiled orange sweet potato: 5,376 vs 719 raw). Fixed
    from the row's own beta-carotene eq / 12 when it has one, else the filled
    value / 12.
 4. Cells FCTB leaves blank for two small fish take a cited analysis of the
    same species from Bangladesh (see CITED_VALUES): zinc, sodium, potassium
    and vitamin A of kajuli (F454, Ailia coila) and vitamin A of meni (F517,
    Nandus nandus). (Until engine 0.18.0 this correction held USDA values for
    spinach, chicken breast, lotus seeds and amaranth leaves and an earlier
    export's for bay leaf; FCTB prints all of them.)
 5. Missing energy computed with FCTB's own Atwater formula
    (4 x protein + 9 x fat + 4 x carbohydrate + 2 x fibre) where the macros
    exist: 8 IFCT oils ("energy not reported by IFCT for pure oils") and
    nigella seed. Five USDA dried herbs have no macros and stay at 0 kcal.
 6. Values of the same species, at the row's own water content (see
    SAME_SPECIES_BY_WATER): value x (100 - water of the row) / (100 - water
    of the donor), the dry-matter conversion of the FAO/INFOODS Guidelines
    for Converting Units, Denominators and Expressions (version 1.0, 2012).
    Drying removes water, not minerals, so a mineral FCTB leaves blank for a
    dried fish is taken from its fresh row of the same fish: zinc and sodium of
    dried fesha and dried finescale razorbelly minnow, all five of dried silver
    pomfret, which has no mineral values. Fesha is the check: the same
    conversion gives the potassium, magnesium, phosphorus and copper FCTB
    prints for the dried fish to within 1%, calcium within 5%, though its iron
    is 18.0 mg beside 6.4. The ash says the samples were not salted: 10.7 g
    converted beside 11.9 g printed for fesha, 12.8 beside 13.4 for the
    minnow, 5.0 beside 3.8 for the pomfret; salted shutki would carry far more
    sodium. Bel takes the vitamin A of IFCT's bael fruit (the same species).

Exercises — every source row is kept and keeps its id (EX001-EX469, with the
source's own gaps), so each one traces back to its row:
- category: aerobic/cardio -> aerobic; strength and pelvic floor -> strength
  (pelvic floor training is resistance training of those muscles, NHS);
  flexibility/stretching and mobility/range-of-motion -> flexibility (ACSM's
  flexibility component is range of motion); balance -> balance (ACSM's
  neuromotor component); breathing/relaxation -> breathing, which the
  prescription does not plan. exercise_type keeps the source value.
- MET and intensity come from data/reference/exercise_met.yaml; an entry the
  row itself states ("Compendium: 5.0 MET") must still be stated there, or
  the conversion stops. intensity_level is the MET band (light < 3, moderate
  3-5.9, vigorous >= 6); rows with no MET have neither.
- condition_reasons is split on its "P: / H: / D: / A: / K:" prefixes into one
  note per condition (pregnancy, hypertension, diabetes, anemia, knee
  osteoarthritis); text before the first prefix is note_general. modify_for
  lists the conditions rated "modify".
- contra_tags are what the safety gate excludes on (contraindications.yaml):
    avoid_<condition>     the row rates that condition "avoid"
    supine_position       its pregnancy note says the exercise is done lying
                          on the back ("lying flat on the back should be kept
                          to a few minutes in later pregnancy" and the like),
                          which the pregnancy rule already excluded
    not_for_older_adults  older_adult_suitable = no
    female_only / male_only  sex_suitability
    injury_<region>       the row rates an injury at that body region "avoid"
                          (engine 0.16.0; contraindications.yaml `injuries`)
- traits are what the ranking reads (src/lifestyle/ranking.py), each derived
  from a column or the wording of a note:
    pelvic_floor           exercise_type pelvic floor
    pregnancy_recommended  the pregnancy note recommends or encourages it, or
                           names the pregnancy guide or workout it comes from
    knee_oa_strengthening  a strength exercise for the quadriceps or the hip
                           abductors, or one whose knee note cites OARSI/NICE
                           (OARSI 2019: muscle strengthening is core treatment)
    high_impact / low_impact  the knee note says so
    post_meal              the diabetes note suggests it after meals
    isometric_hold         the hypertension note is about a held position
                           ("isometric", "15-s hold", "short holds")
    falls_prevention       from a falls-prevention programme (Otago, the NHS
                           Wales falls-prevention leaflet)
    seated                 done sitting on a chair
- injury_avoid / injury_modify list the body regions rated avoid / modify
  (inj_none is "safe" on every row and is dropped). Since engine 0.16.0 the
  patient record holds injured regions: an "avoid" is also the contra tag
  injury_<region>, which the gate excludes; a "modify" is read by the ranking
  and the plan (src/lifestyle/ranking.py).
- name_bn comes from data/lifestyle/raw/exercise_names_bn.csv (the source has
  no Bangla names). The conversion stops if that file's English name for an
  id differs from the source's, so a renamed or renumbered exercise cannot
  keep another one's Bangla name.
- One cell is cleared: EX094's youtube_note repeats its youtube_match
  ("exact").
"""

import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from ruamel.yaml import YAML

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# the dose line a patient reads, worked out as the engine does
from src.lifestyle.exercise_db import patient_dose_text  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FOOD_RAW = PROJECT_ROOT / "data" / "food" / "raw" / "Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv"
RECIPE_RAW = PROJECT_ROOT / "data" / "recipe" / "raw"
EXERCISE_RAW = PROJECT_ROOT / "data" / "lifestyle" / "raw" / "exercise_safety_dataset.csv"
EXERCISE_MET = PROJECT_ROOT / "data" / "reference" / "exercise_met.yaml"
EXERCISE_NAMES_BN = PROJECT_ROOT / "data" / "lifestyle" / "raw" / "exercise_names_bn.csv"
# Bangla for what a patient reads: the exercise instructions (dose line,
# how to, easier version, take care, the notes for a condition it is rated
# "modify" for) and the recipe steps. English -> Bangla, written for this
# project and not yet reviewed (see the schema.md files)
EXERCISE_TEXT_BN = PROJECT_ROOT / "data" / "lifestyle" / "raw" / "exercise_text_bn.csv"
RECIPE_STEPS_BN = PROJECT_ROOT / "data" / "recipe" / "raw" / "recipe_steps_bn.csv"
FOOD_OUT = PROJECT_ROOT / "data" / "food" / "bd_food.csv"
CORRECTIONS_OUT = PROJECT_ROOT / "data" / "food" / "corrections_log.csv"
RECIPES_OUT = PROJECT_ROOT / "data" / "recipe" / "recipes.csv"
INGREDIENTS_OUT = PROJECT_ROOT / "data" / "recipe" / "recipe_ingredients.csv"
STEPS_OUT = PROJECT_ROOT / "data" / "recipe" / "recipe_steps.csv"
EXERCISES_OUT = PROJECT_ROOT / "data" / "lifestyle" / "exercises.csv"

RECIPE_SOURCE = "Bangladeshi Recipe Dataset 250, v2 (2026-09-27)"

# raw header -> canonical nutrient column (per 100 g edible portion)
NUTRIENT_MAP = {
    "Energy (kcal)": "kcal",
    "Protein (g)": "protein_g",
    "Carbohydrate (g)": "carb_g",
    "Fat (g)": "fat_g",
    "Dietary Fibre (g)": "fiber_g",
    "Iron (mg)": "iron_mg",
    "Calcium (mg)": "calcium_mg",
    "Zinc (mg)": "zinc_mg",
    "Vit A (ug RAE)": "vit_a_ug",
    "Vit C (mg)": "vit_c_mg",
    "Sodium (mg)": "sodium_mg",
    "Potassium (mg)": "potassium_mg",
}
BETA_CAROTENE = "Beta-Carotene Eq (ug)"
VIT_A = "Vit A (ug RAE)"

FOOD_COLUMNS = [
    "food_id", "name_en", "name_bn", "food_group",
    "kcal", "protein_g", "carb_g", "fat_g", "fiber_g",
    "iron_mg", "calcium_mg", "zinc_mg", "folate_ug",
    "vit_a_ug", "vit_c_mg", "sodium_mg", "potassium_mg",
    "not_reported", "tags", "source",
]

CATEGORY_GROUPS = {
    "Cereals & Grains": "grain",
    "Pulses & Legumes": "legume",
    "Vegetables": "vegetable",
    "Leafy Vegetables": "vegetable",
    "Roots & Tubers": "vegetable",
    "Nuts & Seeds": "other",
    "Spices & Herbs": "spice",
    "Fruits": "fruit",
    "Fish & Shellfish": "fish",
    "Meat & Poultry": "meat",
    "Eggs": "egg",
    "Milk & Dairy": "dairy",
    "Oils & Fats": "oil",
    "Beverages": "other",
    "Sugars & Miscellaneous": "other",  # sweet only for SWEET_FOODS below
}
PLANT_CATEGORIES = {
    "Cereals & Grains", "Pulses & Legumes", "Vegetables", "Leafy Vegetables",
    "Roots & Tubers", "Nuts & Seeds", "Spices & Herbs", "Fruits",
}
# Sugars & Miscellaneous rows that are sugars (the rest is salt, baking
# powder, betel leaves, toddy). By source No.
SWEET_FOODS = {693, 694, 695, 696, 698, 699}
# the recipe workbook's is_added_sugar classification (Foods_Source sheet)
ADDED_SUGAR_FOODS = {655, 693, 694, 695, 696, 698}
BREWED_BEVERAGE_FOODS = {683, 689}  # coffee powder, tea powder
NAME_FIXES = {696: "Jaggery liquid, date palm"}  # source typo "Jagggery"

# correction 7: FCTB 2013 as printed, one row per food code
FCTB_RAW = PROJECT_ROOT / "data" / "food" / "raw" / "fctb_printed.csv"
FCTB_PAGES = {**dict.fromkeys(["Energy (kcal)", "Protein (g)", "Carbohydrate (g)", "Fat (g)",
                               "Dietary Fibre (g)"], "page_macros"),
              **dict.fromkeys(["Iron (mg)", "Calcium (mg)", "Zinc (mg)", "Sodium (mg)",
                               "Potassium (mg)"], "page_minerals"),
              **dict.fromkeys(["Vit A (ug RAE)", "Vit C (mg)"], "page_vitamins")}

# correction 1: gap fills that came from a different food (source No. -> donor),
# for cells FCTB leaves blank. Species compared with IFCT 2017's own list
WRONG_FOOD_GAP_FILLS = {
    76: "amaranth seed (IFCT 2017 A001)",
    367: "plum (IFCT 2017 E054, Prunus domestica)",
    408: "wood apple, i.e. kodbel (IFCT 2017 E067, Limonia acidissima)",
    412: "fresh Indian anchovy (IFCT 2017 P003, Stolephorus indicus)",
    429: "a sea catfish (IFCT 2017 P009, Tachysurus thalassinus)",
    500: "grey mullet (IFCT 2017 P039, Mugil cephalus)",
}
# correction 6: source No. -> (donor No., raw headers, donor), each donor the
# same species as the row; the values are moved to the row's water content
_MINERALS = ["Calcium (mg)", "Iron (mg)", "Zinc (mg)", "Sodium (mg)", "Potassium (mg)"]
SAME_SPECIES_BY_WATER = {
    408: (346, [VIT_A], "bael fruit (IFCT 2017 E008, Aegle marmelos)"),
    412: (413, ["Zinc (mg)", "Sodium (mg)"], "fresh fesha (FCTB 2013 09_0002, Setipinna phasa)"),
    493: (494, ["Zinc (mg)", "Sodium (mg)"],
          "fresh finescale razorbelly minnow (FCTB 2013 09_0040, Salmophasia phulo)"),
    523: (524, _MINERALS, "fresh silver pomfret, without bones (FCTB 2013 09_0052, Pampus argenteus)"),
}
WATER = "Water (g)"
WATER_CONVERSION = ("dry-matter conversion, FAO/INFOODS Guidelines for Converting Units, "
                    "Denominators and Expressions v1.0 (2012)")
FOLATE_RAW = PROJECT_ROOT / "data" / "food" / "raw" / "folate_sources.csv"
# "Gap Filled" field names -> raw headers
GAP_FIELDS = {
    "Calcium": "Calcium (mg)", "Iron": "Iron (mg)", "Magnesium": "Magnesium (mg)",
    "Phosphorus": "Phosphorus (mg)", "Potassium": "Potassium (mg)",
    "Sodium": "Sodium (mg)", "Zinc": "Zinc (mg)", "Vit A": VIT_A,
    "Thiamin B1": "Thiamin B1 (mg)", "Riboflavin B2": "Riboflavin B2 (mg)",
    "Niacin": "Niacin (mg)", "Vit C": "Vit C (mg)",
}
IFCT_PLANT_DONORS = set("ABCDEFGHIJ")  # IFCT 2017 food-group letters for plant foods

# correction 4: (source No., raw header) -> (value, citation), for cells the
# row's own table leaves blank. Read from the tables of the open-access paper
_BOGARD = "Bogard et al. 2015, J Food Compos Anal 42:120-133"
CITED_VALUES = {
    (454, "Zinc (mg)"): (1.2, f"{_BOGARD}, Table 4 (Kajuli, Ailia coila)"),
    (454, "Sodium (mg)"): (26, f"{_BOGARD}, Table 4 (Kajuli, Ailia coila)"),
    (454, "Potassium (mg)"): (130, f"{_BOGARD}, Table 4 (Kajuli, Ailia coila)"),
    (454, VIT_A): (37, f"{_BOGARD}, Table 6 (Kajuli, Ailia coila)"),
    (517, VIT_A): (60, f"{_BOGARD}, Table 6 (Meni, Nandus nandus)"),
}

# recipe meal_slot tokens -> app meal types; the rest become descriptive tags
MEAL_SLOT_MAP = {
    "breakfast": "breakfast", "lunch": "lunch", "dinner": "dinner", "snack": "snack",
    "iftar": "snack", "dessert": "snack", "beverage": "snack",
}
OCCASION_TAGS = {"festival", "iftar", "dessert", "beverage"}
ALLERGEN_COLUMNS = [
    "contains_dairy", "contains_egg", "contains_fish", "contains_shellfish",
    "contains_nuts_seeds_coconut", "contains_mustard_seed",
    "contains_gluten_wheat", "contains_beef",
]


def _read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


_BANGLA = re.compile(r"[ঀ-৿]")


@dataclass
class Translations:
    """An English -> Bangla table. Keyed by the exact English, so an English
    text that changes in the source simply has no Bangla until it is
    translated again: a translation can never stand beside other wording."""
    path: Path
    table: dict[str, str]
    used: set[str] = field(default_factory=set)

    def bn(self, en: str) -> str:
        en = en.strip()
        if en in self.table:
            self.used.add(en)
            return self.table[en]
        return ""

    def report(self, label: str) -> None:
        unused = len(self.table) - len(self.used)
        print(f"  {label} Bangla: {len(self.used)} texts translated"
              + (f"; {unused} in {self.path.name} match no text in the data" if unused else ""))


def _translations(path: Path) -> Translations:
    """en,bn rows; stops on an English text given twice or a Bangla cell with
    no Bangla in it (a pasted English line, an empty cell)."""
    table: dict[str, str] = {}
    if path.exists():
        for i, row in enumerate(_read_csv(path), start=2):
            en, bn = row["en"].strip(), " ".join(row["bn"].split())
            if en in table:
                raise SystemExit(f"{path.name} line {i}: this English is translated twice: {en[:60]!r}")
            if not _BANGLA.search(bn):
                raise SystemExit(f"{path.name} line {i}: no Bangla for {en[:60]!r}")
            table[en] = bn
    return Translations(path, table)


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _parse(cell: str) -> float | None:
    """None = not reported. Trace becomes 0.0."""
    cell = cell.strip()
    if not cell:
        return None
    if cell.lower() == "tr":
        return 0.0
    return float(cell)


def _as_printed(cell: str) -> float | None:
    """A cell as a food table prints it: FCTB's brackets ("[2680]", an
    alternative analytical method or low quality) are dropped."""
    return _parse(cell.strip("[]"))


def _fmt(value: float | None) -> str:
    return f"{round(value or 0.0, 3):g}"


class FoodRow:
    def __init__(self, raw: dict):
        self.raw = raw
        self.no = int(raw["No."])
        self.values = {col: _parse(raw[col]) for col in [*NUTRIENT_MAP, BETA_CAROTENE]}
        self.printed: set[str] = set()  # columns FCTB itself prints for the food
        self.citations: list[str] = []

    @property
    def food_id(self) -> str:
        return f"F{self.no:03d}"


class CorrectionLog:
    def __init__(self):
        self.rows: list[dict] = []

    def set(self, food: FoodRow, column: str, value: float | None, rule: str, evidence: str):
        if column in food.printed:
            raise SystemExit(f"{food.food_id} {column}: '{rule}' would replace the value FCTB prints")
        old = food.values.get(column)
        if old == value:
            return
        self.rows.append({
            "food_id": food.food_id, "name_en": food.raw["English Name"],
            "column": column, "source_value": "" if old is None else _fmt(old),
            "new_value": "" if value is None else _fmt(value),
            "rule": rule, "evidence": evidence,
        })
        food.values[column] = value


def read_fctb() -> dict[str, dict]:
    """What FCTB 2013 prints for each of its foods, by food code."""
    return {row["code"]: row for row in _read_csv(FCTB_RAW)}


def _gap_fill(raw: dict) -> tuple[str | None, list[str]]:
    """'IFCT 2017 [C019]: Vit A, Thiamin B1' -> ('C019', [raw headers])."""
    match = re.match(r"IFCT 2017 \[([A-Z]\d+)\]:\s*(.+)", raw["Gap Filled"].strip())
    if not match:
        return None, []
    fields = [GAP_FIELDS[name.strip()] for name in match.group(2).split(",")]
    return match.group(1), fields


def _close(a: float, b: float) -> bool:
    # absolute slack: the source rounds beta-carotene to 1 decimal (1.05 vs 1.0)
    return abs(a - b) <= max(0.05 * b, 0.051)


def apply_corrections(foods: list[FoodRow], log: CorrectionLog) -> None:
    by_no = {f.no: f for f in foods}

    # 7. (first) what FCTB prints for a food is that food's value
    fctb = read_fctb()
    for food in foods:
        if food.raw["Source"] != "FCTB 2013":
            continue
        code = food.raw["Source Ref"].strip()
        _, filled = _gap_fill(food.raw)
        for column in NUTRIENT_MAP:
            cell = fctb[code][column]
            value = _as_printed(cell)
            if value is None:
                continue
            fault = ("left out of the compiled file" if food.values[column] is None
                     else "another food's value stood in its place" if column in filled
                     else "garbled in the compiled file")
            log.set(food, column, value, f"FCTB value restored: {fault}",
                    f"FCTB 2013 {code}, PDF page {fctb[code][FCTB_PAGES[column]]}, prints {cell}")
            food.printed.add(column)

    # 1. wrong-food gap fills -> not reported
    for no, donor in WRONG_FOOD_GAP_FILLS.items():
        food = by_no[no]
        _, fields = _gap_fill(food.raw)
        for column in fields:
            if column in food.values and column not in food.printed:
                log.set(food, column, None, "wrong-food gap fill reverted",
                        f"value was filled from {donor}, a different food")
        food.citations.append(f"gap fill from {donor} reverted")

    # the fills that stay (cells FCTB leaves blank, same species) are named
    for food in foods:
        donor, fields = _gap_fill(food.raw)
        kept = [c for c in fields if c in food.values and c not in food.printed]
        if donor and kept and food.no not in WRONG_FOOD_GAP_FILLS:
            food.citations.append(f"{', '.join(c.split(' (')[0] for c in kept)} from IFCT 2017 [{donor}]")

    # 2. IFCT rows whose vitamin A is beta-carotene, not RAE
    for food in foods:
        if food.raw["Source"] != "IFCT 2017" or food.raw["Category"] == "Milk & Dairy":
            continue
        vit_a, beta = food.values[VIT_A], food.values[BETA_CAROTENE]
        if vit_a and beta and _close(vit_a, beta):
            log.set(food, VIT_A, beta / 12, "IFCT vitamin A: beta-carotene eq / 12",
                    "stored 'RAE' equals beta-carotene eq (no /12 applied)")

    # 3. IFCT-sourced vitamin A gap fills on FCTB rows
    for food in foods:
        donor, fields = _gap_fill(food.raw)
        if (donor is None or donor[0] not in IFCT_PLANT_DONORS
                or VIT_A not in fields or VIT_A in food.printed
                or food.no in WRONG_FOOD_GAP_FILLS):
            continue
        vit_a, beta = food.values[VIT_A], food.values[BETA_CAROTENE]
        if not vit_a:
            continue
        if beta:
            log.set(food, VIT_A, beta / 12, "gap-filled vitamin A: own beta-carotene eq / 12",
                    f"vitamin A was filled from IFCT {donor} beta-carotene")
        else:
            log.set(food, VIT_A, vit_a / 12, "gap-filled vitamin A: filled value / 12",
                    f"vitamin A was filled from IFCT {donor} beta-carotene")

    # 4. cited analyses of the same species
    for (no, column), (value, citation) in CITED_VALUES.items():
        food = by_no[no]
        log.set(food, column, float(value), "cited analysis of the same species", citation)
        if citation not in food.citations:
            food.citations.append(citation)

    # 5. missing energy from macros (FCTB Atwater formula)
    for food in foods:
        v = food.values
        if v["Energy (kcal)"] is not None:
            continue
        protein, fat, carb = v["Protein (g)"], v["Fat (g)"], v["Carbohydrate (g)"]
        if None in (protein, fat, carb):
            continue
        kcal = 4 * protein + 9 * fat + 4 * carb + 2 * (v["Dietary Fibre (g)"] or 0.0)
        log.set(food, "Energy (kcal)", min(kcal, 900.0), "energy from macros",
                "4P + 9F + 4C + 2 fibre (FCTB 2013 formula)")

    # 6. the same species' values at the row's own water content
    for no, (donor_no, columns, donor) in SAME_SPECIES_BY_WATER.items():
        food, source = by_no[no], by_no[donor_no]
        water, donor_water = _parse(food.raw[WATER]), _parse(source.raw[WATER])
        factor = (100.0 - water) / (100.0 - donor_water)
        for column in columns:
            if source.values[column] is None:
                continue
            log.set(food, column, source.values[column] * factor, "same species by water content",
                    f"{donor} x (100 - {water:g}) / (100 - {donor_water:g}), {WATER_CONVERSION}")
        food.citations.append(f"{', '.join(c.split(' (')[0] for c in columns)} from {donor}, "
                              f"by water content (FAO/INFOODS 2012)")


def read_folate() -> tuple[dict[tuple[str, str], float | None], dict[int, float | None]]:
    """The folate each table reports: (table, code) -> ug for FCTB and IFCT,
    compiled-file No. -> ug for the USDA rows. None = not reported; "Tr" is
    0; FCTB's brackets (alternative method or low quality) are dropped."""
    by_code, by_no = {}, {}
    for row in _read_csv(FOLATE_RAW):
        value = _as_printed(row["folate_ug"])
        if row["source"] == "USDA SR28":
            by_no[int(row["food_no"])] = value
        else:
            by_code[(row["source"], row["code"])] = value
    return by_code, by_no


def _folate(food: FoodRow, by_code: dict, by_no: dict) -> float | None:
    source, code = food.raw["Source"].strip(), food.raw["Source Ref"].strip()
    if source == "USDA SR Legacy":
        return by_no.get(food.no)
    return by_code.get((source, code))


def _food_group(food: FoodRow) -> str:
    if food.no in SWEET_FOODS:
        return "sweet"
    return CATEGORY_GROUPS[food.raw["Category"]]


def _derive_tags(food: FoodRow, group: str, n: dict, recipe_foods: set[int]) -> list[str]:
    tags = []
    if n["iron_mg"] >= 3:
        tags.append("iron_rich")
    if n["calcium_mg"] >= 120:
        tags.append("calcium_rich")
    if n["potassium_mg"] >= 300:
        tags.append("potassium_rich")
    # dried fish is often salted: with no sodium figure it is not read as low
    unknown_salt = (group == "fish" and food.values["Sodium (mg)"] is None
                    and "dried" in food.raw["English Name"].lower())
    if n["sodium_mg"] >= 400 or unknown_salt:
        tags.append("high_sodium")
    if n["fat_g"] >= 17.5:
        tags.append("high_fat")
    if n["fiber_g"] >= 6:
        tags.append("high_fiber")
    if n["protein_g"] >= 10:
        tags.append("high_protein")
    if group in ("fish", "meat") and n["protein_g"] >= 15 and n["fat_g"] <= 5:
        tags.append("lean")
    category = food.raw["Category"]
    if category == "Leafy Vegetables":
        tags.append("leafy_green")
    if group in ("fruit", "dairy", "oil"):
        tags.append(group)
    lower = food.raw["English Name"].lower()
    if (group == "sweet" or food.no in ADDED_SUGAR_FOODS or (
            category == "Beverages" and ("sugar" in lower or "soft drink" in lower))):
        tags.append("high_sugar")
    if food.no in ADDED_SUGAR_FOODS:
        tags.append("added_sugar")
    if food.no in BREWED_BEVERAGE_FOODS:
        tags.append("brewed_beverage")
    if any(word in lower for word in ("yogurt", "yoghurt", "curd", "doi", "dahi")):
        tags.append("probiotic")
    if food.raw["Source"] == "FCTB 2013" or food.no in recipe_foods:
        tags.append("bangladeshi")
    return tags


def _clean_name(food: FoodRow) -> str:
    name = NAME_FIXES.get(food.no, food.raw["English Name"])
    return " ".join(name.replace("*", "").split())


def _source(food: FoodRow) -> str:
    ref = food.raw["Source Ref"].strip()
    base = food.raw["Source"].strip() + (f" [{ref}]" if ref else "")
    return "; ".join([base, *food.citations])


def convert_foods() -> tuple[list[dict], list[dict], set[int]]:
    raw_rows = _read_csv(FOOD_RAW)
    excluded = {
        int(r["No."]) for r in raw_rows
        if r["Source"] == "IFCT 2017" and re.search(r"-\d+$", r["English Name"].strip())
    }
    foods = [FoodRow(r) for r in raw_rows if int(r["No."]) not in excluded]
    log = CorrectionLog()
    apply_corrections(foods, log)
    recipe_foods = {int(i["food_no"]) for i in _read_csv(RECIPE_RAW / "bd_recipe_ingredients_250.csv")}
    folate_by_code, folate_by_no = read_folate()

    out = []
    for food in foods:
        reported = {canonical: food.values[raw] for raw, canonical in NUTRIENT_MAP.items()}
        reported["folate_ug"] = _folate(food, folate_by_code, folate_by_no)
        nutrients = {canonical: value or 0.0 for canonical, value in reported.items()}
        group = _food_group(food)
        script = food.raw["Bangla Name (Script)"].strip()
        name_bn = script or food.raw["Bangla Name (Roman)"].strip()
        out.append({
            "food_id": food.food_id,
            "name_en": _clean_name(food),
            "name_bn": " ".join(name_bn.split()),
            "food_group": group,
            **{k: _fmt(v) for k, v in nutrients.items()},
            "not_reported": "|".join(c for c in FOOD_COLUMNS if c in reported and reported[c] is None),
            "tags": "|".join(_derive_tags(food, group, nutrients, recipe_foods)),
            "source": _source(food),
        })
    return out, log.rows, excluded


def _flag(row: dict, column: str) -> bool:
    return row[column].strip() == "1"


def convert_recipes(food_ids: set[str], steps_bn: Translations) -> tuple[list[dict], list[dict], list[dict]]:
    raw_recipes = _read_csv(RECIPE_RAW / "bd_recipes_250.csv")
    raw_ingredients = _read_csv(RECIPE_RAW / "bd_recipe_ingredients_250.csv")
    raw_steps = _read_csv(RECIPE_RAW / "bd_recipe_steps_250.csv")

    recipes = []
    for r in raw_recipes:
        slots = [t.strip() for t in r["meal_slot"].split(";") if t.strip()]
        meal_types = list(dict.fromkeys(MEAL_SLOT_MAP[s] for s in slots if s in MEAL_SLOT_MAP))
        tags = [r["diet_type"].strip().lower().replace("-", "_").replace(" ", "_")]
        tags += [s for s in slots if s in OCCASION_TAGS]
        tags += [c for c in ALLERGEN_COLUMNS if _flag(r, c)]
        if _flag(r, "flag_deep_fried"):
            tags.append("deep_fried")
        recipes.append({
            "recipe_id": r["recipe_id"].strip(),
            "name_en": r["recipe_name_en"].strip(),
            "name_bn": r["recipe_name_bn_script"].strip() or r["recipe_name_bn_roman"].strip(),
            "name_bn_roman": r["recipe_name_bn_roman"].strip(),
            "category": r["recipe_category"].strip(),
            "meal_type": "|".join(meal_types),
            "diet_type": r["diet_type"].strip(),
            # where the dish is eaten and when: "Nationwide", "Sylhet|winter",
            # "Chittagong Hill Tracts (Chakma)|Biju". The meal planner plans
            # only nationwide dishes by itself (src/diet/meal_plan.py)
            "region_or_occasion": "|".join(
                t.strip() for t in r["region_or_occasion"].split(";") if t.strip()),
            "weekly_frequency_score": int(r["weekly_frequency_score"]),
            "frequency_tier": r["frequency_tier"].strip(),
            "servings": int(r["servings"]),
            "serving_size_g": round(float(r["serving_size_g"])),
            "cooking_method": r["cooking_method"].strip(),
            "total_time_min": int(float(r["total_time_min"])),
            "tags": "|".join(dict.fromkeys(tags)),
            "notes": r["notes"].strip(),
            "source": f"{RECIPE_SOURCE}; {r['provenance_type'].strip()} [{r['source_ids'].strip()}]",
        })

    ingredients = []
    for i in raw_ingredients:
        food_id = f"F{int(i['food_no']):03d}"
        if food_id not in food_ids:
            raise SystemExit(f"{i['recipe_id']}: ingredient food_no {i['food_no']} "
                             "is not in the converted food table")
        ingredients.append({
            "recipe_id": i["recipe_id"].strip(),
            "seq": int(i["ingredient_seq"]),
            "food_id": food_id,
            "qty_g": _fmt(float(i["quantity_g"])),
            "household_measure": i["household_measure"].strip(),
            "role": i["ingredient_role"].strip(),
            "is_optional": int(_flag(i, "is_optional")),
            "rf_vit_a": _fmt(float(i["rf_vit_a"])),
            "rf_vit_c": _fmt(float(i["rf_vit_c"])),
        })

    steps = [
        {"recipe_id": s["recipe_id"].strip(), "step_no": int(s["step_no"]),
         "instruction": s["instruction"].strip(),
         "instruction_bn": steps_bn.bn(s["instruction"])}
        for s in raw_steps
    ]
    return recipes, ingredients, steps


RECIPE_COLUMNS = [
    "recipe_id", "name_en", "name_bn", "name_bn_roman", "category", "meal_type",
    "diet_type", "region_or_occasion", "weekly_frequency_score", "frequency_tier", "servings",
    "serving_size_g", "cooking_method", "total_time_min", "tags", "notes", "source",
]
INGREDIENT_COLUMNS = [
    "recipe_id", "seq", "food_id", "qty_g", "household_measure", "role",
    "is_optional", "rf_vit_a", "rf_vit_c",
]
STEP_COLUMNS = ["recipe_id", "step_no", "instruction", "instruction_bn"]
CORRECTION_COLUMNS = ["food_id", "name_en", "column", "source_value", "new_value", "rule", "evidence"]

# --- exercises -----------------------------------------------------------

EXERCISE_CATEGORIES = {
    "aerobic/cardio": "aerobic",
    "strength": "strength",
    "pelvic floor": "strength",
    "flexibility/stretching": "flexibility",
    "mobility/range-of-motion": "flexibility",
    "balance": "balance",
    "breathing/relaxation": "breathing",
}
# raw rating column -> condition key of data/reference/contraindications.yaml,
# and the prefix condition_reasons gives that condition's note
EXERCISE_CONDITIONS = {
    "cond_pregnancy": ("pregnancy", "P"),
    "cond_hypertension": ("hypertension", "H"),
    "cond_diabetes": ("diabetes", "D"),
    "cond_anemia": ("anemia", "A"),
    "cond_knee_oa": ("knee_osteoarthritis", "K"),
}
INJURY_REGIONS = ["neck", "shoulder", "chest", "upperarm_elbow", "forearm_wrist_hand",
                  "upper_back", "lower_back", "waist_core", "hip", "knee", "ankle", "foot"]
OLDER_ADULT = {"yes": "yes", "with modification": "modify", "no": "no"}
_NOTE_PREFIX = re.compile(r"(?:^|;\s*)([PHDAK]):\s")
_SUPINE = re.compile(r"lying (flat|on (the|your) back)")
_NOT_SUPINE = re.compile(r"avoids lying flat")
_RECOMMENDED_IN_PREGNANCY = re.compile(
    r"recommended|encouraged|advised for|pregnancy (workout|guide|leaflet|booklet)|"
    r"part of Tommy's")
_OA_STRENGTHENING_MUSCLES = re.compile(r"quadriceps|gluteus medius|hip abductors")
_OA_CITED = re.compile(r"OARSI|NICE")
_ISOMETRIC = re.compile(r"isometric|\d-s hold|\bholds\b")
_STATED_MET = re.compile(r"(\d+(?:\.\d+)?) MET")
_FALLS_PROGRAMME = re.compile(r"Otago|falls-prevention")
# cells that are demonstrably wrong in the source: (id, column) -> value
EXERCISE_CELL_FIXES = {("EX094", "youtube_note"): ""}  # repeats youtube_match

EXERCISE_COLUMNS = [
    "exercise_id", "name_en", "name_bn", "category", "exercise_type", "body_region",
    "muscles", "fitness_level", "met_value", "met_code", "intensity_level",
    "equipment", "needs_equipment", "setting", "sex", "older_adult",
    "contra_tags", "traits", "modify_for",
    "note_general", *(f"note_{key}" for key, _ in EXERCISE_CONDITIONS.values()),
    *(f"note_{key}_bn" for key, _ in EXERCISE_CONDITIONS.values()),
    "injury_avoid", "injury_modify",
    "dose", "dose_bn", "how_to", "how_to_bn", "easier_version", "easier_version_bn",
    "safety_notes", "safety_notes_bn", "sex_note",
    "source", "source_url", "source_detail", "evidence_basis",
    "video_url", "video_title", "video_channel", "video_match", "video_note",
]


def _condition_notes(reasons: str) -> dict[str, str]:
    """condition_reasons split on its one-letter prefixes:
    "D: check feet if neuropathy; P: hold support" -> {"D": ..., "P": ...}.
    A semicolon inside a note ("...[NHS]; from the 2nd trimester...") stays in
    it: only "; X: " with a condition letter starts the next one."""
    parts = _NOTE_PREFIX.split(reasons)
    notes = {"general": parts[0].strip(" ;")}
    for letter, text in zip(parts[1::2], parts[2::2]):
        notes[letter] = text.strip(" ;")
    return notes


def _intensity(met: float) -> str:
    return "light" if met < 3 else "moderate" if met < 6 else "vigorous"


def convert_exercises(exercise_bn: Translations) -> list[dict]:
    raw_rows = _read_csv(EXERCISE_RAW)
    met_table = YAML(typ="safe").load(EXERCISE_MET.read_text(encoding="utf-8"))["exercises"]
    unknown = set(met_table) - {r["exercise_id"] for r in raw_rows}
    if unknown:
        raise SystemExit(f"exercise_met.yaml lists exercises not in the dataset: {sorted(unknown)}")

    names_bn = {}
    if EXERCISE_NAMES_BN.exists():
        by_id = {r["exercise_id"]: r for r in raw_rows}
        for row in _read_csv(EXERCISE_NAMES_BN):
            source = by_id.get(row["exercise_id"])
            if source is None or source["exercise_name"] != row["name_en"]:
                raise SystemExit(f"exercise_names_bn.csv: {row['exercise_id']} is "
                                 f"{row['name_en']!r} there, "
                                 f"{source['exercise_name'] if source else 'missing'!r} in the dataset")
            names_bn[row["exercise_id"]] = " ".join(row["name_bn"].split())

    out = []
    for raw in raw_rows:
        eid = raw["exercise_id"]
        for (fix_id, column), value in EXERCISE_CELL_FIXES.items():
            if fix_id == eid:
                raw[column] = value
        notes = _condition_notes(raw["condition_reasons"])
        category = EXERCISE_CATEGORIES[raw["exercise_type"]]

        met = met_table.get(eid)
        stated = [float(v) for v in _STATED_MET.findall(raw["recommended_dose"])]
        if met and met["match"] == "stated" and float(met["met"]) not in stated:
            raise SystemExit(f"{eid}: exercise_met.yaml says the row states {met['met']} MET, "
                             f"but its dose gives {stated or 'none'}")

        tags = [f"avoid_{key}" for col, (key, _) in EXERCISE_CONDITIONS.items()
                if raw[col] == "avoid"]
        pregnancy_note = notes.get("P", "")
        if _SUPINE.search(pregnancy_note) and not _NOT_SUPINE.search(pregnancy_note):
            tags.append("supine_position")
        if raw["older_adult_suitable"] == "no":
            tags.append("not_for_older_adults")
        if raw["sex_suitability"] == "female":
            tags.append("female_only")
        elif raw["sex_suitability"] == "male":
            tags.append("male_only")
        tags += [f"injury_{r}" for r in INJURY_REGIONS if raw[f"inj_{r}"] == "avoid"]

        traits = []
        if raw["exercise_type"] == "pelvic floor":
            traits.append("pelvic_floor")
        if _RECOMMENDED_IN_PREGNANCY.search(pregnancy_note):
            traits.append("pregnancy_recommended")
        knee_note = notes.get("K", "")
        if ((category == "strength" and _OA_STRENGTHENING_MUSCLES.search(raw["primary_muscles"]))
                or _OA_CITED.search(knee_note)):
            traits.append("knee_oa_strengthening")
        if "high impact" in knee_note:
            traits.append("high_impact")
        if re.search(r"low[- ]impact", knee_note):
            traits.append("low_impact")
        if "post-meal" in notes.get("D", ""):
            traits.append("post_meal")
        if _ISOMETRIC.search(notes.get("H", "")):
            traits.append("isometric_hold")
        if _FALLS_PROGRAMME.search(raw["source_name"] + " " + raw["source_url"]):
            traits.append("falls_prevention")
        if raw["equipment_type"] == "chair" and (
                re.match(r"sit\b", raw["how_to"], re.IGNORECASE)
                or "seated" in raw["exercise_name"].lower()):
            traits.append("seated")

        row = {
            "exercise_id": eid,
            "name_en": raw["exercise_name"],
            "name_bn": names_bn.get(eid, ""),
            "category": category,
            "exercise_type": raw["exercise_type"],
            "body_region": raw["primary_body_region"],
            "muscles": raw["primary_muscles"],
            "fitness_level": raw["fitness_level"],
            "met_value": _fmt(float(met["met"])) if met else "",
            "met_code": met["code"] if met else "",
            "intensity_level": _intensity(float(met["met"])) if met else "",
            "equipment": raw["equipment_type"],
            "needs_equipment": raw["equipment_required"],
            "setting": raw["setting"],
            "sex": raw["sex_suitability"],
            "older_adult": OLDER_ADULT[raw["older_adult_suitable"]],
            "contra_tags": "|".join(tags),
            "traits": "|".join(traits),
            "modify_for": "|".join(key for col, (key, _) in EXERCISE_CONDITIONS.items()
                                   if raw[col] == "modify"),
            "note_general": notes["general"],
            "injury_avoid": "|".join(r for r in INJURY_REGIONS if raw[f"inj_{r}"] == "avoid"),
            "injury_modify": "|".join(r for r in INJURY_REGIONS if raw[f"inj_{r}"] == "modify"),
            "dose": raw["recommended_dose"],
            "how_to": raw["how_to"],
            "easier_version": raw["modification_or_easier_version"],
            "safety_notes": raw["safety_notes"],
            "sex_note": raw["sex_note"],
            "source": raw["source_name"],
            "source_url": raw["source_url"],
            "source_detail": raw["source_detail"],
            "evidence_basis": raw["evidence_basis"],
            "video_url": raw["youtube_url"],
            "video_title": raw["youtube_title"],
            "video_channel": raw["youtube_channel"],
            "video_match": raw["youtube_match"],
            "video_note": raw["youtube_note"],
        }
        for col, (key, letter) in EXERCISE_CONDITIONS.items():
            row[f"note_{key}"] = notes.get(letter, "")
            row[f"note_{key}_bn"] = exercise_bn.bn(row[f"note_{key}"]) if row[f"note_{key}"] else ""
        # the dose line as the patient reads it (src.lifestyle.exercise_db), in Bangla
        patient_dose = patient_dose_text(category, row["dose"])
        row["dose_bn"] = exercise_bn.bn(patient_dose) if patient_dose else ""
        for column in ("how_to", "easier_version", "safety_notes"):
            row[f"{column}_bn"] = exercise_bn.bn(row[column]) if row[column] else ""
        out.append(row)
    return out


def main() -> int:
    foods, corrections, excluded = convert_foods()
    _write_csv(FOOD_OUT, FOOD_COLUMNS, foods)
    _write_csv(CORRECTIONS_OUT, CORRECTION_COLUMNS, corrections)

    steps_bn = _translations(RECIPE_STEPS_BN)
    recipes, ingredients, steps = convert_recipes({f["food_id"] for f in foods}, steps_bn)
    _write_csv(RECIPES_OUT, RECIPE_COLUMNS, recipes)
    _write_csv(INGREDIENTS_OUT, INGREDIENT_COLUMNS, ingredients)
    _write_csv(STEPS_OUT, STEP_COLUMNS, steps)

    groups: dict[str, int] = {}
    for f in foods:
        groups[f["food_group"]] = groups.get(f["food_group"], 0) + 1
    rules: dict[str, int] = {}
    for c in corrections:
        rules[c["rule"]] = rules.get(c["rule"], 0) + 1
    print(f"wrote {len(foods)} foods to {FOOD_OUT.relative_to(PROJECT_ROOT)} "
          f"({len(excluded)} IFCT cultivar rows left out)")
    print(f"groups: {dict(sorted(groups.items()))}")
    print(f"{len(corrections)} corrected cells -> {CORRECTIONS_OUT.relative_to(PROJECT_ROOT)}")
    for rule, n in rules.items():
        print(f"  {n:4}  {rule}")
    print(f"wrote {len(recipes)} recipes, {len(ingredients)} ingredient rows, "
          f"{len(steps)} steps to {RECIPES_OUT.parent.relative_to(PROJECT_ROOT)}/")
    print(f"  {sum(1 for step in steps if step['instruction_bn'])} of {len(steps)} steps in Bangla")
    steps_bn.report("recipe step")

    exercise_bn = _translations(EXERCISE_TEXT_BN)
    exercises = convert_exercises(exercise_bn)
    _write_csv(EXERCISES_OUT, EXERCISE_COLUMNS, exercises)
    categories: dict[str, int] = {}
    for e in exercises:
        categories[e["category"]] = categories.get(e["category"], 0) + 1
    print(f"wrote {len(exercises)} exercises to {EXERCISES_OUT.relative_to(PROJECT_ROOT)} "
          f"({sum(1 for e in exercises if e['met_value'])} with a Compendium MET)")
    print(f"categories: {dict(sorted(categories.items()))}")
    shown = ("dose", "how_to", "easier_version", "safety_notes")
    for column in shown:
        has = [e for e in exercises if e[column] and (column != "dose" or patient_dose_text(e["category"], e["dose"]))]
        print(f"  {column}: {sum(1 for e in has if e[f'{column}_bn'])} of {len(has)} in Bangla")
    exercise_bn.report("exercise text")
    return 0


if __name__ == "__main__":
    sys.exit(main())
