"""scripts/evaluate_plans.py: the gate ablation and plan audit behind two
results in the paper (thesis/results/gate_ablation_*.csv, plan_audit_*.csv).

The script switches the contraindication gate and the trained models off
for its own runs. These tests keep those switches honest: both are restored
however the block ends, switching the gate off really removes every
exclusion (and nothing else), with the gate on no excluded item reaches any
output, and the prescriptions it makes at other fitness levels are the
engine's own.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

from src.api import services
from src.clinical import contraindication
from src.diet import recommender
from src.lifestyle import recommender as exercise_recommender

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "evaluate_plans.py"

ALL_CONDITIONS = "+".join(("diabetes", "hypertension", "anemia", "high_cholesterol",
                           "chronic_kidney_disease", "knee_osteoarthritis"))


@pytest.fixture(scope="module")
def evaluation():
    # scripts/ is not a package: load the script from its file
    spec = importlib.util.spec_from_file_location("evaluate_plans_under_test", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


@pytest.fixture()
def grid(evaluation):
    # fresh Patient objects for every test: one test changes a fitness level
    return {entry["id"]: entry for entry in evaluation.build_grid()}


def test_the_grid_is_every_group_by_every_condition_combination_by_two_body_sizes(evaluation):
    grid = evaluation.build_grid()
    assert len(grid) == 7 * 2 ** 6 * 2
    assert len({entry["id"] for entry in grid}) == len(grid)


def test_the_gate_is_restored_however_the_block_ends(evaluation):
    real = services.excluded_tags
    assert real is contraindication.excluded_tags
    with pytest.raises(RuntimeError):
        with evaluation.gate_switched_off():
            assert services.excluded_tags is not real
            raise RuntimeError("an assessment failed inside the block")
    assert services.excluded_tags is real


def test_switching_the_gate_off_removes_every_exclusion_and_keeps_the_conditions(evaluation, grid):
    entry = grid["F28-pregnant|hypertension+knee_osteoarthritis|obese"]
    gated = evaluation.assess(entry)
    with evaluation.gate_switched_off():
        ungated = services.build_assessment(entry["patient"], entry["visit"])
    assert gated["exclusions"]["food_tags"] and gated["exclusions"]["exercise_tags"]
    assert ungated["exclusions"]["food_tags"] == []
    assert ungated["exclusions"]["exercise_tags"] == []
    assert ungated["conditions"] == gated["conditions"]
    assert ungated["nutrition"]["targets"] == gated["nutrition"]["targets"]


@pytest.mark.parametrize("patient_id", [
    f"F28-pregnant|{ALL_CONDITIONS}|obese",
    "M75|hypertension+knee_osteoarthritis|normal",
    "F60|diabetes+high_cholesterol|obese",
])
def test_with_the_gate_on_no_excluded_item_reaches_any_output(evaluation, grid, patient_id):
    entry = grid[patient_id]
    gated = evaluation.assess(entry)
    on, _ = evaluation.ablation_rows(entry, "formula", gated, gated,
                                     evaluation.Catalogue(), evaluation.gate_rules())
    for output in evaluation.OUTPUTS:
        assert on[f"{output}_items"] > 0 or output == "condition_eat", output
        assert on[f"{output}_excluded"] == 0, (output, on[f"{output}_excluded_ids"])


def test_the_prescriptions_at_other_fitness_levels_are_the_engines_own(evaluation, grid):
    entry = grid["M75|hypertension+knee_osteoarthritis|normal"]
    beginner = evaluation.assess(entry)
    assert evaluation.exercise_plan(beginner, entry, "beginner") == beginner["exercise_plan"]
    entry["patient"].fitness_level = "advanced"
    advanced = services.build_assessment(entry["patient"], entry["visit"])
    assert evaluation.exercise_plan(beginner, entry, "advanced") == advanced["exercise_plan"]


def test_the_formula_switch_restores_the_model_loaders(evaluation):
    before = (recommender.load_model, recommender.load_recipe_model,
              exercise_recommender.load_model)
    with evaluation.backend("formula"):
        assert recommender.load_model() is None
        assert exercise_recommender.load_model() is None
    assert (recommender.load_model, recommender.load_recipe_model,
            exercise_recommender.load_model) == before
