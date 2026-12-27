"""The day's cooking salt as the patient is told it: in teaspoons.

The plan holds the salt in grams, the most the day can take under its sodium
limit. What a patient reads is a teaspoon measure that never holds more
(src/diet/salt_spoons.py), in the report as on the pages, and the optional
LLM is given that measure rather than grams to convert.
"""

import copy
import csv
import json
import re
from pathlib import Path

import pytest

from src.api import report_wording
from src.api.report_template import template_report
from src.clinical.deficiency import nutrient_targets
from src.core.config import DATA_DIR
from src.diet.food_db import load_foods
from src.diet.salt_spoons import cut_percent, grams_per_teaspoon, teaspoons
from src.llm import report_writer

CASES = json.loads(
    (Path(__file__).parent / "fixtures" / "salt_spoons.json").read_text(encoding="utf-8"))["cases"]
SIZES = {"": 0, "¼": 1 / 4, "⅓": 1 / 3, "½": 1 / 2, "⅔": 2 / 3, "¾": 3 / 4}
PATIENT = {"name": "Test Patient", "sex": "male", "birth_year": 1975, "height_cm": 168}
VISIT = {"weight_kg": 78, "biomarkers": {"fasting_glucose": 98, "systolic_bp": 152,
                                        "diastolic_bp": 96, "hemoglobin": 14.0}}
SODIUM = re.compile("sodium|সোডিয়াম", re.IGNORECASE)


def _held(text: str) -> float:
    """The grams of salt a measure holds."""
    whole, sign = re.fullmatch(r"(\d*)(\D?) teaspoons?", text).groups()
    return (int(whole or 0) + SIZES[sign]) * grams_per_teaspoon()


# --- the measure --------------------------------------------------------------

@pytest.mark.parametrize("case", CASES, ids=lambda case: f"{case['grams']} g")
def test_the_report_says_the_amount_in_the_words_the_pages_use(case):
    # the same table dashboard/lib/salt-spoons.test.ts holds the pages to
    assert teaspoons(case["grams"], "en") == case["en"]
    assert teaspoons(case["grams"], "bn") == case["bn"]


def test_the_spoon_never_holds_more_salt_than_the_plan_allows():
    for tenths in range(15, 201):  # the planner sets salt in steps of 0.1 g
        grams = tenths / 10
        held = _held(teaspoons(grams))
        assert held <= grams + 1e-9, f"{grams} g as {teaspoons(grams)} is {held} g"
        # and never a quarter of a teaspoon less: the food would be needlessly bland
        assert grams - held < grams_per_teaspoon() / 4


def test_the_plans_teaspoon_is_the_recipes_teaspoon():
    """A patient reads "½ tsp salt" in a recipe and "½ teaspoon" in the plan:
    both are the same spoon."""
    with open(DATA_DIR / "recipe" / "recipe_ingredients.csv", encoding="utf-8-sig") as f:
        salt = {row["household_measure"]: float(row["qty_g"])
                for row in csv.DictReader(f) if row["food_id"] == "F697"}
    for measure, spoons in (("1/3 tsp salt", 1 / 3), ("1/2 tsp salt", 1 / 2),
                            ("2/3 tsp salt", 2 / 3), ("1 tsp salt", 1), ("2 tsp salt", 2)):
        assert salt[measure] == pytest.approx(spoons * grams_per_teaspoon())


def test_the_cut_is_a_percentage_of_the_recipes_salt():
    # the cases dashboard/lib/clinical-terms.test.ts checks saltCutPercent with
    assert cut_percent({"salt_g": 4.2, "recipe_salt_g": 6.5}) == 35
    assert cut_percent({"salt_g": 4.3, "recipe_salt_g": 4.3}) == 0
    assert cut_percent({}) == cut_percent({"salt_g": 0, "recipe_salt_g": 0}) == 0


def test_a_day_under_the_limit_is_under_one_teaspoon():
    """What a patient with high blood pressure is told of every day's salt."""
    said = nutrient_targets("male", False, [], conditions=["hypertension"])
    words = said["patient_rationales"]["hypertension"]
    assert "always less than one teaspoon" in words["en"] and "এক চা চামচের কম" in words["bn"]
    assert not SODIUM.search(words["en"] + words["bn"])
    salt = next(f for f in load_foods() if f.food_id == "F697")
    most_g = said["limits"]["sodium_mg"] / (salt.nutrients["sodium_mg"] / 100)
    assert most_g < grams_per_teaspoon()


# --- the report ---------------------------------------------------------------

@pytest.fixture()
def result(client) -> dict:
    patient_id = client.post("/patients", json=PATIENT).json()["id"]
    response = client.post(f"/patients/{patient_id}/visits", json=VISIT)
    assert response.status_code == 201
    return response.json()["result"]


def _one_day(result: dict, salt_g: float, recipe_salt_g: float) -> dict:
    """The plan as a single day (before engine 0.4.0) with this salt."""
    plan = result["nutrition"]["meal_plan"]
    day = {**plan["days"][0], "target_kcal": plan["target_kcal"],
           "salt_g": salt_g, "recipe_salt_g": recipe_salt_g}
    return {**result, "nutrition": {**result["nutrition"], "meal_plan": day}}


def test_the_report_gives_each_days_salt_in_teaspoons(result):
    days = result["nutrition"]["meal_plan"]["days"]
    assert any(cut_percent(day) for day in days), "a day is cooked with less than its recipes list"
    english, bangla = (template_report("Test Patient", result, lang) for lang in ("en", "bn"))
    for text, lang, start, less in (
        (english, "en", "Cooking salt for the day: ", ", {}% less than the recipes list"),
        (bangla, "bn", "সারা দিনের রান্নার লবণ: ", ", রেসিপিতে লেখা পরিমাণের চেয়ে {}% কম"),
    ):
        said = [line.split(start)[1] for line in text.splitlines() if start in line]
        assert said == [
            teaspoons(day["salt_g"], lang) + (less.format(cut_percent(day)) if cut_percent(day) else "")
            for day in days]
        assert not SODIUM.search(text)
    # whose salt it is and how to measure it, once
    assert english.count("for one person") == english.count("level, not heaped") == 1
    assert english.count("add no salt at the table") == 1
    assert bangla.count("একজনের জন্য") == bangla.count("জনপ্রতি") == 1
    assert f"holds {grams_per_teaspoon()} g of salt" in english


def test_a_day_without_salt_reads_as_one(result):
    text = template_report("Test Patient", _one_day(result, 0, 5.2))
    assert "- Cooking salt for the day: none\n" in text
    # cooked as written: nothing to compare with
    text = template_report("Test Patient", _one_day(result, 3.4, 3.4))
    assert "- Cooking salt for the day: ½ teaspoon\n" in text


# --- the LLM's wording --------------------------------------------------------

@pytest.mark.parametrize("lang", ["en", "bn"])
def test_the_llm_is_given_the_measure_and_no_salt_in_grams(result, monkeypatch, lang):
    given = []

    def write_report(patient_name, plan, language):
        given.append(plan["nutrition"]["meal_plan"])
        return "worded"

    monkeypatch.setattr(report_writer, "write_report", write_report)
    before = copy.deepcopy(result)
    for plan in (result, _one_day(result, 4.2, 6.5), _one_day(result, 0, 5.2)):
        assert report_wording._write("llm", lang, "Test Patient", plan, "")["source"] == "llm"
    assert result == before, "the plan itself keeps its grams"

    week, one_day, no_salt = given
    for day, said in zip(result["nutrition"]["meal_plan"]["days"], week["days"], strict=True):
        assert said["cooking_salt"] == teaspoons(day["salt_g"], lang)
        assert said.get("cooking_salt_percent_less_than_recipes", 0) == cut_percent(day)
        assert {meal: len(items) for meal, items in said["meals"].items()} == {
            meal: len(items) for meal, items in day["meals"].items()}
    assert "cooking_salt" not in week  # the average day's: no day is cooked with it
    assert one_day["cooking_salt"] == teaspoons(4.2, lang)
    assert one_day["cooking_salt_percent_less_than_recipes"] == 35
    assert no_salt["cooking_salt"] == teaspoons(0, lang)
    assert "cooking_salt_percent_less_than_recipes" not in no_salt
    assert "salt_g" not in json.dumps(given)


def test_the_llm_is_told_of_the_fields_it_is_given():
    prompt = (Path(report_writer.__file__).parent / "prompts" / "report_system.txt").read_text(encoding="utf-8")
    assert "cooking_salt is" in prompt and "cooking_salt_percent_less_than_recipes" in prompt
    assert "salt_g" not in prompt
