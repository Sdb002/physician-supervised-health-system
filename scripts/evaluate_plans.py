"""Gate ablation and plan audit over a grid of synthetic patients.

Two evaluations for the paper that do not rest on the recommenders'
synthetic training labels. Both put every patient of a grid through the real
engine, src.api.services.build_assessment, the function the API calls.

1. Gate ablation. Each patient is assessed twice: as the app runs, and with
   the contraindication gate replaced by one that excludes nothing. Every
   output a physician reviews and a patient may see (top foods, suggested
   dishes, the foods to eat for each condition, the week of meals, the
   exercise prescription) is then checked against the patient's real
   exclusions: how many items carrying a tag the patient's conditions, age
   or sex exclude reach it. With the gate the count must be 0. Without it,
   the count is what ranking and planning alone would let through. The
   prescription caps how hard an exercise may be by fitness level, so it is
   made at all three levels (beginner, intermediate, advanced). The gate is
   switched off here, in this script, for the length of one call; the app
   itself has no way to switch it off.

2. Plan audit. The week the app plans (gate on) is measured against fixed
   targets: each day's sodium against the 2,000 mg limit, each day's energy
   against the patient's target, the week's average day against each
   nutrient target the patient has (kidney disease leaves none for
   potassium), the week's meat and egg against the HIES 2022 caps,
   variety across the week, and courses left empty.

Both run under the trained models as shipped ("ml") and under the
deterministic formula the app falls back to without them ("formula").

The grid: the seven reference-intake groups the recommenders are trained on
(scripts/train_recommenders.py, _DEMOGRAPHICS), every combination of six
conditions, and two body sizes. Diabetes, high blood pressure and anaemia
are given as lab values the engine bands itself; high cholesterol, chronic
kidney disease and knee osteoarthritis are recorded conditions, as the
intake form records them. Pregnancy is the seventh group. Every combination
is included, clinically unusual ones too: the point is to test the engine on
everything it can be given. All patients are synthetic.

    .venv\\Scripts\\python.exe scripts\\evaluate_plans.py              # about 13 minutes
    .venv\\Scripts\\python.exe scripts\\evaluate_plans.py --limit 20   # a quick check
    .venv\\Scripts\\python.exe scripts\\evaluate_plans.py --facts-only # dataset counts only

Writes thesis/results/dataset_facts.csv, gate_ablation_*.csv and
plan_audit_*.csv (a --limit run adds _sample to the names), and, when
matplotlib is installed (pip install -e ".[analysis]"), the figures
thesis/figures/gate_ablation.png and plan_audit.png.
"""

from __future__ import annotations

import argparse
import csv
import random
import statistics
import sys
import time
from collections import Counter
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime, timezone
from functools import lru_cache
from itertools import combinations
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.api import services  # noqa: E402
from src.clinical.contraindication import ExclusionSet, patient_populations  # noqa: E402
from src.core.config import REFERENCE_DIR, load_yaml  # noqa: E402
from src.db.models import Patient, Visit  # noqa: E402
from src.diet import meal_plan, recommender  # noqa: E402
from src.diet.food_db import food_index, load_foods  # noqa: E402
from src.diet.habits import food_habits  # noqa: E402
from src.diet.offered import offered_foods  # noqa: E402
from src.diet.recipe import load_recipes  # noqa: E402
from src.lifestyle import recommender as exercise_recommender  # noqa: E402
from src.lifestyle.exercise_db import INJURY_REGIONS, load_exercises  # noqa: E402

RESULTS_DIR = PROJECT_ROOT / "thesis" / "results"
FIGURES_DIR = PROJECT_ROOT / "thesis" / "figures"

# (sex, age, pregnant): one per reference-intake group, as in the training
# grid of scripts/train_recommenders.py
DEMOGRAPHICS = (
    ("male", 30, False), ("female", 30, False),
    ("male", 60, False), ("female", 60, False),
    ("male", 75, False), ("female", 75, False),
    ("female", 28, True),
)
PREGNANCY_TRIMESTER = 2  # recorded, so the pregnancy energy is added

# Lab values inside a band of data/reference/biomarker_ranges.yaml. Normal
# for every group (haemoglobin 13.5 g/dL is normal for men, women and
# pregnancy); a condition replaces its own values.
NORMAL_LABS = {"fasting_glucose": 90, "systolic_bp": 115, "diastolic_bp": 75, "hemoglobin": 13.5}
LAB_CONDITIONS = {
    "diabetes": {"fasting_glucose": 140},                     # diabetes range (>= 126 mg/dL)
    "hypertension": {"systolic_bp": 145, "diastolic_bp": 92},  # stage 2
    "anemia": {"hemoglobin": 9.5},                            # moderate, pregnant or not
}
RECORDED_CONDITIONS = ("high_cholesterol", "chronic_kidney_disease", "knee_osteoarthritis")
CONDITIONS = (*LAB_CONDITIONS, *RECORDED_CONDITIONS)

# Body mass index under the WHO cut-offs for Asian populations the engine
# uses (overweight from 23.0, obese from 27.5), at a fixed height per sex
BMI_LEVELS = {"normal": 22.0, "obese": 29.0}
HEIGHT_CM = {"male": 165.0, "female": 152.0}
ACTIVITY_LEVEL = "light"
FITNESS_LEVEL = "beginner"

# The visit date decides which fruit is in season (src.diet.household_fruit)
DEFAULT_MONTH = 11
ENERGY_TOLERANCE = 0.10  # a day within +/-10% of the energy target

# One serving of the main mola dish (BDR-098) holds two to three days' vitamin
# A, and mola's figure is the one vitamin A value FCTB 2013 prints in brackets
# (another method, or low quality; data/food/schema.md, correction 7). The
# audit therefore gives every week's vitamin A without mola as well.
MOLA = "F496"

BACKENDS = ("ml", "formula")
FOOD_OUTPUTS = ("top_foods", "top_recipes", "condition_eat", "meal_plan")
# The prescription caps how hard an exercise may be by fitness level, so a
# beginner never reaches most of what a condition rules out. Each patient's
# prescription is therefore also made at the two higher levels.
FITNESS_LEVELS = ("beginner", "intermediate", "advanced")
EXERCISE_OUTPUTS = tuple(f"exercise_{level}" for level in FITNESS_LEVELS)
OUTPUTS = (*FOOD_OUTPUTS, *EXERCISE_OUTPUTS)


# ---------------------------------------------------------------- the grid

def build_grid(month: int = DEFAULT_MONTH) -> list[dict]:
    """One entry per synthetic patient: an id, the Patient and Visit the
    engine is given, and the conditions it must derive from them."""
    combos = [c for r in range(len(CONDITIONS) + 1) for c in combinations(CONDITIONS, r)]
    visit_time = datetime(2026, month, 15, 6, 0, tzinfo=timezone.utc)
    grid = []
    for sex, age, pregnant in DEMOGRAPHICS:
        for combo in combos:
            for bmi_level, bmi in BMI_LEVELS.items():
                labs = dict(NORMAL_LABS)
                for condition in combo:
                    labs.update(LAB_CONDITIONS.get(condition, {}))
                height = HEIGHT_CM[sex]
                group = f"{sex[0].upper()}{age}{'-pregnant' if pregnant else ''}"
                patient_id = f"{group}|{'+'.join(combo) or 'none'}|{bmi_level}"
                patient = Patient(
                    name=f"Synthetic {patient_id}", sex=sex,
                    birth_year=date.today().year - age, height_cm=height,
                    pregnant=pregnant,
                    pregnancy_trimester=PREGNANCY_TRIMESTER if pregnant else None,
                    conditions=[c for c in combo if c in RECORDED_CONDITIONS],
                    dietary_restrictions=[], excluded_foods=[],
                    fitness_level=FITNESS_LEVEL, activity_level=ACTIVITY_LEVEL,
                )
                visit = Visit(weight_kg=round(bmi * (height / 100.0) ** 2, 1), biomarkers=labs)
                visit.created_at = visit_time
                expected = set(combo) | ({"pregnancy"} if pregnant else set())
                grid.append({"id": patient_id, "group": group, "sex": sex, "age": age,
                             "pregnant": pregnant, "bmi_level": bmi_level,
                             "conditions": combo, "expected": expected,
                             "patient": patient, "visit": visit})
    return grid


# ------------------------------------------------- switches for this script

@contextmanager
def gate_switched_off():
    """build_assessment takes the patient's exclusions from one call,
    src.api.services.excluded_tags. For the length of this block that call
    keeps the conditions, restrictions, populations and injuries it applied
    but excludes no tag, so nothing is filtered before ranking and planning.
    Restored on exit, whatever happens inside."""
    real = services.excluded_tags

    def nothing_excluded(*args, **kwargs) -> ExclusionSet:
        applied = real(*args, **kwargs)
        return ExclusionSet(frozenset(), frozenset(), applied.applied_conditions,
                            applied.applied_restrictions, applied.applied_populations,
                            applied.applied_injuries)

    services.excluded_tags = nothing_excluded
    try:
        yield
    finally:
        services.excluded_tags = real


@contextmanager
def backend(name: str):
    """"ml": the trained models as shipped. "formula": no model loads, so the
    engine ranks with the deterministic formula, as the app does when no
    model file is present (the same switch the tests use, tests/conftest.py)."""
    if name == "ml":
        if None in (recommender.load_model(), recommender.load_recipe_model(),
                    exercise_recommender.load_model()):
            raise SystemExit("a trained model did not load - run scripts/train_recommenders.py")
        yield
        return
    patched = [(recommender, "load_model"), (recommender, "load_recipe_model"),
               (exercise_recommender, "load_model")]
    saved = [(module, attr, getattr(module, attr)) for module, attr in patched]
    for module, attr, _ in saved:
        setattr(module, attr, lambda: None)
    try:
        yield
    finally:
        for module, attr, original in saved:
            setattr(module, attr, original)


# ------------------------------------------------------- reading a result

class Catalogue:
    """Tags of every food, dish and exercise, by id."""

    def __init__(self):
        foods = load_foods()
        self.food = {f.food_id: frozenset(f.tags) for f in foods}
        self.recipe = {r.recipe_id: frozenset(r.tags) for r in load_recipes(food_index(foods))}
        self.exercise = {e.exercise_id: frozenset(e.tags) for e in load_exercises()}

    def line_tags(self, item: dict) -> frozenset:
        if item.get("recipe_id"):
            return self.recipe[item["recipe_id"]]
        return self.food[item["food_id"]]


def exercise_plan(result: dict, entry: dict, fitness_level: str) -> dict:
    """The prescription build_assessment makes for this patient, at another
    fitness level: the same call (src.api.services.build_assessment), from
    the exercises this run's gate allowed - every exercise when the gate was
    off, since the run then recorded no excluded tag. run() checks that at
    the patient's own level this gives exactly the engine's prescription."""
    exercises = services.filter_items(load_exercises(),
                                      frozenset(result["exclusions"]["exercise_tags"]))
    return services.build_fitt_plan(
        age=result["age"], sex=entry["sex"], weight_kg=entry["visit"].weight_kg,
        bmi_category=result["anthropometrics"]["bmi_category"], fitness_level=fitness_level,
        overall_risk=result["overall_risk"], exercises=exercises, conditions=result["conditions"])


def output_items(result: dict, entry: dict,
                 catalogue: Catalogue) -> dict[str, list[tuple[str, frozenset]]]:
    """(id, tags) of every item in each output, in order; a week-plan line
    is identified by its day and meal as well, so a dish served twice
    counts twice."""
    nutrition = result["nutrition"]
    items = {
        "top_foods": [(f["food_id"], frozenset(f["tags"])) for f in nutrition["top_foods"]],
        "top_recipes": [(r["recipe_id"], frozenset(r["tags"])) for r in nutrition["top_recipes"]],
        "condition_eat": [(f["food_id"], frozenset(f["tags"]))
                          for guide in nutrition["condition_foods"] for f in guide["eat"]],
        "meal_plan": [(f"{day['weekday']}:{meal}:{item.get('recipe_id') or item['food_id']}",
                       catalogue.line_tags(item))
                      for day in nutrition["meal_plan"]["days"]
                      for meal, lines in day["meals"].items() for item in lines],
    }
    for level in FITNESS_LEVELS:
        plan = (result["exercise_plan"] if level == entry["patient"].fitness_level
                else exercise_plan(result, entry, level))
        items[f"exercise_{level}"] = [(e["exercise_id"], catalogue.exercise[e["exercise_id"]])
                                      for entries in plan["type"].values() for e in entries]
    return items


def hits(items: list[tuple[str, frozenset]], tags: frozenset) -> list[str]:
    return [item_id for item_id, item_tags in items if item_tags & tags]


# --------------------------------------------------------------- the rules

def gate_rules() -> tuple[dict, dict]:
    """The food and exercise tags each rule of
    data/reference/contraindications.yaml excludes: one per condition, one
    per population (adults 65 and over; each sex)."""
    rules = load_yaml(REFERENCE_DIR / "contraindications.yaml")
    conditions = {key: (frozenset(rule.get("exclude_food_tags") or ()),
                        frozenset(rule.get("exclude_exercise_tags") or ()))
                  for key, rule in rules["conditions"].items()}
    populations = {key: (frozenset(), frozenset(rule.get("exclude_exercise_tags") or ()))
                   for key, rule in (rules.get("populations") or {}).items()}
    return conditions, populations


# -------------------------------------------------------------- evaluation

def assess(entry: dict) -> dict:
    result = services.build_assessment(entry["patient"], entry["visit"])
    derived = set(result["conditions"])
    if derived != entry["expected"]:
        raise SystemExit(f"{entry['id']}: the engine derived {sorted(derived)}, "
                         f"the grid meant {sorted(entry['expected'])} - check the lab values")
    return result


def ablation_rows(entry: dict, backend_name: str, gated: dict, ungated: dict,
                  catalogue: Catalogue, rules: tuple[dict, dict]) -> list[dict]:
    """One row per gate setting: the items reaching each output that the
    patient's own exclusions (from the gated run) leave out, in total and
    per rule that applies to the patient."""
    condition_rules, population_rules = rules
    excluded = (frozenset(gated["exclusions"]["food_tags"]),
                frozenset(gated["exclusions"]["exercise_tags"]))

    def tags_for(output: str, food_and_exercise: tuple[frozenset, frozenset]) -> frozenset:
        return food_and_exercise[1] if output in EXERCISE_OUTPUTS else food_and_exercise[0]

    applied = {key: condition_rules[key] for key in gated["conditions"] if key in condition_rules}
    applied |= {key: population_rules[key]
                for key in patient_populations(
                    gated["age"], entry["sex"], pregnant=entry["pregnant"],
                    trimester=entry["patient"].pregnancy_trimester)}
    rows = []
    for gate, result in (("on", gated), ("off", ungated)):
        items = output_items(result, entry, catalogue)
        row = {"patient": entry["id"], "backend": backend_name, "gate": gate,
               "group": entry["group"], "bmi_level": entry["bmi_level"],
               "conditions": "+".join(sorted(gated["conditions"])) or "none",
               "excluded_food_tags": " ".join(sorted(excluded[0])),
               "excluded_exercise_tags": " ".join(sorted(excluded[1]))}
        for output in OUTPUTS:
            found = hits(items[output], tags_for(output, excluded))
            row[f"{output}_items"] = len(items[output])
            row[f"{output}_excluded"] = len(found)
            row[f"{output}_excluded_ids"] = " ".join(found)
        row["meal_plan_days_with_excluded"] = len(
            {line.split(":")[0] for line in hits(items["meal_plan"], excluded[0])})
        # per rule: only the outputs the rule has tags for
        row["_per_rule"] = {
            key: {output: len(hits(items[output], tags_for(output, rule)))
                  for output in OUTPUTS if tags_for(output, rule)}
            for key, rule in applied.items()
        }
        rows.append(row)
    return rows


def _non_staple_dishes(plan: dict) -> list[tuple[str, str, str]]:
    return [(day["weekday"], meal, item["recipe_id"])
            for day in plan["days"] for meal, lines in day["meals"].items()
            for item in lines if item.get("recipe_id") and item["course"] != "staple"]


@lru_cache(maxsize=1)
def mola_vit_a() -> dict[str, float]:
    """recipe id -> the vitamin A (µg RAE) mola gives one serving of it."""
    foods = food_index(load_foods())
    without = replace(foods[MOLA], nutrients={**foods[MOLA].nutrients, "vit_a_ug": 0.0})
    rest = {r.recipe_id: r.per_serving["vit_a_ug"] for r in load_recipes({**foods, MOLA: without})}
    return {r.recipe_id: r.per_serving["vit_a_ug"] - rest[r.recipe_id]
            for r in load_recipes(foods) if any(food_id == MOLA for food_id, _ in r.ingredients)}


def _without_mola(nutrition: dict) -> tuple[float, int]:
    """The week's servings of mola, and the percentage of the vitamin A
    target its average day would cover had mola none."""
    plan = nutrition["meal_plan"]
    served = [(mola_vit_a()[item["recipe_id"]], item["servings"])
              for day in plan["days"] for lines in day["meals"].values()
              for item in lines if item.get("recipe_id") in mola_vit_a()]
    if not served:
        return 0, plan["coverage"]["vit_a_ug"]
    left = plan["totals"]["vit_a_ug"] - sum(ug * n for ug, n in served) / len(plan["days"])
    return (sum(n for _, n in served),
            meal_plan.coverage({**plan["totals"], "vit_a_ug": left}, nutrition["targets"])["vit_a_ug"])


def audit_days(entry: dict, backend_name: str, result: dict) -> list[dict]:
    """One row per planned day: its energy against the target and its
    sodium, with the cooking salt it was given and the salt its recipes
    call for."""
    plan = result["nutrition"]["meal_plan"]
    return [{"patient": entry["id"], "backend": backend_name, "group": entry["group"],
             "day": day["day"], "weekday": day["weekday"],
             "kcal": day["totals"]["kcal"], "target_kcal": plan["target_kcal"],
             "energy_pct_of_target": round(day["totals"]["kcal"] / plan["target_kcal"] * 100, 2),
             "sodium_mg": day["totals"]["sodium_mg"],
             "salt_g": day["salt_g"], "recipe_salt_g": day["recipe_salt_g"]}
            for day in plan["days"]]


def audit_row(entry: dict, backend_name: str, result: dict, excluded_items: int) -> dict:
    """The week the app plans for this patient, against fixed targets."""
    nutrition = result["nutrition"]
    plan = nutrition["meal_plan"]
    target = plan["target_kcal"]
    limit = nutrition["limits"].get("sodium_mg")
    days = plan["days"]
    kcal = [day["totals"]["kcal"] for day in days]
    sodium = [day["totals"]["sodium_mg"] for day in days]
    ratios = [k / target for k in kcal]
    dishes = _non_staple_dishes(plan)
    servings = Counter(recipe_id for *_, recipe_id in dishes)
    breakfast = {recipe_id for _, meal, recipe_id in dishes if meal == "breakfast"}
    staples = {item["recipe_id"] for day in days for lines in day["meals"].values()
               for item in lines if item.get("course") == "staple"}
    fruits = {item["food_id"] for day in days for item in day["meals"].get("snack", [])}
    coverage = plan["coverage"]
    untracked = set(plan.get("untracked") or ())
    emphasized = [n for n in nutrition["emphasize"] if n in coverage and n not in untracked]
    exercise_groups = result["exercise_plan"]["type"]
    mola_servings, vit_a_without_mola = _without_mola(nutrition)
    row = {
        "patient": entry["id"], "backend": backend_name, "group": entry["group"],
        "sex": entry["sex"], "age": result["age"], "pregnant": entry["pregnant"],
        "bmi_level": entry["bmi_level"], "bmi_category": result["anthropometrics"]["bmi_category"],
        "conditions": "+".join(sorted(result["conditions"])) or "none",
        "n_conditions": len(entry["conditions"]) + entry["pregnant"],
        "target_kcal": target,
        "kcal_day_min": min(kcal), "kcal_day_max": max(kcal),
        "energy_ratio_mean": round(statistics.mean(ratios), 4),
        "energy_ratio_min": round(min(ratios), 4), "energy_ratio_max": round(max(ratios), 4),
        "days_energy_within_10pct": sum(abs(r - 1) <= ENERGY_TOLERANCE for r in ratios),
        "sodium_limit_mg": limit,
        "sodium_day_min": min(sodium), "sodium_day_max": max(sodium),
        "days_sodium_over_limit": sum(s > limit for s in sodium) if limit else 0,
        "salt_g_mean": plan["salt_g"], "recipe_salt_g_mean": plan["recipe_salt_g"],
        "days_salt_reduced": sum(day["salt_g"] < day["recipe_salt_g"] for day in days),
        "dish_lines": len(dishes), "distinct_dishes": len(servings),
        "max_servings_one_dish": max(servings.values(), default=0),
        "distinct_breakfast_dishes": len(breakfast), "distinct_staples": len(staples),
        "distinct_fruits": len(fruits),
        "unfilled_courses": len(services.unfilled_courses(plan)),
        # the week's meat and egg against HIES 2022's national grams (engine
        # 0.15.0); no egg cap for a patient who eats no fish or meat
        **{f"{kind}_g_week": (plan.get("household_caps") or {}).get(f"{kind}_g", {}).get("planned", "")
           for kind in ("meat", "egg")},
        **{f"{kind}_g_cap": (plan.get("household_caps") or {}).get(f"{kind}_g", {}).get("cap", "")
           for kind in ("meat", "egg")},
        "emphasized": " ".join(emphasized),
        "emphasized_min_coverage": min((coverage[n] for n in emphasized), default=""),
        "emphasized_below_100": sum(coverage[n] < 100 for n in emphasized),
        "mola_servings": mola_servings, "vit_a_pct_without_mola": vit_a_without_mola,
        "exercises": sum(len(v) for v in exercise_groups.values()),
        "exercise_groups": " ".join(sorted(g for g, v in exercise_groups.items() if v)),
        "excluded_items_any_output": excluded_items,
        "scoring_backend": nutrition["scoring_backend"],
        "recipe_scoring_backend": nutrition["recipe_scoring_backend"],
        "exercise_scoring_backend": result["exercise_plan"]["scoring_backend"],
    }
    # A nutrient a condition rules out has no target to be measured against,
    # so its cell stays blank (potassium with kidney disease)
    for nutrient, value in sorted(coverage.items()):
        if nutrient not in nutrition["ruled_out"]:
            row[f"coverage_{nutrient}"] = value
    return row


# ------------------------------------------------------------- summaries

def ablation_summary(rows: list[dict]) -> list[dict]:
    """Per backend, gate setting, rule and output: of the patients the rule
    applies to, how many had at least one excluded item reach the output,
    and how many such items there were. "any" is every rule at once, over
    every patient."""
    summary = []
    keys = sorted({(r["backend"], r["gate"]) for r in rows})
    for backend_name, gate in keys:
        subset = [r for r in rows if r["backend"] == backend_name and r["gate"] == gate]
        for output in OUTPUTS:
            counts = [r[f"{output}_excluded"] for r in subset]
            summary.append(_summary_row(backend_name, gate, "any", output, counts))
        rules = sorted({key for r in subset for key in r["_per_rule"]})
        for rule in rules:
            for output in OUTPUTS:
                counts = [r["_per_rule"][rule][output] for r in subset
                          if output in r["_per_rule"].get(rule, {})]
                if counts:
                    summary.append(_summary_row(backend_name, gate, rule, output, counts))
    return summary


def _summary_row(backend_name, gate, rule, output, counts) -> dict:
    affected = sum(c > 0 for c in counts)
    return {"backend": backend_name, "gate": gate, "rule": rule, "output": output,
            "patients": len(counts), "patients_with_excluded": affected,
            "share_with_excluded": round(affected / len(counts), 4) if counts else "",
            "excluded_items_total": sum(counts),
            "excluded_items_mean": round(statistics.mean(counts), 3) if counts else "",
            "excluded_items_max": max(counts, default=0)}


def _quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return float("nan")
    position = (len(ordered) - 1) * q
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def audit_summary(rows: list[dict]) -> list[dict]:
    """Per backend: the week-level figures over every patient, as
    (metric, value) rows, and each nutrient's coverage of its daily target
    by the week's average day, over every patient with a target for it and
    over the patients for whom the nutrient is emphasized."""
    summary = []
    for backend_name in sorted({r["backend"] for r in rows}):
        subset = [r for r in rows if r["backend"] == backend_name]
        patient_days = 7 * len(subset)
        ratios_min = [r["energy_ratio_min"] for r in subset]
        ratios_max = [r["energy_ratio_max"] for r in subset]
        means = [r["energy_ratio_mean"] for r in subset]

        def add(metric, value, note=""):
            summary.append({"backend": backend_name, "metric": metric, "value": value,
                            "note": note})

        add("patients", len(subset))
        add("patient_days", patient_days)
        add("patient_days_sodium_over_limit", sum(r["days_sodium_over_limit"] for r in subset))
        add("sodium_day_max_mg", max(r["sodium_day_max"] for r in subset))
        add("sodium_day_median_of_patient_max_mg",
            _quantile([r["sodium_day_max"] for r in subset], 0.5))
        add("patient_days_salt_reduced", sum(r["days_salt_reduced"] for r in subset),
            "days whose cooking salt was cut below the recipes' to stay under the limit")
        add("salt_g_mean_over_patients", round(statistics.mean(r["salt_g_mean"] for r in subset), 2))
        add("recipe_salt_g_mean_over_patients",
            round(statistics.mean(r["recipe_salt_g_mean"] for r in subset), 2))
        add("patient_days_energy_within_10pct",
            sum(r["days_energy_within_10pct"] for r in subset))
        add("energy_ratio_mean_median", round(_quantile(means, 0.5), 4))
        add("energy_ratio_day_min", min(ratios_min))
        add("energy_ratio_day_max", max(ratios_max))
        for kind in ("meat", "egg"):
            capped = [r for r in subset if r[f"{kind}_g_cap"] != ""]
            add(f"patients_{kind}_over_cap",
                sum(r[f"{kind}_g_week"] > r[f"{kind}_g_cap"] for r in capped),
                f"week's {kind} above 7 x HIES 2022 grams a day; must be 0")
            add(f"{kind}_g_week_median", _quantile([r[f"{kind}_g_week"] for r in capped], 0.5),
                f"grams a week, of {len(capped)} patients held to the cap")
        add("patients_with_unfilled_courses", sum(r["unfilled_courses"] > 0 for r in subset))
        add("unfilled_courses_total", sum(r["unfilled_courses"] for r in subset))
        add("distinct_dishes_median", _quantile([r["distinct_dishes"] for r in subset], 0.5))
        add("distinct_dishes_min", min(r["distinct_dishes"] for r in subset))
        add("dish_lines_median", _quantile([r["dish_lines"] for r in subset], 0.5))
        add("max_servings_one_dish_max", max(r["max_servings_one_dish"] for r in subset))
        add("distinct_breakfast_dishes_median",
            _quantile([r["distinct_breakfast_dishes"] for r in subset], 0.5))
        add("distinct_breakfast_dishes_min", min(r["distinct_breakfast_dishes"] for r in subset))
        add("distinct_fruits_median", _quantile([r["distinct_fruits"] for r in subset], 0.5))
        add("patients_with_excluded_items", sum(r["excluded_items_any_output"] > 0 for r in subset),
            "gate on: must be 0")
        nutrients = sorted({k[len("coverage_"):] for r in subset for k in r
                            if k.startswith("coverage_")})
        for nutrient in nutrients:
            values = [r[f"coverage_{nutrient}"] for r in subset if f"coverage_{nutrient}" in r]
            add(f"coverage_{nutrient}_patients", len(values),
                "patients with a daily target for it (a condition can rule one out)")
            add(f"coverage_{nutrient}_median", _quantile(values, 0.5),
                "% of target, patients with a target for it")
            add(f"coverage_{nutrient}_p10", round(_quantile(values, 0.1), 1))
            add(f"coverage_{nutrient}_share_ge_100", round(sum(v >= 100 for v in values) / len(values), 4))
            emphasized = [r[f"coverage_{nutrient}"] for r in subset
                          if nutrient in r["emphasized"].split()]
            if emphasized:
                add(f"coverage_{nutrient}_emphasized_patients", len(emphasized))
                add(f"coverage_{nutrient}_emphasized_median", _quantile(emphasized, 0.5),
                    "% of target, patients for whom it is emphasized")
                add(f"coverage_{nutrient}_emphasized_share_ge_100",
                    round(sum(v >= 100 for v in emphasized) / len(emphasized), 4))
        add("patients_with_mola", sum(r["mola_servings"] > 0 for r in subset),
            "weeks with a serving of mola, whose vitamin A FCTB prints in brackets")
        without = [r["vit_a_pct_without_mola"] for r in subset]
        add("vit_a_pct_without_mola_median", _quantile(without, 0.5),
            "% of the vitamin A target had mola none, all patients")
        add("vit_a_pct_without_mola_share_ge_100",
            round(sum(v >= 100 for v in without) / len(without), 4))
    return summary


def dataset_facts() -> list[dict]:
    """The dataset figures the paper quotes, counted from the tables the
    engine loads (not from documentation), with the share of a home-cooked
    dish's sodium that is the salt the cook adds - the reason the planner
    rations salt rather than choosing low-sodium dishes."""
    foods = load_foods()
    recipes = load_recipes(food_index(foods))
    exercises = load_exercises()
    corrections = PROJECT_ROOT / "data" / "food" / "corrections_log.csv"
    with open(corrections, encoding="utf-8-sig", newline="") as f:
        corrected_cells = list(csv.DictReader(f))
    correction_rules = Counter(row["rule"] for row in corrected_cells)
    # the nutrients no source gives for a food, which the engine reads as 0
    with open(PROJECT_ROOT / "data" / "food" / "bd_food.csv", encoding="utf-8-sig", newline="") as f:
        gaps = [row["not_reported"].split("|") for row in csv.DictReader(f) if row["not_reported"]]
    salted = [r.salt_sodium_mg / r.per_serving["sodium_mg"] for r in recipes
              if r.salt_g > 0 and r.per_serving.get("sodium_mg", 0) > 0]
    by_source = Counter((f.source or "").split()[0] for f in foods)
    facts = [
        ("foods", len(foods), "data/food/bd_food.csv"),
        *((f"foods_from_{name}", count, "first word of the source column")
          for name, count in sorted(by_source.items())),
        ("foods_tagged_bangladeshi", sum("bangladeshi" in f.tags for f in foods),
         "in FCTB 2013 or used in a household recipe"),
        ("foods_with_folate", sum(f.nutrients["folate_ug"] > 0 for f in foods),
         "folate above 0 from the row's own table (engine 0.16.0)"),
        ("foods_tagged_bangladeshi_with_folate",
         sum(f.nutrients["folate_ug"] > 0 and "bangladeshi" in f.tags for f in foods), ""),
        ("foods_with_a_nutrient_not_reported", len(gaps),
         "not_reported column: no source gives the value, stored as 0 (engine 0.18.0)"),
        ("nutrient_cells_not_reported", sum(map(len, gaps)), ""),
        ("corrected_foods", len({row["food_id"] for row in corrected_cells}),
         "foods with at least one row in data/food/corrections_log.csv"),
        ("corrected_food_cells", len(corrected_cells), "data/food/corrections_log.csv rows"),
        *((f"corrected_food_cells: {rule}", count, "by the log's rule column")
          for rule, count in correction_rules.most_common()),
        ("recipes", len(recipes), "data/recipe/recipes.csv"),
        ("recipe_ingredient_rows", sum(len(r.ingredients) for r in recipes), ""),
        ("foods_used_in_recipes", len({food_id for r in recipes for food_id, _ in r.ingredients}), ""),
        ("recipe_steps", sum(len(r.steps) for r in recipes), ""),
        ("foods_offered", len(offered_foods(foods, food_habits(recipes))),
         "the foods the engine suggests by themselves before a patient's own exclusions "
         "(src.diet.offered); the food model is judged on these"),
        ("recipes_plannable", sum(meal_plan.plannable(r) for r in recipes),
         "the dishes the planner may schedule (src.diet.meal_plan.plannable); "
         "the recipe model is judged on these"),
        ("recipes_everyday", sum(meal_plan.everyday(r) for r in recipes),
         "nationwide and cooked at least a few times a month (src.diet.meal_plan.everyday)"),
        ("recipes_with_added_salt", len(salted), ""),
        ("salt_share_of_recipe_sodium_median", round(statistics.median(salted), 3),
         "salt sodium / dish sodium per serving, recipes with added salt"),
        ("exercises", len(exercises), "data/lifestyle/exercises.csv"),
        *((f"exercises_{category}", count, "")
          for category, count in sorted(Counter(e.category for e in exercises).items())),
        ("exercises_with_bangla_name", sum(bool(e.name_bn) for e in exercises),
         "data/lifestyle/raw/exercise_names_bn.csv (engine 0.16.0)"),
        # what each injured region's rule removes (contraindications.yaml injuries)
        *((f"exercises_tagged_injury_{region}", sum(f"injury_{region}" in e.tags for e in exercises),
           "rated avoid with an injury there")
          for region in INJURY_REGIONS),
    ]
    # What each food rule of the gate has to remove, and how much of it the
    # planner would reach anyway: it plans everyday dishes first and never
    # plans some dishes at all (src.diet.meal_plan.plannable). Read beside the
    # gate ablation, this says why a rule did or did not matter there.
    condition_rules, _ = gate_rules()
    for tag in sorted({t for food_tags, _ in condition_rules.values() for t in food_tags}):
        tagged = [r for r in recipes if tag in r.tags]
        facts += [
            (f"recipes_tagged_{tag}", len(tagged), ""),
            (f"recipes_tagged_{tag}_plannable", sum(meal_plan.plannable(r) for r in tagged), ""),
            (f"recipes_tagged_{tag}_plannable_everyday",
             sum(meal_plan.plannable(r) and meal_plan.everyday(r) for r in tagged), ""),
            (f"foods_tagged_{tag}", sum(tag in f.tags for f in foods), ""),
        ]
    return [{"fact": name, "value": value, "note": note} for name, value, note in facts]


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(k for row in rows for k in row if not k.startswith("_")))
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {path.relative_to(PROJECT_ROOT)}")


# ----------------------------------------------------------------- main

def run(limit: int | None = None, month: int = DEFAULT_MONTH,
        backends: tuple[str, ...] = BACKENDS) -> tuple[list[dict], list[dict], list[dict]]:
    grid = build_grid(month)
    if limit:
        # a fixed sample spread over the grid, for a quick check
        picked = sorted(random.Random(0).sample(range(len(grid)), min(limit, len(grid))))
        grid = [grid[i] for i in picked]
    catalogue = Catalogue()
    rules = gate_rules()
    ablation, audit, days = [], [], []
    for backend_name in backends:
        started = time.perf_counter()
        with backend(backend_name):
            for index, entry in enumerate(grid, 1):
                gated = assess(entry)
                with gate_switched_off():
                    ungated = services.build_assessment(entry["patient"], entry["visit"])
                for result in (gated, ungated):
                    if exercise_plan(result, entry, entry["patient"].fitness_level) \
                            != result["exercise_plan"]:
                        raise SystemExit("exercise_plan() no longer makes the engine's "
                                         "prescription - update it to match build_assessment")
                rows = ablation_rows(entry, backend_name, gated, ungated, catalogue, rules)
                ablation += rows
                gated_excluded = sum(rows[0][f"{output}_excluded"] for output in OUTPUTS)
                audit.append(audit_row(entry, backend_name, gated, gated_excluded))
                days += audit_days(entry, backend_name, gated)
                if index % 100 == 0 or index == len(grid):
                    print(f"  {backend_name}: {index}/{len(grid)} patients "
                          f"({time.perf_counter() - started:.0f} s)")
    return ablation, audit, days


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, help="assess only this many patients, spread over the grid")
    parser.add_argument("--month", type=int, default=DEFAULT_MONTH,
                        help="month of the visit, which decides the fruit in season (default 11)")
    parser.add_argument("--backends", default=",".join(BACKENDS),
                        help="comma-separated: ml, formula (default both)")
    parser.add_argument("--no-figures", action="store_true", help="write the CSV files only")
    parser.add_argument("--facts-only", action="store_true",
                        help="write thesis/results/dataset_facts.csv only (a few seconds)")
    args = parser.parse_args(argv)
    backends = tuple(b.strip() for b in args.backends.split(",") if b.strip())
    unknown = set(backends) - set(BACKENDS)
    if unknown:
        parser.error(f"unknown backend(s) {sorted(unknown)}")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(RESULTS_DIR / "dataset_facts.csv", dataset_facts())
    if args.facts_only:
        return

    ablation, audit, days = run(args.limit, args.month, backends)
    if any(r["excluded_items_any_output"] for r in audit):
        raise SystemExit("an excluded item reached an output with the gate on - guarantee 2 is broken")

    suffix = "" if not args.limit else "_sample"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(RESULTS_DIR / f"gate_ablation_patients{suffix}.csv", ablation)
    write_csv(RESULTS_DIR / f"gate_ablation_summary{suffix}.csv", ablation_summary(ablation))
    write_csv(RESULTS_DIR / f"plan_audit_patients{suffix}.csv", audit)
    write_csv(RESULTS_DIR / f"plan_audit_summary{suffix}.csv", audit_summary(audit))
    write_csv(RESULTS_DIR / f"plan_audit_days{suffix}.csv", days)
    if not args.no_figures and not args.limit:
        try:
            from scripts.plot_evaluation import plot_all
        except ImportError as error:
            print(f"figures skipped ({error}); install matplotlib: pip install -e \".[analysis]\"")
        else:
            for path in plot_all(RESULTS_DIR, FIGURES_DIR):
                print(f"wrote {path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
