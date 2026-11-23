"""Fruit a household buys, in its season (engine 0.14.0).

Reported: the food was "very expensive and unrealistic" and "not feasible in
a normal household". The week's snack came from every fresh fruit in the
food table, so a November plan served breadfruit, fig, monkey-jack, 200 g of
emblic and lychee. The rules and their sources are in
data/reference/household_fruits.yaml.
"""

import copy
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.api.services import build_assessment
from src.core.config import REFERENCE_DIR, load_yaml
from src.db.models import Patient, Visit
from src.diet.food_db import food_index, load_foods
from src.diet.habits import food_habits, typical_portion_g
from src.diet.household_fruit import (
    fruits_in_season,
    household_foods,
    household_fruit,
    in_season,
    visit_month,
)
from src.diet.meal_plan import MAX_VIT_A_UG_PER_SERVING
from src.diet.offered import offered_foods
from src.diet.recipe import load_recipes

FIXTURES = Path(__file__).parent / "fixtures" / "synthetic_patients.json"


@pytest.fixture(scope="module")
def fruit_by_name():
    return {f.name_en: f for f in load_foods() if f.food_group == "fruit"}


def test_every_listed_food_is_a_fruit_row_of_the_food_table(fruit_by_name):
    # a renamed or replaced row would silently drop a fruit from every plan
    for item in load_yaml(REFERENCE_DIR / "household_fruits.yaml")["fruits"]:
        for name in item.get("foods") or []:
            assert name in fruit_by_name, f"{name!r} (survey item {item['code']})"


@pytest.mark.parametrize("name", [
    "Banana, Sagar, ripe, raw", "Papaya, ripe, raw", "Guava, green, raw",
    "Mango, Langra, yellow flesh, ripe, raw", "Jackfruit, ripe, raw", "Hog plum, raw",
])
def test_a_fruit_the_household_survey_names_is_offered(fruit_by_name, name):
    assert household_fruit(fruit_by_name[name])


@pytest.mark.parametrize("name", [
    # survey "others": rare, or sour fruit eaten as pickle and chutney
    "Breadfruit, raw", "Fig, ripe, raw", "Monkey-jack, yellowish-orange flesh, raw",
    "Custard apple, raw", "Emblic, raw", "Elephant apple, ripe, raw", "Wood apple, ripe, raw",
    "Bael fruit",
    # named by the survey, but imported
    "Apple, with skin, raw", "Orange, raw", "Grapes, green, raw",
    "Pomegranate, ripe, with seed, raw",
])
def test_other_and_imported_fruit_is_not_offered_by_itself(fruit_by_name, name):
    assert not household_fruit(fruit_by_name[name])


def test_only_fruit_is_filtered():
    foods = load_foods()
    kept = household_foods(foods)
    assert all(f in kept for f in foods if f.food_group != "fruit")
    assert all(household_fruit(f) for f in kept if f.food_group == "fruit")


def _training_script():
    # scripts/ is not a package: load the training script from its file
    path = Path(__file__).resolve().parents[1] / "scripts" / "train_recommenders.py"
    spec = importlib.util.spec_from_file_location("train_recommenders_pool_test", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


def test_the_food_model_is_judged_on_the_foods_the_app_offers():
    # The training script scores a model over the list the assessment ranks
    # (src.diet.offered). Until 2026-11-22 its list still held the 22 fruits
    # this rule stopped offering and the two livers, so the reported model
    # figures counted 24 foods the app never ranks.
    foods, served, _ = _training_script()._foods_and_pool()
    pool = [f for f, ranked in zip(foods, served) if ranked]
    habits = food_habits(load_recipes(food_index(foods)))
    assert [f.food_id for f in pool] == [f.food_id for f in offered_foods(foods, habits)]
    assert all(household_fruit(f) for f in pool if f.food_group == "fruit")
    assert all(f.nutrients["vit_a_ug"] * typical_portion_g(f, habits) / 100.0
               <= MAX_VIT_A_UG_PER_SERVING for f in pool)


def test_november_has_banana_and_papaya_and_july_the_summer_fruit(fruit_by_name):
    fruits = list(fruit_by_name.values())
    november = {f.name_en for f in fruits_in_season(fruits, 11)}
    assert november == {"Banana, Sagar, ripe, raw", "Papaya, ripe, raw"}
    july = {f.name_en for f in fruits_in_season(fruits, 7)}
    assert {"Lychee, raw", "Jackfruit, ripe, raw", "Guava, green, raw", "Jambolan, raw",
            "Mango, Fazli, orange flesh, ripe, raw"} <= july
    assert "Banana, Sagar, ripe, raw" in july
    # no harvest months in the source: offered in the lists, never planned
    assert not in_season(fruit_by_name["Watermelon, ripe, raw"], 4)
    # a visit without a date cannot know the season: every household fruit
    assert {f.name_en for f in fruits_in_season(fruits, None)} == {
        f.name_en for f in fruits if household_fruit(f)}


def test_the_visit_month_is_the_month_in_bangladesh():
    assert visit_month(datetime(2026, 11, 30, 17, 59)) == 11  # 23:59 in Dhaka
    assert visit_month(datetime(2026, 11, 30, 18, 0)) == 12   # midnight in Dhaka
    assert visit_month(datetime(2026, 7, 1, tzinfo=timezone.utc)) == 7
    assert visit_month(None) is None


def _assessments(when: datetime):
    for entry in json.loads(FIXTURES.read_text(encoding="utf-8")):
        entry = copy.deepcopy(entry)
        data = entry.pop("visit")
        visit = Visit(weight_kg=data["weight_kg"], biomarkers=data["biomarkers"])
        visit.created_at = when
        yield build_assessment(Patient(**entry), visit)


def test_a_november_plan_serves_only_fruit_in_season_and_suggests_no_other():
    for result in _assessments(datetime(2026, 11, 18, 4, 0)):
        nutrition = result["nutrition"]
        planned = {item["name_en"] for day in nutrition["meal_plan"]["days"]
                   for item in day["meals"]["snack"]}
        assert planned and planned <= {"Banana, Sagar, ripe", "Papaya, ripe"}
        suggested = [f for f in nutrition["top_foods"] if f.get("food_group") == "fruit"]
        suggested += [f for guide in nutrition["condition_foods"] for f in guide["eat"]]
        for food in suggested:
            assert not any(word in food["name_en"] for word in
                           ("Breadfruit", "Fig", "Emblic", "Wood apple", "Pomelo", "Orange"))
