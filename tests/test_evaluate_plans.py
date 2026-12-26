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


def test_a_nutrient_a_condition_rules_out_is_not_measured_against_a_target(evaluation, grid):
    # kidney disease leaves no potassium target to meet, as the doctor's review
    # screen says; counting those patients would mix them into the share that
    # meets it
    rows = []
    for patient_id in ("M30|hypertension|normal",
                       "M30|hypertension+chronic_kidney_disease|normal"):
        entry = grid[patient_id]
        rows.append(evaluation.audit_row(entry, "formula", evaluation.assess(entry), 0))
    with_target, kidney = rows
    assert with_target["coverage_potassium_mg"] > 0
    assert "coverage_potassium_mg" not in kidney
    assert kidney["coverage_fiber_g"] > 0
    summary = {row["metric"]: row["value"] for row in evaluation.audit_summary(rows)}
    assert summary["coverage_potassium_mg_patients"] == 1
    assert summary["coverage_potassium_mg_median"] == with_target["coverage_potassium_mg"]
    assert summary["coverage_fiber_g_patients"] == 2


def test_a_weeks_vitamin_a_is_also_given_without_mola(evaluation, grid):
    # Mola holds 2,680 µg RAE per 100 g and keeps it all in cooking. BDR-098
    # cooks 300 g of it for four (2,010 µg a serving), BDR-225 100 g for five
    # (536 µg)
    per_serving = {"BDR-098": 2010, "BDR-225": 536}
    assert evaluation.mola_vit_a() == pytest.approx(per_serving, abs=0.5)

    entry = grid["F30|none|normal"]
    result = evaluation.assess(entry)
    plan = result["nutrition"]["meal_plan"]
    dishes = [item for day in plan["days"] for lines in day["meals"].values() for item in lines]
    mola = [item for item in dishes if item.get("recipe_id") in per_serving]
    assert mola, "the week no longer has a mola dish: test another patient"
    row = evaluation.audit_row(entry, "formula", result, 0)
    assert row["mola_servings"] == sum(item["servings"] for item in mola)
    from_mola = sum(per_serving[item["recipe_id"]] * item["servings"] for item in mola)
    lost = from_mola / 7 / result["nutrition"]["targets"]["vit_a_ug"] * 100
    assert row["coverage_vit_a_ug"] - row["vit_a_pct_without_mola"] == pytest.approx(lost, abs=1)

    # and a week without mola loses nothing
    for item in mola:
        item["recipe_id"] = "BDR-097"
    row = evaluation.audit_row(entry, "formula", result, 0)
    assert (row["mola_servings"], row["vit_a_pct_without_mola"]) == (0, row["coverage_vit_a_ug"])
