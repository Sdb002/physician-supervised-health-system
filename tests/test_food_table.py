"""data/food/bd_food.csv against the food tables it is made from.

The compiled food file had lost values that the Food Composition Table for
Bangladesh prints, or held another food's in their place: mola had no calcium,
iron or vitamin A, hog plum the European plum's vitamin C. Since engine 0.18.0
every value the book prints is taken from the book
(data/food/raw/fctb_printed.csv, written by scripts/extract_fctb.py). These
tests hold the food table to that, and hold what no source reports to the
not_reported column instead of a silent zero.
"""

import csv
import importlib.util
from pathlib import Path

import pytest

from src.clinical.contraindication import excluded_tags, filter_items
from src.core.config import DATA_DIR
from src.diet.food_db import NUTRIENT_COLUMNS, load_foods

FOOD_DIR = DATA_DIR / "food"

# per 100 g: calcium, iron, zinc, sodium, potassium (mg), vitamin A (ug RAE).
# Read off the page images of the book (PDF pages 111-124), not from the CSV
# the converter reads. Values with a comment come from elsewhere; None: no
# source gives one.
SMALL_FISH = {
    "F419": (967, 2.6, 3.0, 53, 203, 59),        # puti, pool barb
    "F433": (931, 2.0, 2.45, 61, 206, 106),      # chanda, Indian glassy fish
    "F454": (313, 0.9, 1.2, 26, 130, 37),        # kajuli: all but Ca, Fe from Bogard 2015
    "F457": (939, 3.0, 0.57, None, 706, None),   # bhetki shutki, giant sea perch, dried
    "F466": (1060, 4.8, 1.97, 57, 231, 6),       # chapila, Indian river shad
    "F493": (3590, 6.7, 13.19, 225.5, 1430, None),  # chela shutki: Zn, Na by water content
    "F494": (534, 1.9, 3.1, 53, 395, None),      # chela, finescale razorbelly minnow
    "F496": (767, 3.8, 3.19, 43, 178, 2680),     # mola carplet, eyes included
    "F517": (516, 1.9, 1.42, 57, 268, 60),       # meni, mud perch: vitamin A from Bogard 2015
    "F563": (319, 2.1, 0.55, 83, 434, 16),       # shing, stinging catfish
}


def _rows(path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _missing(row: dict) -> set[str]:
    return set(filter(None, row["not_reported"].split("|")))


@pytest.fixture(scope="module")
def table() -> dict[str, dict]:
    return {row["food_id"]: row for row in _rows(FOOD_DIR / "bd_food.csv")}


@pytest.fixture(scope="module")
def compiled(converter) -> dict[str, dict]:
    """food_id -> its row of the compiled source file."""
    return {f"F{int(row['No.']):03d}": row for row in _rows(converter.FOOD_RAW)}


@pytest.fixture(scope="module")
def book(converter, compiled) -> dict[str, dict]:
    """food_id -> what FCTB 2013 prints for it."""
    printed = {row["code"]: row for row in _rows(converter.FCTB_RAW)}
    return {food_id: printed[row["Source Ref"].strip()] for food_id, row in compiled.items()
            if row["Source"] == "FCTB 2013"}


def test_the_food_table_is_what_the_converter_writes(converter, table):
    foods, log, _ = converter.convert_foods()
    assert {f["food_id"]: f for f in foods} == table
    assert log == _rows(FOOD_DIR / "corrections_log.csv")


def test_a_food_has_every_value_the_bangladesh_table_prints_for_it(converter, table, book):
    assert len(book) == 381
    columns = {**converter.NUTRIENT_MAP, "Folate (ug)": "folate_ug"}
    checked = 0
    for food_id, printed in book.items():
        for column, nutrient in columns.items():
            value = converter._as_printed(printed[column])
            if value is None:
                continue
            checked += 1
            assert float(table[food_id][nutrient]) == pytest.approx(value, abs=0.0006), (food_id, column)
            assert nutrient not in _missing(table[food_id]), (food_id, column)
    assert checked > 4700  # 381 foods, 13 nutrients, less the cells the book leaves blank


@pytest.mark.parametrize("food_id", SMALL_FISH)
def test_small_fish_have_their_minerals_and_vitamin_a(table, food_id):
    row = table[food_id]
    for nutrient, value in zip(("calcium_mg", "iron_mg", "zinc_mg", "sodium_mg", "potassium_mg",
                                "vit_a_ug"), SMALL_FISH[food_id], strict=True):
        if value is None:
            assert nutrient in _missing(row) and float(row[nutrient]) == 0, (food_id, nutrient)
        else:
            assert float(row[nutrient]) == pytest.approx(value, abs=0.05), (food_id, nutrient)
            assert nutrient not in _missing(row), (food_id, nutrient)


def test_a_value_no_source_gives_is_listed_not_just_zero(converter, table):
    for food_id, row in table.items():
        assert _missing(row) <= set(NUTRIENT_COLUMNS), food_id
        assert all(float(row[nutrient]) == 0 for nutrient in _missing(row)), food_id
    # a blank of the source is told from a measured zero or trace
    assert "vit_c_mg" not in _missing(table["F496"])   # mola: printed "Tr"
    assert "folate_ug" in _missing(table["F496"])      # mola: left blank


def test_the_validator_catches_a_gap_that_is_listed_wrongly(table, monkeypatch):
    path = Path(__file__).resolve().parents[1] / "scripts" / "validate_datasets.py"
    spec = importlib.util.spec_from_file_location("validate_datasets_food_test", path)
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    assert validator.validate_food()[0] == []
    has_a_value = {**table["F496"], "not_reported": "calcium_mg"}
    no_such_column = {**table["F457"], "not_reported": "sodium_mg|vitamin_a"}
    monkeypatch.setattr(validator, "read_csv", lambda path: [has_a_value, no_such_column])
    errors = validator.validate_food()[0]
    assert len(errors) == 2 and "calcium_mg is 767" in errors[0] and "'vitamin_a'" in errors[1]


def test_a_gap_is_not_filled_from_another_species(converter, table, compiled):
    # hog plum from plum, bacha from a sea catfish, gold-spot mullet from grey
    # mullet, amaranth stem from amaranth seed: matched on the name alone
    assert {"vit_a_ug"} <= _missing(table["F367"])
    assert {"zinc_mg", "sodium_mg", "potassium_mg", "vit_a_ug"} <= _missing(table["F429"])
    assert {"vit_a_ug"} <= _missing(table["F500"])
    assert {"sodium_mg", "potassium_mg"} <= _missing(table["F076"])
    # a fill from the same species stays, and the row says where it is from
    assert float(table["F143"]["vit_a_ug"]) > 0
    assert "IFCT 2017 [D072]" in table["F143"]["source"]


def test_no_correction_can_replace_a_value_the_book_prints(converter, compiled):
    food = converter.FoodRow(compiled["F496"])
    food.printed.add("Calcium (mg)")
    with pytest.raises(SystemExit, match="would replace the value FCTB prints"):
        converter.CorrectionLog().set(food, "Calcium (mg)", 1.0, "some rule", "some table")


def test_dried_fish_take_missing_minerals_from_the_fresh_fish_by_water_content(converter, compiled, table):
    dried, fresh = (float(compiled[food_id]["Water (g)"]) for food_id in ("F493", "F494"))
    factor = (100 - dried) / (100 - fresh)
    for nutrient in ("zinc_mg", "sodium_mg"):
        assert float(table["F493"][nutrient]) == pytest.approx(
            float(table["F494"][nutrient]) * factor, abs=0.001)


def test_the_log_shows_every_cell_that_differs_from_the_compiled_file(converter, table, compiled):
    values = {food_id: {column: float(row[nutrient]) for column, nutrient in converter.NUTRIENT_MAP.items()}
              for food_id, row in table.items()}
    for row in reversed(_rows(FOOD_DIR / "corrections_log.csv")):
        values[row["food_id"]][row["column"]] = float(row["source_value"] or 0)
    for food_id, cells in values.items():
        for column, value in cells.items():
            source = converter._parse(compiled[food_id][column]) or 0.0
            assert value == pytest.approx(source, abs=0.0006), (food_id, column)


def test_dried_fish_of_unknown_sodium_stays_out_of_a_low_salt_plan(table):
    # dried fish is often salted; no source gives this one's sodium
    foods = {food.food_id: food for food in load_foods()}
    assert "sodium_mg" in _missing(table["F457"]) and "high_sodium" in foods["F457"].tags
    allowed = {food.food_id for food in filter_items(list(foods.values()),
                                                     excluded_tags(["hypertension"]).food_tags)}
    assert "F457" not in allowed
    # a dried fish with a sodium figure is judged on the figure
    assert "high_sodium" not in foods["F412"].tags and "high_sodium" in foods["F523"].tags
