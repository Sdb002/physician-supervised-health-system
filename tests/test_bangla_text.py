"""Bangla for what a patient reads (engine 0.17.0): the exercise dose line,
how to, easier version, take care and the notes for a condition an exercise
is rated "modify" for, and every recipe step.

The Bangla was written for this project and has not been reviewed by a
clinician or a professional translator. These tests check what can be
checked without one: every such text has Bangla, the Bangla is Bangla, it
keeps every number the English gives, and it travels with the plan the
physician approves into the patient's screens and report.

A failure in the coverage tests means a source text changed or was added:
translate it in data/lifestyle/raw/exercise_text_bn.csv or
data/recipe/raw/recipe_steps_bn.csv (keyed by the exact English) and run
scripts/convert_datasets.py.
"""

import csv
import re

import pytest

from src.api.report_template import template_report
from src.api.services import build_assessment
from src.core.config import DATA_DIR
from src.db.models import Patient, Visit
from src.lifestyle.exercise_db import RATED_CONDITIONS, load_exercises
from src.lifestyle.fitt_vp import exercise_entry, patient_dose

BANGLA = re.compile(r"[ঀ-৿]")
NUMBER = re.compile(r"\d+(?:\.\d+)?")
BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _numbers(text: str) -> list[str]:
    return sorted(NUMBER.findall(text.translate(BN_DIGITS)))


def _table(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def exercises():
    return load_exercises()


@pytest.mark.parametrize("path", [
    DATA_DIR / "lifestyle" / "raw" / "exercise_text_bn.csv",
    DATA_DIR / "recipe" / "raw" / "recipe_steps_bn.csv",
])
def test_every_translation_is_bangla_and_keeps_the_numbers(path):
    rows = _table(path)
    assert rows, path
    assert len({row["en"] for row in rows}) == len(rows), "an English text translated twice"
    for row in rows:
        assert BANGLA.search(row["bn"]), row["en"]
        assert _numbers(row["en"]) == _numbers(row["bn"]), row["en"]


def test_every_exercise_text_a_patient_reads_has_bangla(exercises):
    missing = []
    for e in exercises:
        shown = {"dose": (patient_dose(e), e.dose_bn), "how_to": (e.how_to, e.how_to_bn),
                 "easier_version": (e.easier_version, e.easier_version_bn),
                 "safety_notes": (e.safety_notes, e.safety_notes_bn)}
        shown.update({f"note_{c}": (e.notes.get(c, ""), e.notes_bn.get(c, ""))
                      for c in RATED_CONDITIONS if c in e.modify_for})
        missing += [f"{e.exercise_id} {field}" for field, (en, bn) in shown.items() if en and not bn]
    assert missing == []


def test_every_recipe_step_has_bangla():
    steps = _table(DATA_DIR / "recipe" / "recipe_steps.csv")
    assert steps
    assert [s["recipe_id"] for s in steps if not s["instruction_bn"]] == []


def test_the_plan_carries_the_bangla_beside_the_english(exercises):
    # what the physician approves is what the patient reads, in either language
    exercise = next(e for e in exercises if e.easier_version and patient_dose(e))
    entry = exercise_entry(exercise)
    assert entry["how_to"] == exercise.how_to and entry["how_to_bn"] == exercise.how_to_bn
    assert entry["dose_bn"] and entry["easier_version_bn"] and entry["safety_notes_bn"]

    patient = Patient(name="Bangla Case", sex="female", birth_year=1950, height_cm=152,
                      conditions=["knee_osteoarthritis"], dietary_restrictions=[], excluded_foods=[],
                      pregnant=False, pregnancy_trimester=None, fitness_level="beginner",
                      injuries=["knee"])
    result = build_assessment(patient, Visit(weight_kg=58, biomarkers={}))
    for recipe in result["nutrition"]["top_recipes"]:
        assert len(recipe["steps_bn"]) == len(recipe["steps"]), recipe["recipe_id"]
    picks = [e for group in result["exercise_plan"]["type"].values() for e in group]
    for pick in picks:
        for note in pick["condition_notes"]:
            if note["modify"]:
                assert note["note_bn"], (pick["exercise_id"], note["condition"])

    # the Bangla report starts an easier exercise with its Bangla text, the English one with the English
    easier = next(p for p in picks if p["use_easier_version"] and p["easier_version"])
    assert f"সহজ রূপটি দিয়ে শুরু করুন: {easier['easier_version_bn']}" in template_report(
        "Bangla Case", result, "bn")
    assert f"Start with the easier version: {easier['easier_version']}" in template_report(
        "Bangla Case", result, "en")


def test_a_plan_made_before_the_bangla_text_still_reads_in_english():
    # a plan stored by engine 0.16.0 has no *_bn fields: the Bangla report
    # shows the dataset's English for them, as it always did
    patient = Patient(name="Old Plan", sex="female", birth_year=1950, height_cm=152,
                      conditions=[], dietary_restrictions=[], excluded_foods=[], pregnant=False,
                      pregnancy_trimester=None, fitness_level="beginner", injuries=["knee"])
    result = build_assessment(patient, Visit(weight_kg=58, biomarkers={}))
    picks = [e for group in result["exercise_plan"]["type"].values() for e in group]
    for pick in picks:
        for key in ("dose_bn", "how_to_bn", "easier_version_bn", "safety_notes_bn"):
            pick.pop(key)
    easier = next(p for p in picks if p["use_easier_version"] and p["easier_version"])
    assert f"সহজ রূপটি দিয়ে শুরু করুন: {easier['easier_version']}" in template_report(
        "Old Plan", result, "bn")
