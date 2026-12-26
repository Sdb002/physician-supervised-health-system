"""Train the three suitability models: the two of src.diet.recommender — one
for single foods, one for household recipes — each ranking its own section of
the diet recommendation, and the exercise model of src.lifestyle.recommender,
which ranks each group of the exercise prescription (see "the exercise
model" below; everything above it is about the two diet models).

Run from the project root:  .venv\\Scripts\\python.exe scripts\\train_recommenders.py
                            (add --only food, recipe or exercise to train one)

There is no real preference/interaction data anywhere in this repo, so
labels are constructed
from a synthetic grid of patient archetypes, built entirely from the app's
own real reference data (data/reference/*.yaml via
src.clinical.deficiency.nutrient_targets), scored by a richer suitability
function than src.diet.matcher's deterministic formula: the same formula plus
a per-nutrient saturation cap, a citation-grounded food-group prior, a
heme-iron bioavailability interaction, and a continuous sodium-excess penalty
(see compute_food_label()/compute_recipe_label() below for the citations). A
tree ensemble can represent that added structure; a linear model structurally
cannot — that distinction is the actual evidence this script produces, via a
five-way comparison per model (hand-tuned formula vs. a fitted
LinearRegression vs. an untuned GradientBoostingRegressor vs. a
hyperparameter-tuned RandomForest vs. a tuned HistGradientBoostingRegressor)
evaluated on patient archetypes the model never trained on.
RandomForest/HistGradientBoosting are tuned by a randomized search
(three grouped folds, optimizing the held-out ranking metric below) rather
than hand-picked constants — see tune() below.

The comparison is a nested cross-validation (Varma & Simon 2006, BMC
Bioinformatics 7:91, doi:10.1186/1471-2105-7-91): each of the five outer
folds runs that search again on its own training archetypes, so the
archetypes a tuned model is judged on took no part in choosing its
hyperparameters, nor in choosing which of the two tuned models to keep — see
evaluate() below. The model that is shipped comes out of the same search run
once more on every archetype; what the outer folds measure is that whole
procedure.

Holding a patient type out is not enough by itself, because the label cannot
tell some types apart (a man and a woman of 35 get the same exercises, scored
alike), and the answer to a list held out is then in the training rows under
another type's name. So types with a list the label scores alike are held out
together, in the evaluation and in every search — see twin_blocks() below.

The archetypes cover every patient the engine can describe: each reference
intake group (sex, age band, pregnancy) x each combination of findings x each
recorded condition that rules a nutrient out of the emphasis (potassium in
chronic kidney disease). Every archetype is scored under its full emphasis,
which the suggestion lists are ranked on, under the emphasis of its one
finding alone, which that condition's "foods to eat" are ranked on, and under
the shorter lists the meal planner moves through as the day's nutrients fill
up, down to none — see _emphasis_variants(). tests/test_training_grid.py
holds the grid to what the app asks about each kind of patient.

The models are judged the way they are used: one patient, one list to rank.
Every (archetype, emphasis) is a query; within it a model's scores are
compared with the label over the items the app actually ranks (the foods it
suggests on their own, the dishes it plans from), each weighted as the app
weights it before sorting (for a dish its household familiarity, for a food
the meals a week it is eaten at and its usual portion), by Spearman correlation and by how much of the model's top ten the
label also ranks in its top ten. Training labels carry noise
(LABEL_NOISE_STD); evaluation is against the noise-free label, so the
numbers say how well a model recovered the suitability function, not how
well it fits the noise.

The two tuned models are fitted under monotonic constraints (see
monotonic_constraints()): whatever else they learn, more of a nutrient never
lowers a score and more sodium never raises one.

The recipe label is the food label applied per serving. Both are a
nutritional fit and nothing else: how commonly a dish is cooked at home (the
recipe dataset's 1-10 score) is not learned but applied afterwards, by
src.diet.matcher.familiar_score, to a model's fit exactly as to the
formula's — so the evaluation applies it to label and prediction alike.

This script must be run from the project's own .venv (64-bit Python,
matching the running app) — the saved artifacts are version-pinned to the
sklearn build that trains them (see src.diet.recommender), so training under
a different interpreter/environment than the one serving requests would
immediately trip that check and fall back to the deterministic formula.

The exercise model follows the same method on its own patient grid (sex and
age, pregnancy, every combination of four conditions, fitness level and
starting intensity, obesity: 1,120 patient types), each put through the
app's own safety gate and plannable rules; a query is one group of one
patient's prescription, judged by Spearman correlation and top-3 agreement.

Outputs, per model (<kind> = food | recipe | exercise):
  data/models/<kind>_recommender.joblib          the trained model (committed)
  data/models/<kind>_recommender_metrics.json    five-way comparison, every
                                                 fold's search, the shipped
                                                 params, permutation importance
  thesis/results/<kind>_recommender_comparison.csv   the five-way comparison
  thesis/results/<kind>_recommender_nested_cv.csv    per outer fold: what each
                                                 search chose and how it scored
"""

import argparse
import csv
import json
import sys
import time
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations
from pathlib import Path

import joblib
import numpy as np
import sklearn
from joblib import Parallel, delayed
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import rankdata, spearmanr
from sklearn.ensemble import (
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import make_scorer, mean_absolute_error, r2_score
from sklearn.model_selection import GroupKFold, ParameterSampler

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.clinical import deficiency  # noqa: E402
from src.clinical.contraindication import excluded_tags, filter_items  # noqa: E402
from src.diet import recommender  # noqa: E402
from src.diet.food_db import (  # noqa: E402
    food_index,
    load_foods,
    untracked_nutrients,
)
from src.diet.habits import (  # noqa: E402
    food_habits,
    meals_per_week_map,
    median_meals_per_week,
    portion_map,
)
from src.diet.matcher import (  # noqa: E402
    _density_score,
    _emphasis_score,
    food_baseline_score,
    frequency_multiplier,
    meal_frequency_weight,
)
from src.diet.meal_plan import plannable  # noqa: E402
from src.diet.offered import offered_foods  # noqa: E402
from src.diet.recipe import load_recipes  # noqa: E402
from src.lifestyle import ranking as exercise_ranking  # noqa: E402
from src.lifestyle import recommender as exercise_recommender  # noqa: E402
from src.lifestyle.exercise_db import PLAN_GROUPS, load_exercises  # noqa: E402

RESULTS_DIR = PROJECT_ROOT / "thesis" / "results"

RANDOM_STATE = 42
# Target variants per archetype: the reference intakes as they are, then any
# further ones jittered by TARGET_JITTER_PCT. One is enough: with a second,
# jittered variant the frame is twice the size and ranks held-out patients no
# better, the jittered ones included (0.9970 against 0.9972 for foods).
NOISE_REPEATS = 1
TARGET_JITTER_PCT = 0.10
EMPHASIS_SUBSETS = 3           # random shorter emphasis lists per target variant
N_FOLDS = 5                    # outer folds: the archetypes a model is judged on
TOP_K = 10                     # the app lists ten foods and ten dishes

# Mirrors src.diet.meal_plan._EMPHASIS_SATURATION: once a nutrient's ratio
# passes this, more of it stops adding to the label — the same
# diminishing-returns idea meal_plan already applies across a whole day,
# applied here to a single item's label so the model learns it too.
SATURATION_CAP = 1.5
# Heme iron (meat/fish/egg) is absorbed at meaningfully higher bioavailability
# than non-heme (plant) iron — same physiology already cited in
# src/clinical/rules/deficiency_map.yaml's anemia rationale re: vitamin C
# enhancing non-heme absorption (Hallberg et al. 1989).
HEME_BONUS = 0.5
# An item is only penalized once it alone supplies more than this share of
# the day's sodium ceiling (WHO 2012, <2000 mg/day) — below that a
# high-sodium tag alone (already a hard exclusion for hypertension patients
# via the gate) is doing the real work; this is a *softer*, continuous
# signal for everyone else.
SODIUM_SOFT_THRESHOLD = 0.15
SODIUM_PENALTY = 1.0
# Prevents trivial R^2=1.0 memorization of a deterministic function of the
# input features. This is NOT what justifies a nonlinear model over a linear
# one — the saturation cap, heme interaction, sodium penalty and the
# finding-by-food-group priors are (genuine threshold/interaction
# structure a sum-of-ratios can't represent). Added to the training labels
# only: models are evaluated against the label without it.
LABEL_NOISE_STD = 0.05

# GradientBoostingRegressor is kept deliberately UNTUNED — a reference point
# showing that boosting without care underperforms both the tuned bagging
# model and the tuned histogram-boosting model below, not a shipping
# candidate. random_state pinned for reproducibility, nothing else touched.
GRADIENT_BOOSTING_PARAMS = dict(random_state=RANDOM_STATE)

# Search spaces for the two candidates that DO get tuned (see tune() below).
# Ranges bound tree complexity deliberately: an unconstrained RandomForest
# grows fully-depth trees that memorize individual rows, which on a few
# hundred thousand synthetic rows serializes to several hundred MB and is
# pointless besides (this app only ever ranks <=700 candidates per request;
# it doesn't need leaf-per-row resolution).
RANDOM_FOREST_SEARCH_SPACE = {
    "n_estimators": [100, 150],
    "max_depth": [10, 12, 14, 18],
    "min_samples_leaf": [1, 2, 3, 5, 8],
}
# Each tree is grown on a bootstrap sample of this share of the rows: the
# frame repeats every item across several hundred patient contexts, so a
# tenth of it still shows a tree every item dozens of times, at a tenth of
# the cost (and a quarter of the rows ranked held-out patients no better).
RANDOM_FOREST_MAX_SAMPLES = 0.1
HIST_GRADIENT_BOOSTING_SEARCH_SPACE = {
    "max_iter": [300, 500],
    "max_leaf_nodes": [31, 63, 127],
    "learning_rate": [0.05, 0.1, 0.2],
    "l2_regularization": [0.0, 0.1, 1.0],
    "min_samples_leaf": [5, 10, 20],
}
# The search's own folds, inside the evaluation's (nested cross-validation,
# see evaluate()): every outer fold runs the search on its training rows
# alone, split TUNING_CV_FOLDS ways by held_out_folds() like the evaluation
# itself. One search over every archetype, followed by an
# evaluation that holds out archetypes the search has already scored its
# candidates on, lets a tuned model's figure come out too high (Varma & Simon
# 2006); evaluate() still works that figure out, to put a size on it. Coarser
# than the N_FOLDS evaluation because the search runs N_FOLDS + 1 times per
# model: once per outer fold, and once on every archetype for what is shipped.
TUNING_CV_FOLDS = 3
TUNING_ITER = 8
# How many of a search's fits run side by side, each on its share of the
# cores. It changes how long a search takes, not what it finds.
SEARCH_JOBS = 4
# Scores that agree to this many decimals are the same score: well above
# floating-point error, far below LABEL_NOISE_STD.
SCORE_DECIMALS = 6
# permutation importance of the shipped model, on a row sample
IMPORTANCE_SAMPLE = 5000
IMPORTANCE_REPEATS = 5

_spearman_scorer = make_scorer(lambda y_true, y_pred: spearmanr(y_true, y_pred).statistic)

MODEL_NAMES = ("hand_tuned_baseline", "linear_regression", "gradient_boosting",
               "random_forest", "hist_gradient_boosting")


def metric_names(top_k: int) -> tuple:
    return ("spearman", f"top{top_k}", f"ndcg{top_k}", "r2", "mae")


# --- food-group appropriateness priors, each traceable to a citation already
# in this repo (see data/reference/contraindications.yaml,
# src/clinical/rules/deficiency_map.yaml) rather than invented coefficients ---

# Always-on baseline: a mild whole-food/processed-food split, independent of
# any specific finding (applies even to the "no findings" archetypes).
# spice/oil get a much larger penalty than the others: bd_food.csv's
# nutrient columns are per-100g, and value/target ratios are computed
# against that same 100g basis everywhere — realistic for a grain/vegetable/
# meat serving, but spices are consumed in single-digit gram quantities, so
# their per-100g ratios are wildly inflated relative to how they're actually
# eaten (dried turmeric's iron content per 100g overstates a real pinch by
# roughly two orders of magnitude). Without this correction spices dominate
# "top foods" for any anemia-adjacent emphasis, which is exactly the
# recommendation-quality complaint this model exists to fix.
_BASELINE_GROUP_PRIOR = {
    "vegetable": 0.15, "fruit": 0.10, "legume": 0.10, "fish": 0.10,
    "grain": 0.05, "egg": 0.05, "dairy": 0.05,
    "oil": -0.50, "sweet": -0.20, "spice": -2.00,
}
# Tea and coffee *powder* have the same per-100 g problem as spices (brewed
# from a few grams — tea powder lists 6040 mg potassium/100 g), but sit in the
# "other" group beside genuinely good picks (nuts, seeds), so they carry a
# brewed_beverage tag in bd_food.csv and get the spice correction by tag.
CONCENTRATE_PENALTY = _BASELINE_GROUP_PRIOR["spice"]
# DASH pattern (Appel et al. 1997, N Engl J Med — same citation as the
# hypertension finding's potassium/fiber emphasis in deficiency_map.yaml):
# more fruit/vegetable/low-fat dairy, less red meat and sweets.
_HYPERTENSION_GROUP_PRIOR = {
    "fruit": 0.20, "vegetable": 0.20, "dairy": 0.15,
    "meat": -0.15, "sweet": -0.15, "oil": -0.10,
}
# ADA Standards of Care 2024 (same citation as the diabetes finding's fiber
# emphasis): fiber-rich legumes/vegetables/fish, minimize added sugar.
_DIABETES_GROUP_PRIOR = {
    "legume": 0.20, "vegetable": 0.15, "fish": 0.10, "sweet": -0.30,
}

# 2018 AHA/ACC cholesterol guideline (Grundy et al., Circulation 2019 — same
# citation as the high-cholesterol finding's fiber emphasis): a diet that
# emphasizes vegetables, fruits, legumes and fish among its protein sources,
# and limits sweets and red meats. (Its whole grains and nuts have no group
# of their own in the food table: "grain" is mostly milled rice, and nuts
# share "other" with seeds and drinks.)
# Egg is the one food group that stands for dietary cholesterol: a yolk
# carries about 185 mg, nearly the whole day's allowance in the therapeutic
# diet (NCEP ATP III 2002: under 200 mg/day; 2019 ACC/AHA primary prevention
# guideline: a diet with reduced cholesterol can be beneficial). Its term is
# larger than the others because a dish is mostly not egg by weight (an egg
# curry is about a third egg, the rest onion and potato, which the vegetable
# term rewards): with no egg term, discouraging meat moved a week's dinners
# to egg dishes and took the week from 5 egg dishes to 7; at -0.15 nothing
# changed; at -0.50 the week keeps the 5 it has without the finding.
_CHOLESTEROL_GROUP_PRIOR = {
    "vegetable": 0.15, "fruit": 0.15, "legume": 0.15, "fish": 0.10,
    "meat": -0.15, "sweet": -0.15, "egg": -0.50,
}

_FINDING_GROUP_PRIORS = {
    "hypertension": _HYPERTENSION_GROUP_PRIOR,
    "diabetes": _DIABETES_GROUP_PRIOR,
    "high_cholesterol": _CHOLESTEROL_GROUP_PRIOR,
}
_HEME_GROUPS = ("meat", "fish", "egg")

# (sex, pregnant, an age inside the band): one per reference intake group of
# data/reference/rdi_values.yaml. build_archetypes() refuses to run if a
# group there has no entry here.
_DEMOGRAPHICS = (
    ("male", False, 30), ("female", False, 30),
    ("male", False, 60), ("female", False, 60),
    ("male", False, 75), ("female", False, 75),
    ("female", True, 28),
)


@dataclass(frozen=True)
class Archetype:
    archetype_id: str
    findings: tuple
    targets: dict
    limits: dict
    emphasize: tuple
    # the nutrients its one finding asks for by itself; empty with no finding
    # or several (each finding's own archetype has that finding's list)
    finding_alone: tuple = ()


def _patient_type(findings: tuple, nutrition: dict) -> tuple:
    """What a model is told about a patient: two archetypes alike in this
    are the same patient type."""
    return (tuple(findings), tuple(sorted(nutrition["targets"].items())),
            tuple(sorted(nutrition["limits"].items())), tuple(nutrition["emphasize"]))


def build_archetypes() -> list[Archetype]:
    """Every RDI group x every combination of the modeled findings x every
    recorded condition that takes a nutrient out of the emphasis — grounded
    in the app's own nutrient_targets(), not invented numbers. A finding is
    given as a condition recorded on the patient, which nutrient_targets
    treats as a finding whatever the day's lab values say, so one that no
    lab band derives (high cholesterol) is covered like the rest. Pregnancy is
    given as a condition too, as src.api.services.build_assessment gives it:
    it emphasizes iron, protein and folate (life_stages in
    deficiency_map.yaml). Until 2026-12-26 it was not, and no list a pregnant
    patient's suggestions are ranked on was trained on.

    Each patient type is built once. Two archetypes with the same findings,
    targets, limits and emphasis are one patient type to a model, and built
    twice, one could be held out while its copy is trained on. Women 51-70
    and over 70 have the same reference intakes, and kidney disease and a
    high serum potassium take potassium out of the emphasis alike. Until
    2026-11-22 the copies were built too: 168 archetypes for 144 patient
    types, and 224 once engine 0.15.0 added the potassium rule."""
    finding_pool = recommender.FINDING_FEATURES
    finding_combos = [
        combo for r in range(len(finding_pool) + 1) for combo in combinations(finding_pool, r)
    ]
    suppressing = list(deficiency._rules().get("suppress") or {})

    archetypes, built, covered = [], set(), set()
    for sex, pregnant, age in _DEMOGRAPHICS:
        for combo in finding_combos:
            conditions = [*combo, "pregnancy"] if pregnant else list(combo)
            usual = deficiency.nutrient_targets(sex, pregnant, [], conditions=conditions, age=age)
            covered.add(usual["group"])
            variants = [("", conditions, usual)]
            for condition in suppressing:
                with_it = [*conditions, condition]
                ruled_out = deficiency.nutrient_targets(sex, pregnant, [],
                                                        conditions=with_it, age=age)
                # the condition only makes a different patient where it
                # changes what is emphasized
                if ruled_out["emphasize"] != usual["emphasize"]:
                    variants.append((f"|{condition}", with_it, ruled_out))
            for suffix, recorded, nutrition in variants:
                patient_type = _patient_type(combo, nutrition)
                if patient_type in built:
                    continue
                built.add(patient_type)
                archetypes.append(Archetype(
                    archetype_id=f"{nutrition['group']}|{'+'.join(combo) or 'none'}{suffix}",
                    findings=combo,
                    targets=nutrition["targets"], limits=nutrition["limits"],
                    emphasize=tuple(nutrition["emphasize"]),
                    finding_alone=(tuple(deficiency.finding_nutrients(combo[0], recorded))
                                   if len(combo) == 1 else ()),
                ))

    untrained = set(deficiency._rdi()["groups"]) - covered
    if untrained:
        raise SystemExit(f"no archetype for reference intake group(s) {sorted(untrained)} — "
                         "add them to _DEMOGRAPHICS")
    return archetypes


def _jitter_targets(targets: dict, rng: np.random.Generator) -> dict:
    return {k: v * (1.0 + rng.uniform(-TARGET_JITTER_PCT, TARGET_JITTER_PCT))
            for k, v in targets.items()}


def _emphasis_variants(archetype: Archetype, untracked: frozenset,
                       rng: np.random.Generator) -> list[list[str]]:
    """The emphasis lists one patient is scored under. The suggestion lists
    are ranked on the full emphasis, and a condition's "foods to eat" on that
    condition's nutrients alone (src.diet.condition_foods): the same list for
    a patient with one finding, but a shorter one in pregnancy, which
    emphasizes nutrients of its own. The meal planner starts from the
    nutrients the food table has values for (meal_plan.build_meal_plan
    leaves the `untracked` ones out) and scores every course against those
    the day is still short of, so its list shrinks as the plan fills up and
    can end empty: training only on the full list would leave every planned
    course an unseen input. Returns the full list, the planner's, the one
    finding's, the empty one, and a few random lists between the planner's
    and none."""
    variants = [list(archetype.emphasize)]
    planned = [n for n in archetype.emphasize if n not in untracked]
    if planned != variants[0]:
        variants.append(planned)
    alone = [n for n in archetype.finding_alone if n not in untracked]
    if alone and alone not in variants:
        variants.append(alone)
    if planned:
        variants.append([])
        shorter = [list(s) for k in range(1, len(planned)) for s in combinations(planned, k)
                   if list(s) != alone]
        picked = rng.choice(len(shorter), size=min(EMPHASIS_SUBSETS, len(shorter)), replace=False)
        variants.extend(shorter[i] for i in sorted(picked))
    return variants


def _group_prior(food_group: str | None, findings: tuple) -> float:
    score = _BASELINE_GROUP_PRIOR.get(food_group, 0.0)
    for finding in findings:
        score += _FINDING_GROUP_PRIORS.get(finding, {}).get(food_group, 0.0)
    return score


def _capped_emphasis(nutrients: dict, emphasize: list[str], targets: dict) -> float:
    total = 0.0
    for nutrient in emphasize:
        target = targets.get(nutrient)
        if target:
            total += min(nutrients.get(nutrient, 0.0) / target, SATURATION_CAP)
    return total


def _sodium_penalty(nutrients: dict, limits: dict) -> float:
    sodium_limit = limits.get("sodium_mg")
    if not sodium_limit:
        return 0.0
    sodium_ratio = nutrients.get("sodium_mg", 0.0) / sodium_limit
    return SODIUM_PENALTY * max(0.0, sodium_ratio - SODIUM_SOFT_THRESHOLD)


def _heme_bonus(nutrients: dict, targets: dict) -> float:
    iron_target = targets.get("iron_mg")
    if not iron_target:
        return 0.0
    return HEME_BONUS * min(nutrients.get("iron_mg", 0.0) / iron_target, SATURATION_CAP)


def compute_food_label(nutrients: dict, food_group: str | None, tags, findings: tuple,
                       emphasize: list[str], targets: dict, limits: dict) -> float:
    label = _capped_emphasis(nutrients, emphasize, targets) if emphasize else _density_score(nutrients)
    label += _group_prior(food_group, findings)
    if "brewed_beverage" in tags:
        label += CONCENTRATE_PENALTY
    if "anemia" in findings and food_group in _HEME_GROUPS:
        label += _heme_bonus(nutrients, targets)
    label -= _sodium_penalty(nutrients, limits)
    return label


def compute_recipe_label(nutrients: dict, group_shares: dict, findings: tuple,
                         emphasize: list[str], targets: dict, limits: dict) -> float:
    """The food label, per serving, for a mixed dish — no new coefficients:
    - the food-group prior is the weight-weighted mean of the ingredients'
      priors (a leafy-green stir-fry inherits the vegetable prior, a payesh
      the dairy/grain/sweet mix);
    - the heme bonus is scaled by the dish's meat/fish/egg share.
    Like the food label it says how well a serving suits the patient, not
    how often anyone cooks it: src.diet.matcher.familiar_score weights the
    fit by household familiarity afterwards, the model's and the formula's
    alike.
    """
    fit = _capped_emphasis(nutrients, emphasize, targets) if emphasize else _density_score(nutrients)
    fit += sum(share * _group_prior(group, findings) for group, share in group_shares.items())
    if "anemia" in findings:
        heme_share = sum(group_shares.get(g, 0.0) for g in _HEME_GROUPS)
        fit += heme_share * _heme_bonus(nutrients, targets)
    fit -= _sodium_penalty(nutrients, limits)
    return fit


def _food_example(food, archetype: Archetype, emphasize: list[str],
                  targets: dict) -> tuple[np.ndarray, float, float]:
    nutrients = food.nutrients
    label = compute_food_label(nutrients, food.food_group, food.tags, archetype.findings,
                               emphasize, targets, archetype.limits)
    vector = recommender.featurize(
        nutrients, food.food_group, food.tags, emphasize, targets,
        _emphasis_score(nutrients, emphasize, targets) if emphasize else 0.0,
        _density_score(nutrients), findings=archetype.findings, limits=archetype.limits,
    )
    return vector, label, food_baseline_score(nutrients, emphasize, targets)


def _recipe_example(recipe, archetype: Archetype, emphasize: list[str],
                    targets: dict) -> tuple[np.ndarray, float, float]:
    nutrients = recipe.per_serving
    label = compute_recipe_label(nutrients, recipe.group_shares, archetype.findings,
                                 emphasize, targets, archetype.limits)
    vector = recommender.featurize_recipe(
        nutrients, recipe.group_shares, recipe.tags, emphasize, targets,
        _emphasis_score(nutrients, emphasize, targets) if emphasize else 0.0,
        _density_score(nutrients), findings=archetype.findings, limits=archetype.limits,
    )
    return vector, label, food_baseline_score(nutrients, emphasize, targets)


def _foods_and_pool() -> tuple[list, list[bool], list[float]]:
    """Every food; whether the app suggests it on its own, before any
    patient's own exclusions (src.diet.offered, the list
    src.api.services.build_assessment ranks: a Bangladeshi food households
    cook in portions, or a whole fresh fruit households buy that is grown in
    the country, and no liver); and what src.diet.matcher.rank_foods
    multiplies a suggested food's positive score by: the share of a week's
    main meals households eat it at x its usual portion / 100 g. Until
    2026-11-22 this pool also held the 22 fruits engine 0.14.0 stopped
    offering and the two livers: 157 foods, where the app offers 133."""
    foods = load_foods()
    recipes = load_recipes(food_index(foods))
    habits = food_habits(recipes)
    suggested = offered_foods(foods, habits)
    meals = meals_per_week_map(suggested, habits, unknown=median_meals_per_week(habits))
    portion_g = portion_map(suggested, habits)
    weight = {f.food_id: meal_frequency_weight(meals[f.food_id]) * portion_g[f.food_id] / 100.0
              for f in suggested}
    return foods, [f.food_id in weight for f in foods], [weight.get(f.food_id, 1.0) for f in foods]


def _recipes_and_pool() -> tuple[list, list[bool], list[float]]:
    """Every recipe; whether the app plans and suggests it by itself; and
    the household familiarity its positive score is multiplied by."""
    recipes = load_recipes(food_index(load_foods()))
    return (recipes, [plannable(r) for r in recipes],
            [frequency_multiplier(r.weekly_frequency_score) for r in recipes])


# --- the exercise model -------------------------------------------------
#
# The exercise label is the prescription's formula
# (src.lifestyle.ranking.baseline_score) plus what a guideline says suits a
# patient with a particular condition, read off the traits the converter
# derived from the exercise dataset's own notes. Each term is an interaction
# between something about the patient and something about the exercise, the
# structure a tree ensemble can represent and a sum of separate weights
# cannot.

# Pregnancy: pelvic floor muscle training is recommended throughout
# pregnancy (Mottola MF et al. 2019 Canadian guideline for physical activity
# throughout pregnancy, Br J Sports Med 2018;52:1339-46), and walking and
# stationary cycling are the activities ACOG Committee Opinion 804 (2020)
# names; the dataset marks those and the ones from NHS and charity pregnancy
# workouts pregnancy_recommended.
PREGNANCY_PELVIC_FLOOR = 0.6
PREGNANCY_RECOMMENDED = 0.4
# Outside pregnancy the dataset's pelvic floor rows are treatment for bladder
# leaks (NHS, POGP), which the patient record does not hold: a general plan's
# trunk exercise should be a core exercise.
PELVIC_FLOOR_ELSEWHERE = -0.3
# Knee osteoarthritis: muscle strengthening (quadriceps, hip abductors) and
# low-impact aerobic exercise are core treatment (Bannuru RR et al. OARSI
# guidelines for the non-surgical management of knee, hip, and polyarticular
# osteoarthritis, Osteoarthritis Cartilage 2019;27:1578-89). The dataset rates
# most quadriceps work "modify" for knee osteoarthritis (keep to a pain-free
# range), so the term outweighs that penalty: at 0.5 the two cancelled and an
# advanced patient's plan had no quadriceps exercise at all.
KNEE_OA_STRENGTHENING = 0.8
KNEE_OA_LOW_IMPACT = 0.3
# Diabetes: the dataset's diabetes notes single out activity after meals.
DIABETES_POST_MEAL = 0.3
# Hypertension: sustained isometric holds and breath-holding raise blood
# pressure (ACSM GETP 11th ed.; the dataset's hypertension notes), on top of
# the "modify" penalty most such rows already carry.
HYPERTENSION_ISOMETRIC = -0.3
# Anaemia: of the aerobic activities the plan allows, the gentler first
# (ACSM GETP 11th ed., clinical populations), per MET above 3.
ANEMIA_PER_MET = -0.1
# 65 and over: balance and functional exercise from falls-prevention
# programmes (Sherrington C et al. Exercise for preventing falls in older
# people living in the community, Cochrane Database Syst Rev 2019;CD012424;
# WHO 2020), and supported, seated work.
OLDER_FALLS_PREVENTION = 0.4
OLDER_SEATED = 0.2
# Obesity: low-impact activity spares the joints (ACSM GETP 11th ed.,
# overweight and obesity).
OBESE_LOW_IMPACT = 0.3
# A plan that starts light (a beginner, or a high or critical biomarker
# risk) favours supported, seated work.
LIGHT_START_SEATED = 0.15

# (sex, age, pregnant): adults under 65 at two ages, adults 65 and over
# (the older_adult population rule), and pregnancy
_EXERCISE_DEMOGRAPHICS = (
    ("male", 35, False), ("female", 35, False),
    ("male", 55, False), ("female", 55, False),
    ("male", 72, False), ("female", 72, False),
    ("female", 28, True),
)
_EXERCISE_CONDITIONS = ("hypertension", "diabetes", "anemia", "knee_osteoarthritis")
# (fitness level, overall biomarker risk): every fitness level, and for the
# two above beginner both starting intensities (high risk starts light)
_EXERCISE_FITNESS = (("beginner", "low"), ("intermediate", "high"), ("intermediate", "low"),
                     ("advanced", "high"), ("advanced", "low"))
_EXERCISE_BMI = ("normal", "obese")
EXERCISE_TOP_K = 3  # the prescription lists 2-4 exercises per group


def compute_exercise_label(exercise, ctx) -> float:
    label = exercise_ranking.baseline_score(exercise, ctx)
    traits = set(exercise.traits)
    if "pregnancy" in ctx.conditions:
        label += PREGNANCY_PELVIC_FLOOR * ("pelvic_floor" in traits)
        label += PREGNANCY_RECOMMENDED * ("pregnancy_recommended" in traits)
    elif "pelvic_floor" in traits:
        label += PELVIC_FLOOR_ELSEWHERE
    if "knee_osteoarthritis" in ctx.conditions:
        label += KNEE_OA_STRENGTHENING * ("knee_oa_strengthening" in traits)
        label += KNEE_OA_LOW_IMPACT * ("low_impact" in traits)
    if "diabetes" in ctx.conditions:
        label += DIABETES_POST_MEAL * ("post_meal" in traits)
    if "hypertension" in ctx.conditions:
        label += HYPERTENSION_ISOMETRIC * ("isometric_hold" in traits)
    if "anemia" in ctx.conditions and exercise.met_value:
        label += ANEMIA_PER_MET * max(0.0, exercise.met_value - 3.0)
    if ctx.older:
        label += OLDER_FALLS_PREVENTION * ("falls_prevention" in traits)
        label += OLDER_SEATED * ("seated" in traits)
    if ctx.obese:
        label += OBESE_LOW_IMPACT * ("low_impact" in traits)
    if ctx.start_level == "light":
        label += LIGHT_START_SEATED * ("seated" in traits)
    return label


def build_exercise_frame(section, rng: np.random.Generator) -> "Frame":
    """Every patient type of the grid above, through the same gate and the
    same plannable rules as the app (src.clinical.contraindication,
    src.lifestyle.ranking.plannable), so a model trains on exactly the
    exercises the prescription would rank for that patient. A query is one
    group of one patient's prescription (aerobic, strength, flexibility,
    balance): the app ranks within a group, never across."""
    exercises = load_exercises()
    if not exercises:
        raise SystemExit("no exercises to train on — run scripts/convert_datasets.py first")
    row_of = {e.exercise_id: i for i, e in enumerate(exercises)}
    features, labels, groups, queries, scored, baselines, parts = [], [], [], [], [], [], []
    query = 0
    combos = [c for r in range(len(_EXERCISE_CONDITIONS) + 1)
              for c in combinations(_EXERCISE_CONDITIONS, r)]
    for sex, age, pregnant in _EXERCISE_DEMOGRAPHICS:
        for combo in combos:
            conditions = [*combo, "pregnancy"] if pregnant else list(combo)
            allowed = filter_items(exercises,
                                   excluded_tags(conditions, age=age, sex=sex).exercise_tags)
            for fitness, risk in _EXERCISE_FITNESS:
                for bmi in _EXERCISE_BMI:
                    ctx = exercise_ranking.context_for(age, sex, conditions, fitness, risk, bmi)
                    archetype_id = (f"{sex}-{age}{'-pregnant' if pregnant else ''}|"
                                    f"{'+'.join(combo) or 'none'}|{fitness}-{ctx.start_level}|{bmi}")
                    for group in PLAN_GROUPS:
                        items = [e for e in allowed
                                 if e.category == group and exercise_ranking.plannable(e, ctx)]
                        if len(items) < 2:  # nothing to order
                            continue
                        for exercise in items:
                            features.append(exercise_recommender.featurize(exercise, ctx))
                            labels.append(compute_exercise_label(exercise, ctx))
                            baselines.append(exercise_ranking.baseline_score(exercise, ctx))
                            groups.append(archetype_id)
                            queries.append(query)
                            scored.append(row_of[exercise.exercise_id])
                            parts.append(group)
                        query += 1
    label = np.asarray(labels, dtype=np.float64)
    return Frame(
        X=np.vstack(features),
        y=label + rng.normal(0.0, LABEL_NOISE_STD, size=len(label)),
        label=label,
        groups=np.asarray(groups),
        queries=np.asarray(queries),
        items=np.asarray(scored),
        served=np.ones(len(label), dtype=bool),
        weight=np.ones(len(label), dtype=np.float64),
        baseline=np.asarray(baselines, dtype=np.float64),
        n_items=len(exercises),
        top_k=EXERCISE_TOP_K,
        parts=np.asarray(parts),
    )


@dataclass(frozen=True)
class Section:
    kind: str
    model_path: Path
    feature_version: int
    feature_names: tuple
    load_items: object = None  # () -> (items, whether the app ranks each, each one's ranking weight)
    example: object = None     # (item, archetype, emphasize, targets) -> (x, label, the formula's fit)
    # (section, rng) -> Frame, for a section not built from the nutrition
    # archetypes (the exercises); build_training_frame otherwise
    build_frame: object = None


SECTIONS = {
    "food": Section(
        kind="food", model_path=recommender.MODEL_PATH,
        feature_version=recommender.FEATURE_VERSION,
        feature_names=recommender.FEATURE_NAMES,
        load_items=_foods_and_pool, example=_food_example,
    ),
    "recipe": Section(
        kind="recipe", model_path=recommender.RECIPE_MODEL_PATH,
        feature_version=recommender.RECIPE_FEATURE_VERSION,
        feature_names=recommender.RECIPE_FEATURE_NAMES,
        load_items=_recipes_and_pool, example=_recipe_example,
    ),
    "exercise": Section(
        kind="exercise", model_path=exercise_recommender.MODEL_PATH,
        feature_version=exercise_recommender.FEATURE_VERSION,
        feature_names=exercise_recommender.FEATURE_NAMES,
        build_frame=build_exercise_frame,
    ),
}


@dataclass(frozen=True)
class Frame:
    """One row per (patient context, item)."""
    X: np.ndarray
    y: np.ndarray         # the label with noise: what a model is fitted to
    label: np.ndarray     # the label without it: what a model is judged against
    groups: np.ndarray    # archetype id
    queries: np.ndarray   # one id per (archetype, targets, emphasis), from 0: one list to rank
    items: np.ndarray     # which food, recipe or exercise the row scores
    served: np.ndarray    # whether the app ranks this row's item
    weight: np.ndarray    # what the app multiplies the item's positive score by before sorting
    baseline: np.ndarray  # the deterministic formula's score
    n_items: int
    top_k: int = TOP_K    # how many items of a list the app shows
    parts: np.ndarray | None = None  # what each row's list is also reported by: the exercise group
                                     # it is of, or for foods and dishes the patient's intake group

    @cached_property
    def twins(self) -> "Answers":
        """Each query's answer as the label gives it: how far it puts every
        item behind the best one. Lists that agree on that are twins."""
        return _answers(self, _margins)

    @cached_property
    def orders(self) -> "Answers":
        """Each query's answer as the app shows it: the order of its items."""
        return _answers(self, lambda scores: rankdata(_margins(scores)))

    @cached_property
    def blocks(self) -> np.ndarray:
        """Per query, the block its archetype is held out with."""
        return twin_blocks(self)


@dataclass(frozen=True)
class Answers:
    """The right answer to each query of a frame, as a code, and where else
    it can be read off."""
    code: np.ndarray  # per query
    held_by: tuple    # per code, the codes of the lists that hold it: itself, and
                      # every longer list that is it once some items are taken out

    def known(self, queries: np.ndarray, fitted_on: np.ndarray) -> np.ndarray:
        """Which of `queries` have their answer in a list of `fitted_on`."""
        seen = set(self.code[fitted_on].tolist())
        return np.array([not seen.isdisjoint(self.held_by[code])
                         for code in self.code[queries].tolist()], dtype=bool)


def _margins(scores: np.ndarray) -> np.ndarray:
    """How far each score is behind the best: all that ranking a list uses,
    since a constant added to every score changes nothing."""
    return np.round(scores - scores.max(), SCORE_DECIMALS) + 0.0  # no -0.0


def _answers(frame: Frame, counted) -> Answers:
    """`counted` is what matters of a list's scores, the items being equal."""
    score = _as_ranked(frame.label, frame.weight)
    codes, lists, code = {}, [], []
    for rows in _per_query(frame.queries):
        rows = rows[frame.served[rows]]
        rows = rows[np.argsort(frame.items[rows])]
        items, answer = frame.items[rows], counted(score[rows])
        code.append(codes.setdefault((items.tobytes(), answer.tobytes()), len(codes)))
        if len(codes) > len(lists):
            lists.append((items, score[rows], answer))

    def holds(longer: tuple, shorter: tuple) -> bool:
        (more, scores, _), (items, _, answer) = longer, shorter
        if len(more) <= len(items):
            return False
        at = np.searchsorted(more, items)
        return (at[-1] < len(more) and np.array_equal(more[at], items)
                and np.array_equal(counted(scores[at]), answer))

    return Answers(np.asarray(code), tuple(
        frozenset(other for other, longer in enumerate(lists)
                  if other == number or holds(longer, shorter))
        for number, shorter in enumerate(lists)))


def twin_blocks(frame: Frame) -> np.ndarray:
    """Per query, the block its archetype is held out with: archetypes with a
    twin list between them, and whoever has one with either of those.

    The label cannot tell every two patients apart. The exercise label takes
    no account of sex, of the exact age, or of the fitness level once a plan
    starts light, and with nothing emphasized the food label is the same for
    every reference intake group. Holding out an archetype by itself is then
    no test: until 2026-12-25 56% of the held-out food and recipe lists, and
    all but 4 of the 3,680 exercise lists, had a twin in the training rows. A
    list the gate has shortened is still a twin of the longer one it is part
    of.

    Lists that only share their order are not twins. A short list has few
    orders to go round (half of the aerobic lists have four exercises), and
    a model still has to work out which of them a new patient gets.
    evaluate() reports the lists whose order was not in training by
    themselves, to show that it does."""
    twins = frame.twins
    archetype = np.unique([frame.groups[rows[0]] for rows in _per_query(frame.queries)],
                          return_inverse=True)[1]
    n = int(archetype.max()) + 1
    # a graph of the archetypes and, after them, the answers: each archetype
    # tied to the answers of its lists, each answer to those that hold it
    held = [(code, other) for code, others in enumerate(twins.held_by) for other in others]
    ends = np.array([*zip(archetype, twins.code), *((n + code, other) for code, other in held)])
    links = coo_matrix((np.ones(len(ends)), (ends[:, 0], n + ends[:, 1])),
                       shape=(n + len(twins.held_by),) * 2)
    return connected_components(links, directed=False)[1][archetype]


def held_out_folds(frame: Frame, n_splits: int, rows: np.ndarray | None = None) -> list[tuple]:
    """`rows` of the frame (all of it when None) split into folds, each a
    pair: the rows to fit on, and the rows to judge on. Blocks of archetypes
    are held out whole, so nothing a model is judged on is a patient type it
    was fitted on, or a twin of a list it was fitted on. The evaluation and
    every search inside it split this way."""
    rows = np.arange(len(frame.label)) if rows is None else np.asarray(rows)
    folds = GroupKFold(n_splits=n_splits).split(rows, groups=frame.blocks[frame.queries[rows]])
    return [(rows[fit], rows[judge]) for fit, judge in folds]


def share_known(frame: Frame, answers: Answers, folds: list[tuple]) -> float:
    """Share of the lists judged whose answer was in the rows their fold was
    fitted on."""
    return float(np.mean(np.concatenate([
        answers.known(np.unique(frame.queries[judge]), np.unique(frame.queries[fit]))
        for fit, judge in folds])))


def build_training_frame(section: Section, rng: np.random.Generator) -> Frame:
    """`baseline` is the deterministic formula's own fit per row (what
    src.diet.matcher scores with when no model is present), kept as an
    explicit parallel array rather than decoded back out of the feature
    matrix at eval time."""
    items, in_pool, weights = section.load_items()
    if not items:
        raise SystemExit(f"no {section.kind} items to train on — run scripts/convert_datasets.py first")

    untracked = untracked_nutrients(load_foods())

    features, labels, groups, queries, baselines, parts = [], [], [], [], [], []
    query = 0
    for archetype in build_archetypes():
        intake_group = archetype.archetype_id.split("|")[0]
        for repeat in range(NOISE_REPEATS):
            targets = dict(archetype.targets) if repeat == 0 else _jitter_targets(archetype.targets, rng)
            for emphasize in _emphasis_variants(archetype, untracked, rng):
                for item in items:
                    vector, label, baseline = section.example(item, archetype, emphasize, targets)
                    features.append(vector)
                    labels.append(label)
                    groups.append(archetype.archetype_id)
                    queries.append(query)
                    baselines.append(baseline)
                    parts.append(intake_group)
                query += 1

    label = np.asarray(labels, dtype=np.float64)
    return Frame(
        X=np.vstack(features),
        y=label + rng.normal(0.0, LABEL_NOISE_STD, size=len(label)),
        label=label,
        groups=np.asarray(groups),
        queries=np.asarray(queries),
        items=np.tile(np.arange(len(items)), query),
        served=np.tile(np.asarray(in_pool, dtype=bool), query),
        weight=np.tile(np.asarray(weights, dtype=np.float64), query),
        baseline=np.asarray(baselines, dtype=np.float64),
        n_items=len(items),
        parts=np.asarray(parts),
    )


def monotonic_constraints(feature_names: tuple) -> list[int]:
    """Per feature: +1 the score never falls as it rises, -1 never rises,
    0 free. Each is a property the label has by construction, so none costs
    accuracy; what they buy is that a fitted model cannot contradict them
    anywhere, including on a dish or a patient unlike any it trained on.
    - A nutrient's share of its daily target, and the two formula scores
      built from those shares: +1. Emphasized, more of it is the point (up
      to the cap, where the label goes flat, never down); otherwise it only
      ever enters through protein + fiber density or the heme-iron bonus.
    - Sodium's share of its limit: -1.
    Energy is left free: it is the denominator of the density score.
    For an exercise:
    - the formula's score, a dose from the source, a demonstration video: +1;
    - needing modification for one of the patient's conditions or their age,
      needing bought equipment, each level below the patient's: -1;
    - being rated "modify" for a condition, or suitable at 65 and over only
      in its easier version, whether or not the patient is concerned: -1 (no
      effect when they are not, a penalty when they are)."""
    constraints = []
    for name in feature_names:
        if name.endswith("_ratio"):
            constraints.append(0 if name.startswith("kcal_")
                               else -1 if name.startswith("sodium_mg_") else 1)
        elif name in ("baseline_emphasis_score", "baseline_density_score"):
            constraints.append(1)
        elif name in _EXERCISE_MONOTONIC:
            constraints.append(_EXERCISE_MONOTONIC[name])
        elif name.startswith(("needs_modification_", "rated_modify_")):
            constraints.append(-1)
        else:
            constraints.append(0)
    return constraints


_EXERCISE_MONOTONIC = {
    "baseline_score": 1, "has_dose": 1, "video_exact": 1, "video_close_variant": 1,
    "needs_equipment": -1, "levels_below_patient": -1, "older_adult_modify": -1,
}


def _random_forest(params: dict, feature_names: tuple) -> RandomForestRegressor:
    return RandomForestRegressor(
        **params, max_samples=RANDOM_FOREST_MAX_SAMPLES,
        monotonic_cst=monotonic_constraints(feature_names),
        random_state=RANDOM_STATE, n_jobs=-1,
    )


def _hist_gradient_boosting(params: dict, feature_names: tuple) -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(
        **params, monotonic_cst=monotonic_constraints(feature_names), random_state=RANDOM_STATE,
    )


# The two models that are tuned, and so the two that compete to be shipped:
# how each is built from a set of hyperparameters, and what its search covers.
# GradientBoostingRegressor is untuned on purpose (a reference point, not a
# shipping candidate).
TUNED_MODELS = {
    "random_forest": (_random_forest, RANDOM_FOREST_SEARCH_SPACE),
    "hist_gradient_boosting": (_hist_gradient_boosting, HIST_GRADIENT_BOOSTING_SEARCH_SPACE),
}


def _spearman(label: np.ndarray, predicted: np.ndarray) -> float:
    # a scorer that gives every item the same score has ranked nothing
    if np.ptp(predicted) == 0 or np.ptp(label) == 0:
        return 0.0
    return float(spearmanr(label, predicted).statistic)


def _top_k_agreement(label: np.ndarray, predicted: np.ndarray, top_k: int = TOP_K) -> float:
    """Share of a scorer's top TOP_K that the label also ranks in its top
    TOP_K, counting every item tied with the label's last place as in it.
    The ties are real: until engine 0.16.0 no food in the table had a
    folate value, so with folate the only nutrient still emphasized every
    vegetable had the same label, and which ten of them came first meant
    nothing. Equal labels still happen (foods with none of the emphasized
    nutrients)."""
    k = min(top_k, len(label))
    cutoff = np.sort(label)[-k]
    chosen = np.argsort(-predicted, kind="stable")[:k]
    return float(np.mean(label[chosen] >= cutoff))


def _ndcg(label: np.ndarray, predicted: np.ndarray, top_k: int = TOP_K) -> float:
    """NDCG@TOP_K with the label as the gain; an item the label scores at or
    below zero (one the app would never list) is worth nothing."""
    gain = np.clip(label, 0.0, None)
    k = min(top_k, len(label))
    discount = 1.0 / np.log2(np.arange(2, k + 2))
    ideal = float((np.sort(gain)[::-1][:k] * discount).sum())
    if ideal <= 0:
        return float("nan")
    return float((gain[np.argsort(-predicted, kind="stable")[:k]] * discount).sum()) / ideal


def _as_ranked(score: np.ndarray, weight: np.ndarray) -> np.ndarray:
    """The score the app sorts by — src.diet.matcher.familiar_score, and for
    foods rank_foods' portion weighting: a positive fit is multiplied, an
    unsuitable item's is left as it is."""
    return np.where(score > 0, score * weight, score)


def _per_query(queries: np.ndarray) -> list[np.ndarray]:
    """The positions of each query's rows, in the order of the query ids."""
    order = np.argsort(queries, kind="stable")
    return np.split(order, np.flatnonzero(np.diff(queries[order])) + 1)


def ranking_metrics(frame: Frame, rows: np.ndarray, predicted: np.ndarray) -> dict:
    """How well `predicted` (aligned with `rows`) orders each query's served
    items once weighted as the app weights them, averaged over the queries
    in `rows`."""
    served = frame.served[rows]
    weight, queries = frame.weight[rows][served], frame.queries[rows][served]
    label = _as_ranked(frame.label[rows][served], weight)
    predicted = _as_ranked(predicted[served], weight)
    per_query = _per_query(queries)
    k = frame.top_k
    return {
        "spearman": float(np.mean([_spearman(label[q], predicted[q]) for q in per_query])),
        f"top{k}": float(np.mean([_top_k_agreement(label[q], predicted[q], k) for q in per_query])),
        f"ndcg{k}": float(np.nanmean([_ndcg(label[q], predicted[q], k) for q in per_query])),
    }


@dataclass(frozen=True)
class Tuned:
    """What one randomized search settled on."""
    params: dict
    score: float  # mean Spearman over the search's own validation folds


def _validation_spearman(make_estimator, params: dict, feature_names: tuple, frame: Frame,
                         fit_idx: np.ndarray, validate_idx: np.ndarray) -> float:
    model = make_estimator(params, feature_names).fit(frame.X[fit_idx], frame.y[fit_idx])
    return ranking_metrics(frame, validate_idx, model.predict(frame.X[validate_idx]))["spearman"]


def tune(make_estimator, search_space: dict, frame: Frame, feature_names: tuple,
         rows: np.ndarray | None = None) -> Tuned:
    """Randomized search over `rows` of the frame (all of it when None),
    split by held_out_folds, optimizing the held-out within-patient Spearman
    correlation over the items the app ranks (the metric this script reports
    as its primary evidence) rather than R^2/MAE. Every fit and every score
    uses `rows` alone: a search given an outer fold's training rows knows
    nothing of the archetypes that fold is judged on. Its own folds share no
    answers either, or it would favour whichever hyperparameters remember
    best."""
    folds = held_out_folds(frame, TUNING_CV_FOLDS, rows)
    candidates = list(ParameterSampler(search_space, n_iter=TUNING_ITER, random_state=RANDOM_STATE))
    scores = Parallel(n_jobs=SEARCH_JOBS)(
        delayed(_validation_spearman)(make_estimator, params, feature_names, frame, *fold)
        for params in candidates for fold in folds)
    means = np.reshape(scores, (len(candidates), len(folds))).mean(axis=1)
    best = int(np.argmax(means))  # the first of equals
    return Tuned(candidates[best], float(means[best]))


def tune_models(frame: Frame, feature_names: tuple, rows: np.ndarray | None = None) -> dict:
    """Each tuned model's search, over the same rows."""
    return {name: tune(make, space, frame, feature_names, rows)
            for name, (make, space) in TUNED_MODELS.items()}


def preferred(tuned: dict) -> str:
    """Which tuned model to keep: the one its search's validation folds rank
    higher. The choice is part of what the outer folds judge, so it is made
    from the searches alone, never from an outer fold's scores."""
    return max(tuned, key=lambda name: tuned[name].score)


def _held_out_scores(frame: Frame, rows: np.ndarray, predicted: np.ndarray,
                     new_orders: np.ndarray) -> dict:
    """One fold's figures over the lists held out, and the Spearman of some
    of them by themselves: those whose right order was not in training
    (`new_orders`, query ids), and each part's, an exercise group or for
    foods and dishes a reference intake group (pregnancy among them), since
    one figure for them all hides one that is ranked worse."""
    label = frame.label[rows]
    subsets = {"order_not_in_training": np.isin(frame.queries[rows], new_orders)}
    if frame.parts is not None:
        subsets |= {part: frame.parts[rows] == part for part in np.unique(frame.parts).tolist()}
    return {
        **ranking_metrics(frame, rows, predicted),
        "r2": float(r2_score(label, predicted)),
        "mae": float(mean_absolute_error(label, predicted)),
        "spearman_by_subset": {
            name: ranking_metrics(frame, rows[subset], predicted[subset])["spearman"]
            for name, subset in subsets.items() if subset.any()},
    }


def _over_folds(per_fold: list[dict], top_k: int) -> dict:
    return {
        metric: {"mean": float(np.mean([fold[metric] for fold in per_fold])),
                 "std": float(np.std([fold[metric] for fold in per_fold]))}
        for metric in metric_names(top_k)
    }


def _by_subset(per_fold: list[dict]) -> dict:
    """Each subset's mean over the folds that held any of its lists out."""
    found = [fold["spearman_by_subset"] for fold in per_fold]
    return {name: float(np.mean([fold[name] for fold in found if name in fold]))
            for name in dict.fromkeys(name for fold in found for name in fold)}


def evaluate(frame: Frame, feature_names: tuple, shipped: dict) -> dict:
    """Nested cross-validation, split BY PATIENT at both levels, not by
    item: real deployment always scores against the same fixed catalog but
    always sees novel patient target/emphasize combinations, so
    generalization must be measured across unseen patients, not unseen
    items (every item is in both parts of a fold).

    Each outer fold holds about a fifth of the rows out, in whole blocks of
    archetypes (held_out_folds), runs the search for
    both tuned models on the rest (tune_models), fits every model on the rest
    and scores it on the archetypes held out. Nothing about those archetypes
    reaches the fold's search, so a tuned model's figure is not helped by
    having had its hyperparameters picked on the patients it is then judged
    on. Nor is the choice between the two tuned models: "selected_model"
    follows, fold by fold, whichever one that fold's search preferred, which
    makes it the figure for the whole procedure the shipped model comes out
    of.

    `shipped` is that procedure run on every archetype: the hyperparameters
    that go into the shipped model. Each fold also scores the tuned models
    fitted with those ("tuned_on_all_archetypes"), which is how this script
    evaluated them before it nested the search, so that the size of the
    optimism is on record beside the nested figure.

    Returns the per-model summary ("metrics"), "selected_model",
    "tuned_on_all_archetypes", how many held-out lists had a twin or their
    order in training ("twins_in_training", "order_in_training"), the
    Spearman of some of the lists by themselves ("spearman_by_subset") and
    what each fold's search chose ("folds")."""
    n_splits = min(N_FOLDS, len(np.unique(frame.blocks)))
    folds = held_out_folds(frame, n_splits)
    scores = {name: [] for name in MODEL_NAMES}
    selected, tuned_on_all = [], {name: [] for name in TUNED_MODELS}
    record = []

    def boosted_fold(train_idx: np.ndarray, test_idx: np.ndarray) -> np.ndarray:
        model = GradientBoostingRegressor(**GRADIENT_BOOSTING_PARAMS)
        return model.fit(frame.X[train_idx], frame.y[train_idx]).predict(frame.X[test_idx])

    # GradientBoostingRegressor fits on one core and is by far the slowest
    # single fit here, so its folds are fitted side by side; the others use
    # every core by themselves
    boosted = Parallel(n_jobs=n_splits, prefer="threads")(
        delayed(boosted_fold)(*fold) for fold in folds)

    for number, ((train_idx, test_idx), boosted_prediction) in enumerate(zip(folds, boosted), 1):
        started = time.perf_counter()
        # this fold's own search, on its training archetypes alone
        searched = tune_models(frame, feature_names, rows=train_idx)
        X_train, y_train, X_test = frame.X[train_idx], frame.y[train_idx], frame.X[test_idx]
        lists = np.unique(frame.queries[test_idx])
        new_orders = lists[~frame.orders.known(lists, np.unique(frame.queries[train_idx]))]

        def scored(predicted: np.ndarray) -> dict:
            return _held_out_scores(frame, test_idx, predicted, new_orders)

        def held_out(name: str, params: dict) -> dict:
            model = TUNED_MODELS[name][0](params, feature_names).fit(X_train, y_train)
            return scored(model.predict(X_test))

        fold_scores = {
            "hand_tuned_baseline": scored(frame.baseline[test_idx]),
            "linear_regression": scored(LinearRegression().fit(X_train, y_train).predict(X_test)),
            "gradient_boosting": scored(boosted_prediction),
            **{name: held_out(name, searched[name].params) for name in TUNED_MODELS},
        }
        for name, fold_score in fold_scores.items():
            scores[name].append(fold_score)
        chosen = preferred(searched)
        selected.append(fold_scores[chosen])

        models = {}
        for name in TUNED_MODELS:
            # the same hyperparameters fit the same model: nothing to refit
            earlier = (fold_scores[name] if searched[name].params == shipped[name].params
                       else held_out(name, shipped[name].params))
            tuned_on_all[name].append(earlier)
            models[name] = {
                "params": searched[name].params,
                "search_spearman": searched[name].score,
                **fold_scores[name],
                "spearman_tuned_on_all": earlier["spearman"],
            }
        record.append({
            "fold": number,
            "n_train_archetypes": int(len(np.unique(frame.groups[train_idx]))),
            "n_test_archetypes": int(len(np.unique(frame.groups[test_idx]))),
            "n_test_lists": len(lists),
            "n_test_lists_new_order": len(new_orders),
            "preferred": chosen,
            "models": models,
        })
        print(f"  fold {number} of {n_splits}: "
              + ", ".join(f"{name} {models[name]['spearman']:.4f} "
                          f"(its search {models[name]['search_spearman']:.4f})"
                          for name in TUNED_MODELS)
              + f"; the search prefers {chosen} [{time.perf_counter() - started:.0f} s]",
              flush=True)

    return {
        "metrics": {name: _over_folds(scores[name], frame.top_k) for name in MODEL_NAMES},
        "selected_model": _over_folds(selected, frame.top_k),
        "tuned_on_all_archetypes": {name: _over_folds(tuned_on_all[name], frame.top_k)
                                    for name in TUNED_MODELS},
        # the leak this split closes: what it would be, and was until
        # 2026-12-25, with each archetype held out by itself
        "twins_in_training": {
            "as_split": share_known(frame, frame.twins, folds),
            "by_archetype": share_known(frame, frame.twins, list(
                GroupKFold(n_splits=n_splits).split(frame.X, groups=frame.groups))),
        },
        "order_in_training": share_known(frame, frame.orders, folds),
        "spearman_by_subset": {
            **{name: _by_subset(scores[name]) for name in MODEL_NAMES},
            "selected_model": _by_subset(selected)},
        "folds": record,
    }


def _feature_importance(model, frame: Frame, names: tuple) -> list[dict]:
    """Permutation importance (drop in Spearman correlation when a feature is
    shuffled) — model-agnostic, so it works for whichever estimator wins
    (HistGradientBoosting has no feature_importances_)."""
    rng = np.random.default_rng(RANDOM_STATE)
    idx = rng.choice(len(frame.X), size=min(IMPORTANCE_SAMPLE, len(frame.X)), replace=False)
    result = permutation_importance(
        model, frame.X[idx], frame.label[idx], scoring=_spearman_scorer,
        n_repeats=IMPORTANCE_REPEATS, random_state=RANDOM_STATE, n_jobs=-1,
    )
    ranked = sorted(
        zip(names, result.importances_mean, result.importances_std),
        key=lambda t: -t[1],
    )
    return [{"feature": n, "mean": float(m), "std": float(s)} for n, m, s in ranked]


def _write_comparison_csv(path: Path, summary: dict, top_k: int) -> None:
    rows = sorted(
        ({"model": name,
          "spearman_mean": m["spearman"]["mean"], "spearman_std": m["spearman"]["std"],
          f"top{top_k}_mean": m[f"top{top_k}"]["mean"],
          f"ndcg{top_k}_mean": m[f"ndcg{top_k}"]["mean"],
          "r2_mean": m["r2"]["mean"], "mae_mean": m["mae"]["mean"]}
         for name, m in summary.items()),
        key=lambda r: -r["spearman_mean"],
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _write_nested_cv_csv(path: Path, folds: list[dict], top_k: int) -> None:
    """One row per outer fold and tuned model: what that fold's search chose
    from its training archetypes, how the model then ranked the archetypes
    held out, and what the same fold gives with the hyperparameters tuned on
    every archetype (the evaluation before the search was nested)."""
    rows = [
        {"fold": fold["fold"], "model": name,
         "preferred_by_search": int(fold["preferred"] == name),
         "search_spearman": model["search_spearman"],
         "spearman": model["spearman"],
         f"top{top_k}": model[f"top{top_k}"], f"ndcg{top_k}": model[f"ndcg{top_k}"],
         "spearman_tuned_on_all": model["spearman_tuned_on_all"],
         "spearman_new_order": model["spearman_by_subset"].get("order_not_in_training"),
         **{count: fold[count] for count in (
             "n_train_archetypes", "n_test_archetypes", "n_test_lists", "n_test_lists_new_order")},
         "params": json.dumps(model["params"], sort_keys=True)}
        for fold in folds for name, model in fold["models"].items()
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def train(section: Section, rng: np.random.Generator) -> dict | None:
    """Train, compare and save one model. Returns its metrics, or None when
    no model was saved because none ranked better than the formula."""
    started = time.perf_counter()
    print(f"\n=== {section.kind} model ===")
    print("building synthetic training frame from the dataset + cited reference targets...")
    frame = (section.build_frame or build_training_frame)(section, rng)
    names = section.feature_names
    n_archetypes = len(np.unique(frame.groups))
    n_blocks = len(np.unique(frame.blocks))
    n_queries = int(frame.queries.max()) + 1
    n_served = int(frame.served.sum()) // n_queries
    print(f"{frame.n_items} {section.kind}s ({n_served} in each list the app ranks, on average) -> "
          f"{frame.X.shape[0]} rows, {frame.X.shape[1]} features, "
          f"{n_archetypes} archetypes in {n_blocks} blocks, {n_queries} queries with "
          f"{len(frame.twins.held_by)} distinct answers")

    print(f"tuning on every archetype, for the model that is shipped ({TUNING_ITER} candidates "
          f"x {TUNING_CV_FOLDS} folds for each tuned model)...", flush=True)
    shipped = tune_models(frame, names)
    for name, tuned in shipped.items():
        print(f"  {name}: {tuned.params} (its search: Spearman {tuned.score:.4f})")
    # the same rule every outer fold applies to its own searches
    winner_name = preferred(shipped)

    n_folds = min(N_FOLDS, n_blocks)
    print(f"evaluating by nested cross-validation: {n_folds} outer folds held out by block of "
          "archetypes, the search run again inside each on its training rows...", flush=True)
    evaluation = evaluate(frame, names, shipped)
    summary, selected = evaluation["metrics"], evaluation["selected_model"]
    leak = evaluation["twins_in_training"]
    print(f"held-out lists with a twin in training: {leak['as_split']:.1%} "
          f"({leak['by_archetype']:.1%} if archetypes were held out one by one)")

    k = frame.top_k
    print(f"\nmodel                     spearman   top-{k:<2d}     ndcg@{k:<2d}   r2        mae")
    for name, metrics in summary.items():
        print(f"{name:24s}  {metrics['spearman']['mean']:+.3f}     {metrics[f'top{k}']['mean']:.3f}     "
              f"{metrics[f'ndcg{k}']['mean']:.3f}     {metrics['r2']['mean']:+.3f}    "
              f"{metrics['mae']['mean']:.3f}")

    print(f"spearman of some lists by themselves ({1 - evaluation['order_in_training']:.1%} "
          "have a right order that was not in training):")
    for name in ("selected_model", "hand_tuned_baseline"):
        print(f"  {name}: " + ", ".join(
            f"{subset} {value:.4f}" for subset, value in evaluation["spearman_by_subset"][name].items()))

    picks = [fold["preferred"] for fold in evaluation["folds"]]
    print("\nthe folds' searches preferred: "
          + ", ".join(f"{name} in {picks.count(name)} of {len(picks)}" for name in dict.fromkeys(picks)))
    print(f"selected model (the tuned model each fold's search preferred): "
          f"Spearman {selected['spearman']['mean']:.4f} on held-out archetypes")
    for name in TUNED_MODELS:
        nested = summary[name]["spearman"]["mean"]
        earlier = evaluation["tuned_on_all_archetypes"][name]["spearman"]["mean"]
        print(f"  {name}: {nested:.4f} nested, {earlier:.4f} with the hyperparameters tuned on "
              f"every archetype (optimism {earlier - nested:+.4f})")
    print(f"\nshipping: {winner_name} (preferred by the search over every archetype)")

    # the comparison is the record of this run whether or not a model comes of it
    csv_path = RESULTS_DIR / f"{section.kind}_recommender_comparison.csv"
    _write_comparison_csv(csv_path, summary, frame.top_k)
    print(f"saved comparison table -> {csv_path.relative_to(PROJECT_ROOT)}")
    nested_path = RESULTS_DIR / f"{section.kind}_recommender_nested_cv.csv"
    _write_nested_cv_csv(nested_path, evaluation["folds"], frame.top_k)
    print(f"saved the folds' searches -> {nested_path.relative_to(PROJECT_ROOT)}")
    metrics_path = section.model_path.with_name(f"{section.kind}_recommender_metrics.json")

    # a model that ranks no better than the formula it replaces is not an
    # improvement on having no model: leave the app on the formula. A model
    # from an earlier run would still load and go on scoring, so it goes too,
    # with the metrics that describe it. Judged on the selected model: the
    # nested figure for the procedure that would produce the shipped one.
    if (selected["spearman"]["mean"]
            <= summary["hand_tuned_baseline"]["spearman"]["mean"]):
        for earlier in (section.model_path, metrics_path):
            if earlier.exists():
                earlier.unlink()
                print(f"removed {earlier.relative_to(PROJECT_ROOT)} (from an earlier run)")
        print("the selected model does not rank held-out patients better than the "
              f"deterministic formula — no {section.kind} model saved")
        return None

    winner = TUNED_MODELS[winner_name][0](shipped[winner_name].params, names)
    winner.fit(frame.X, frame.y)  # refit on everything for the shipped artifact

    print("permutation feature importance of the shipped model...")
    importance = _feature_importance(winner, frame, names)

    # n_jobs=-1 speeds up training/CV, but the app scores a few hundred rows
    # per predict call (see recommender.ml_score_batch) — too few for
    # parallel dispatch to pay for its thread pool. Serve serially; train in
    # parallel.
    if hasattr(winner, "n_jobs"):
        winner.n_jobs = None

    section.model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": winner, "kind": section.kind, "feature_version": section.feature_version,
         "sklearn_version": sklearn.__version__},
        section.model_path,
    )
    print(f"saved model -> {section.model_path.relative_to(PROJECT_ROOT)}")

    metrics = {
        "kind": section.kind, "winner": winner_name, "n_items": frame.n_items,
        "n_served_items": n_served,
        "n_rows": int(frame.X.shape[0]), "n_features": int(frame.X.shape[1]),
        "n_archetypes": n_archetypes, "n_blocks": n_blocks, "n_queries": n_queries,
        "n_distinct_answers": len(frame.twins.held_by),
        "n_folds": n_folds,
        # the searches over every archetype: what the shipped model is built with
        "tuned_params": {name: tuned.params for name, tuned in shipped.items()},
        "tuned_search_spearman": {name: tuned.score for name, tuned in shipped.items()},
        "monotonic_constraints": {name: sign for name, sign
                                  in zip(names, monotonic_constraints(names)) if sign},
        # nested: every tuned model's figures come from hyperparameters chosen
        # inside the outer fold, on its training archetypes
        "metrics": summary,
        "nested_cv": {
            "outer_folds": n_folds, "inner_folds": TUNING_CV_FOLDS,
            "candidates_per_search": TUNING_ITER, "grouped_by": "block of archetypes",
            "twins_in_training": leak,
            "order_in_training": evaluation["order_in_training"],
            "selected_model": selected,
            "preferred_per_fold": picks,
            "tuned_on_all_archetypes": evaluation["tuned_on_all_archetypes"],
            "spearman_by_subset": evaluation["spearman_by_subset"],
            "folds": evaluation["folds"],
        },
        "feature_importance": importance,
    }
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"saved metrics -> {metrics_path.relative_to(PROJECT_ROOT)}")
    print(f"{section.kind} model: {(time.perf_counter() - started) / 60:.1f} min", flush=True)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", choices=sorted(SECTIONS), help="train just one model")
    args = parser.parse_args()
    kinds = [args.only] if args.only else ["food", "recipe", "exercise"]
    # a fresh generator per model, so training one never shifts the other's data
    unsaved = [kind for kind in kinds
               if train(SECTIONS[kind], np.random.default_rng(RANDOM_STATE)) is None]
    if unsaved:
        # one model losing to the formula does not stop the other being trained
        raise SystemExit(f"no model saved for: {', '.join(unsaved)} — "
                         "the app scores those with the deterministic formula")


if __name__ == "__main__":
    main()
