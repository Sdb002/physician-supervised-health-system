"""The food and dish models are trained on every patient the app can describe.

The app puts a patient to a model as a question: the patient's findings, the
nutrients to emphasize, the daily targets and the limits (src.diet.matcher).
Here src.api.services.build_assessment runs on one patient of every kind and
its questions are written down; each has to be one of the lists
scripts/train_recommenders.py trains the models on.

Two kinds of question rank a list a patient reads: the suggestions, on
everything emphasized for the patient, and each condition's "foods to eat", on
that condition alone. The meal planner's are left out: its emphasis shortens
as the day's nutrients fill up, and the training script takes a sample of the
shorter lists on purpose (_emphasis_variants).

Until 2026-12-26 the training script described a pregnant patient without the
nutrients pregnancy emphasizes, so none of a pregnant patient's suggestions
was a list the models had been trained on.
"""

import importlib.util
import sys
from datetime import date
from itertools import combinations
from pathlib import Path

import numpy as np
import pytest

from src.api import services
from src.db.models import Patient, Visit
from src.diet import matcher
from src.diet.food_db import load_foods, untracked_nutrients
from src.diet.recommender import FINDING_FEATURES

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "train_recommenders.py"

# one patient of every reference intake group (data/reference/rdi_values.yaml)
PATIENTS = {
    "man of 30": ("male", 30, False), "woman of 30": ("female", 30, False),
    "man of 60": ("male", 60, False), "woman of 60": ("female", 60, False),
    "man of 75": ("male", 75, False), "woman of 75": ("female", 75, False),
    "pregnant woman of 28": ("female", 28, True),
}
PREGNANCY_NUTRIENTS = {"iron_mg", "protein_g", "folate_ug"}
NORMAL_LABS = {"systolic": 115, "diastolic": 75, "fbs": 90, "hemoglobin": 14}


@pytest.fixture(scope="module")
def train():
    # scripts/ is not a package: load the training script from its file
    spec = importlib.util.spec_from_file_location("train_recommenders_grid_test", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


def _question(findings, emphasize, targets, limits) -> tuple:
    """What a model is told about a patient: the order of the findings and of
    the nutrients makes no difference to it."""
    return (frozenset(findings), frozenset(emphasize),
            tuple(sorted(targets.items())), tuple(sorted((limits or {}).items())))


@pytest.fixture(scope="module")
def trained_on(train) -> set:
    """The questions the models are trained on, without the random shorter
    lists: a question must not be covered by luck."""
    untracked = untracked_nutrients(load_foods())
    before, train.EMPHASIS_SUBSETS = train.EMPHASIS_SUBSETS, 0
    try:
        return {_question(archetype.findings, emphasize, archetype.targets, archetype.limits)
                for archetype in train.build_archetypes()
                for emphasize in train._emphasis_variants(archetype, untracked,
                                                          np.random.default_rng(0))}
    finally:
        train.EMPHASIS_SUBSETS = before


def _once(load):
    kept = []

    def loaded(*args):
        if not kept:
            kept.append(load(*args))
        return kept[0]
    return loaded


@pytest.fixture()
def asked(monkeypatch) -> list:
    """(kind of item, question) for every list the app ranks. The meal
    planner is given no dishes, so that it asks nothing, and the data files
    are read once instead of for every patient."""
    questions = []

    def written_down(kind, own):
        def score(items, emphasize, targets, findings=(), limits=None):
            questions.append((kind, _question(findings, emphasize, targets, limits)))
            return own(items, emphasize, targets, findings, limits)
        return score

    plan = services.build_meal_plan
    monkeypatch.setattr(matcher, "score_foods", written_down("food", matcher.score_foods))
    monkeypatch.setattr(matcher, "score_recipes", written_down("recipe", matcher.score_recipes))
    monkeypatch.setattr(services, "build_meal_plan",
                        lambda recipes, *args, **kwargs: plan([], *args, **kwargs))
    for name in ("load_foods", "load_recipes", "load_exercises"):
        monkeypatch.setattr(services, name, _once(getattr(services, name)))
    return questions


@pytest.mark.parametrize("who", PATIENTS)
def test_every_list_the_app_ranks_is_one_the_models_are_trained_on(who, trained_on, asked):
    sex, age, pregnant = PATIENTS[who]
    for count in range(len(FINDING_FEATURES) + 1):
        for findings in combinations(FINDING_FEATURES, count):
            # kidney disease and a high potassium take potassium out of the emphasis
            for also in ([], ["chronic_kidney_disease"], ["hyperkalemia"]):
                asked.clear()
                patient = Patient(
                    name="Synthetic", sex=sex, birth_year=date.today().year - age, height_cm=160,
                    pregnant=pregnant, pregnancy_trimester=2 if pregnant else None,
                    conditions=[*findings, *also], dietary_restrictions=[], excluded_foods=[],
                    fitness_level="beginner", activity_level="light")
                services.build_assessment(patient, Visit(weight_kg=58, biomarkers=NORMAL_LABS))

                assert {kind for kind, _ in asked} == {"food", "recipe"}
                if pregnant:  # the plan does favour what pregnancy needs
                    assert all(any(PREGNANCY_NUTRIENTS <= question[1] for kind, question in asked
                                   if kind == wanted) for wanted in ("food", "recipe"))
                untrained = [(kind, sorted(question[0]), sorted(question[1]))
                             for kind, question in asked if question not in trained_on]
                assert not untrained, (f"{who}, {[*findings, *also] or 'no condition'}: not among "
                                       "the lists scripts/train_recommenders.py trains on")
