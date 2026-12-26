"""Deterministic assessment engine: orchestrates clinical, diet, and lifestyle
modules into one Assessment result. Imports no LLM code — everything here is
reproducible from the inputs and the reference files.
"""

import copy

from src.clinical.bmi import PREGNANCY_KCAL, age_from_birth_year, daily_energy_target
from src.clinical.contraindication import excluded_tags, filter_items, rule_applies
from src.clinical.deficiency import ADULT_AGE, nutrient_targets
from src.clinical.kidney import with_estimated_egfr
from src.clinical.ramadan import ramadan_assessment
from src.clinical.risk_scoring import (
    bp_category,
    derive_conditions,
    overall_risk,
    score_biomarkers,
)
from src.db.models import Patient, Visit
from src.diet import excluded_foods
from src.diet.food_db import (
    FOOD_CSV,
    NUTRIENT_COLUMNS,
    Food,
    display_name,
    food_index,
    load_foods,
    untracked_nutrients,
)
from src.diet.condition_foods import condition_food_guide
from src.diet.household_fruit import fruits_in_season, visit_month
from src.diet.habits import (
    familiarity_map,
    food_habits,
    meals_per_week_map,
    median_familiarity,
    median_meals_per_week,
    portion_map,
)
from src.diet.matcher import active_backend, active_recipe_backend, rank_foods, rank_recipes
from src.diet.meal_plan import (
    MEAL_SPLIT,
    WEEKDAYS,
    build_meal_plan,
    capped_grams,
    coverage,
    household_caps,
    line_figures,
    plannable,
    ration_salt,
    serving_grams,
    summarize_week,
    unfilled_courses,
)
from src.diet.offered import offered_foods
from src.diet.recipe import INGREDIENTS_CSV, RECIPES_CSV, Recipe, load_recipes
from src.lifestyle.exercise_db import PLAN_GROUPS, load_exercises
from src.lifestyle.fitt_vp import build_fitt_plan, exercise_entry
from src.lifestyle.ranking import context_for
from src.lifestyle.screening import screen as exercise_screening, symptom_label

# 0.2.0: 672-food / 250-recipe datasets; recipes ranked as their own section
# 0.3.0: meal plan composed from household dishes; foods ranked by habit too
# 0.4.0: a week of meals (Saturday to Friday) instead of one day
# 0.5.0: plan lines report carbohydrate, fat and sodium; the energy target
#        records the inputs and steps it was worked out from
# 0.6.0: each day's cooking salt is set so the day stays under the sodium
#        limit; days and dish lines report that salt
# 0.7.0: no weight-loss deficit in pregnancy, trimester energy and pregnancy
#        food exclusions; reference intakes by age band; recorded conditions
#        drive the nutrient emphasis; dietary restrictions; the recorded
#        activity level; cautions for the reviewing physician
# 0.8.0: the trained recommenders are told the patient's findings and the
#        sodium limit, and score nutritional fit only, with household
#        familiarity applied to it as to the formula's; the assessment
#        records the findings. Plans made without the models are unchanged.
# 0.9.0: a nutrient no food has a value for (folate) no longer steers the
#        planner; when it was the only one still emphasized every dish
#        scored 0 and the recipe id chose the course
# 0.10.0: high cholesterol as a recorded condition: dishes cooked in solid
#         fats (ghee, butter, vanaspati, coconut and palm oil) are excluded,
#         fibre is emphasized, the reviewing physician is told what the food
#         table cannot count, and the recommenders learn it as a finding
# 0.11.0: the foods and dishes one patient does not eat, picked from the
#         food table and the recipe list: each food is left out in every
#         form, with every dish that uses it
# 0.12.0: the exercise prescription from the 408-exercise safety dataset:
#         the gate excludes what the dataset rates "avoid" for the patient's
#         conditions and what is not for their age or sex; each group is
#         ranked (trained exercise model or formula) and picked for variety;
#         balance training from 65; every exercise carries its dose, method,
#         easier version, the notes for the patient's conditions and a video
# 0.13.0: "top foods" weighted by how many of a week's main meals households
#         eat each food at (from every dish using it, with the recipe
#         workbook's meals-per-week midpoints), in proportion, instead of by
#         the highest 1-10 score among its dishes; onion is a seasoning, not
#         a top food. Dishes and the meal plan are unchanged.
#         nutrition.condition_foods: per condition, the foods to eat for it
#         and the foods and dishes its rule leaves out
#         (src.diet.condition_foods).
# 0.14.0: an ordinary household's week. The plan takes everyday dishes
#         (eaten nationwide, cooked at least a few times a month) before any
#         regional or festive one; breakfast changes from morning to morning
#         (an egg or a vegetable side in turn, and ruti on the mornings its
#         household frequency allows); fruit is offered by itself only if the
#         household survey names it and it is grown in the country, and the
#         plan's fruit is in season in the visit's month
#         (src.diet.household_fruit).
# 0.15.0: measured conditions and rules that each needed a citation. A visit
#         may carry HbA1c (ADA 2024 bands, as glucose), kidney function (eGFR,
#         or creatinine through CKD-EPI 2021; G3a-G5 make kidney disease,
#         KDIGO 2024), serum potassium (above 5.0 mmol/L with kidney disease,
#         potassium-rich vegetables, fruit and pulses leave the plan: KDIGO
#         Practice Point 3.11.5.2, NKF) and a lipid profile (ATP III; high
#         LDL or total cholesterol makes high cholesterol). The week holds
#         meat and egg to the HIES 2022 national grams a person eats; anaemia
#         is told to keep tea away from meals; pregnancy emphasizes iron and
#         protein and has foods to eat; exercises lying on the back stay in
#         the first trimester (they left the plan in every trimester); the
#         ACSM 2015 pre-exercise screening and, for diabetes, the IDF-DAR 2021
#         Ramadan risk score are worked out for the reviewing physician.
# 0.16.0: data and injuries. The food table carries the folate FCTB 2013,
#         IFCT 2017 and USDA SR28 report for each row's own code, so folate
#         is counted (coverage, and the anaemia and pregnancy emphasis it was
#         always listed in). Two wrong-food gap fills are undone: dried fesha
#         had a fresh Indian anchovy's minerals, bel had kodbel's vitamins;
#         dried fesha and dried silver pomfret (which had no minerals) take
#         the fresh fish of the same species' minerals at their own water
#         content, so dried-pomfret days count its sodium. The patient record
#         holds injured body regions: the gate leaves out the exercises the
#         dataset rates "avoid" with an injury there, and a "modify" ranks
#         lower and starts in its easier version. Exercises have Bangla names.
# 0.17.0: Bangla instructions. Each planned exercise carries Bangla for its
#         dose line, how to, easier version, take care and its notes for the
#         patient's "modify" conditions, and each dish its steps in Bangla
#         (all of them or none), beside the English, from the project's
#         translation tables (data/lifestyle/raw/exercise_text_bn.csv,
#         data/recipe/raw/recipe_steps_bn.csv; written for this project, not
#         yet reviewed). The plan the physician approves holds the text the
#         patient reads, and the Bangla report uses it. Nothing the engine
#         chooses or excludes changed.
# 0.17.1: retrained models. The food and recipe models are trained on
#         pregnant patients as the app describes them, with iron, protein
#         and folate emphasized; the training data left that out before.
#         All three are chosen and judged with patient types the label
#         scores alike held out together (scripts/train_recommenders.py).
#         Rules, gate and formula are unchanged; the models can order a
#         patient's foods and dishes differently.
# 0.18.0: the printed food table. The file the food table was built from had
#         left out whole rows of FCTB 2013's mineral and vitamin tables, and
#         some had been filled from another food. Every food FCTB lists now
#         takes each value its own row prints (scripts/extract_fctb.py,
#         data/food/schema.md correction 7), so the small fish carry their
#         calcium, iron and vitamin A; the food and recipe models are
#         retrained on it. A result names the nutrients a condition rules
#         out as a target (`ruled_out`: potassium with kidney disease or a
#         high potassium), and the review screen shows how much of each
#         daily target the plan reaches. Rules and gate are unchanged.
ENGINE_VERSION = "0.18.0"

# "Foods that suit your plan" spans the food groups rather than listing ten
# leafy greens: at most this many from any one group.
TOP_FOODS_PER_GROUP = 3
# ...and suggested dishes span dal, fish, greens and the rest the same way.
TOP_RECIPES_PER_CATEGORY = 3


def _cautions(patient: Patient, age: int, nutrition_cautions: list[str]) -> list[str]:
    """What the reviewing physician should check before approving: where the
    engine worked from an assumption, or emphasized something that is not
    safe for every patient. Shown on the review screen, never to the patient."""
    cautions = []
    if age < ADULT_AGE:
        cautions.append(
            f"This patient is {age}. The energy equation, the body mass index "
            "categories (and any weight adjustment made from them) and the nutrient "
            f"reference values are for adults aged {ADULT_AGE} and over; there are none "
            "here for children or adolescents, so check every target before approving."
        )
    if patient.pregnant and patient.pregnancy_trimester is None:
        cautions.append(
            "No trimester is recorded, so no pregnancy energy was added (the second "
            f"trimester adds {PREGNANCY_KCAL[2]} kcal a day, the third {PREGNANCY_KCAL[3]}). "
            "Record the trimester on the patient to add it."
        )
    return cautions + nutrition_cautions


_COURSE_NAMES = {"main": "main dish", "side": "side dish"}


def _short_plan_cautions(plan: dict, dishes: int, excluded: int, own_excluded: int) -> list[str]:
    """Said when the dishes left for a patient could not fill the week: the
    planner never fails, it leaves the course out, and a lunch of rice alone
    looks like any other plan line. `excluded` of the `dishes` in the recipe
    list are gated out for this patient, `own_excluded` of them by the foods
    recorded as not eaten - one seasoning there takes most dishes with it."""
    unfilled = unfilled_courses(plan)
    if not unfilled:
        return []
    meals = len({(weekday, meal) for weekday, meal, _ in unfilled})
    courses = list(dict.fromkeys(_COURSE_NAMES.get(course, course) for _, _, course in unfilled))
    own = (f", {own_excluded} of them by the foods recorded as not eaten" if own_excluded else "")
    return [
        f"Too few dishes are left for this patient to fill the plan: {meals} of the week's "
        f"{len(plan['days']) * len(MEAL_SPLIT)} meals are missing a course ({', '.join(courses)}). "
        f"{excluded} of the {dishes} dishes are excluded{own}. Check that each exclusion is "
        "meant in any amount, and complete the plan before approving."
    ]


def _labs_flagged(flags, biomarker: str) -> dict | None:
    flag = next((f for f in flags if f.biomarker == biomarker), None)
    return {"value": flag.value, "label": flag.label} if flag else None


def _lab_cautions(patient: Patient, visit: Visit, flags, conditions: list[str],
                  egfr_source: str | None, meal_plan: dict, gated_dishes: int,
                  gated_foods: int, recipes_by_id: dict[str, Recipe],
                  dal_left: bool = True) -> list[str]:
    """What the reviewing physician should know about the visit's kidney,
    potassium and lipid values: where one value decided a condition, where
    the food table cannot do what the guideline asks, and what the plan
    holds against it. Cited in the reference files the rules come from."""
    cautions = []
    recorded = set(patient.conditions or [])
    egfr = _labs_flagged(flags, "egfr")
    potassium = _labs_flagged(flags, "potassium")
    kidney = "chronic_kidney_disease" in conditions
    totals = meal_plan.get("totals") or {}

    if egfr and kidney and "chronic_kidney_disease" not in recorded:
        how = (" (estimated from the creatinine with the 2021 CKD-EPI equation)"
               if egfr_source == "ckd_epi_2021" else "")
        cautions.append(
            f"An eGFR of {egfr['value']:g}{how} makes this a kidney-disease plan. KDIGO 2024 "
            "does not take one value as chronic kidney disease (Practice Point 1.1.3.2): "
            "it may be an acute change. Record the condition on the patient once it is "
            "confirmed over 3 months, or check the value."
        )
    if kidney and visit.weight_kg and totals.get("protein_g"):
        per_kg = totals["protein_g"] / visit.weight_kg
        cautions.append(
            f"The plan gives {totals['protein_g']:.0f} g of protein a day, {per_kg:.1f} g per kg. "
            "KDIGO 2024 suggests 0.8 g/kg a day in kidney disease G3-G5 (Recommendation "
            "3.3.1.1) and avoiding more than 1.3 g/kg where it may progress (Practice Point "
            "3.3.1.1); the planner does not limit protein, so adjust the main dishes' "
            "portions if needed."
        )
    if "hyperkalemia" in conditions and rule_applies("hyperkalemia", conditions):
        measured = (f"Potassium {potassium['value']:g} mmol/L" if potassium
                    else "High blood potassium is recorded")
        cautions.append(
            f"{measured} with kidney disease: the plan leaves out the {gated_dishes} dishes "
            f"and {gated_foods} foods in which potassium-rich vegetables, fruit or pulses "
            "give 200 mg or more a serving (KDIGO 2024 Practice Point 3.11.5.2; National "
            "Kidney Foundation)" + ("" if dal_left else ", every dal among them")
            + ". Meat and fish still give potassium: "
            f"the week averages {totals.get('potassium_mg', 0):.0f} mg a day. KDIGO "
            "(Practice Point 3.11.5.1) advises a renal dietitian's individual assessment."
        )
    elif kidney and potassium is None:
        rich = []
        for day in meal_plan.get("days") or []:
            for items in day["meals"].values():
                for item in items:
                    recipe = recipes_by_id.get(item.get("recipe_id"))
                    if recipe and "high_potassium" in recipe.tags and recipe.name_en not in rich:
                        rich.append(recipe.name_en)
        listed = (": " + ", ".join(rich[:8]) + (", ..." if len(rich) > 8 else "")) if rich else ""
        cautions.append(
            "No serum potassium is recorded for this patient with kidney disease. KDIGO "
            "2024 limits potassium-rich foods only when potassium is high (Practice Point "
            "3.11.5.2) and does not endorse restricting fruit and vegetables otherwise, so "
            f"the plan keeps them. {len(rich)} of its dishes are high in potassium{listed}. "
            "Record the potassium at the visit to apply the rule."
        )
    elif potassium and potassium["label"].startswith("hyperkalemia") and not kidney:
        cautions.append(
            f"Potassium {potassium['value']:g} mmol/L: potassium is not emphasized. The rule "
            "that takes potassium-rich foods out is written for kidney disease (KDIGO 2024 "
            "Practice Point 3.11.5.2) and none is recorded, so check kidney function, and "
            "the sample: potassium measurements vary (Practice Point 3.11.1.1)."
        )

    ldl = _labs_flagged(flags, "ldl_cholesterol")
    if ldl and "high_cholesterol" not in conditions and ldl["value"] >= 100:
        diabetic = "diabetes" in conditions
        if ldl["label"] == "borderline_high" or diabetic:
            cautions.append(
                f"LDL cholesterol {ldl['value']:g} mg/dL. ATP III sets the LDL goal by risk "
                "category (below 100 mg/dL with heart disease or diabetes, below 130 with two "
                "or more risk factors) and starts lifestyle change above it"
                + ("; this patient has diabetes" if diabetic else "")
                + ". The engine does not count risk factors: record high cholesterol on the "
                "patient to apply its diet."
            )
    triglycerides = _labs_flagged(flags, "triglycerides")
    if triglycerides and triglycerides["label"] == "very_high_triglycerides":
        fat_share = (totals.get("fat_g", 0) * 9 / totals["kcal"] * 100) if totals.get("kcal") else 0
        cautions.append(
            f"Triglycerides {triglycerides['value']:g} mg/dL. At 500 mg/dL or more ATP III "
            "lowers them first, to prevent pancreatitis, with a very low-fat diet (under 15% "
            f"of energy from fat); this plan takes about {fat_share:.0f}% of its energy from "
            "fat and is not built to that."
        )
    return cautions


def _screening_cautions(screening: dict) -> list[str]:
    if not screening["recorded"]:
        return [
            "The ACSM pre-exercise screening is not recorded for this patient (regular "
            "exercise, known heart disease, symptoms such as chest pain or breathlessness). "
            "Ask before approving the exercise plan, and record it on the patient."
        ]
    if screening["clearance"] in (None, "not_needed"):
        return []
    symptoms = ", ".join(symptom_label(s).lower() for s in screening["symptoms"])
    assumed = (" Regular exercise was not recorded, so the screening takes the patient as "
               "not exercising." if screening["assumed"] else "")
    action = (" Approving this exercise plan is that clearance; the plan starts at light "
              "intensity." if screening["start_light"] else
              " The plan never prescribes vigorous exercise.")
    return [
        "ACSM 2015 pre-exercise screening: " + screening["recommendation_en"]
        + (f" Recorded: {symptoms}." if symptoms else "") + assumed + action
    ]


def _ramadan_caution(ramadan: dict) -> str:
    level = ("at least " if not ramadan["complete"] else "") + ramadan["category"]
    missing = ""
    if ramadan["missing"]:
        labels = [row["label"].lower() for row in ramadan["elements"] if row["answer"] is None]
        missing = (f" Not yet answered: {', '.join(labels)} (up to {ramadan['possible_max']:g} "
                   "points in all).")
    note = f" {ramadan['pregnancy_note']}" if ramadan.get("pregnancy_note") else ""
    return (
        f"The patient plans to fast in Ramadan. IDF-DAR 2021 risk score {ramadan['score']:g}: "
        f"{level} risk. {ramadan['advice_en']}{missing}{note} The meal plan is not changed "
        "for Ramadan."
    )


def build_assessment(patient: Patient, visit: Visit) -> dict:
    age = age_from_birth_year(patient.birth_year)
    energy = daily_energy_target(
        weight_kg=visit.weight_kg,
        height_cm=patient.height_cm,
        age=age,
        sex=patient.sex,
        activity=patient.activity_level,
        pregnant=patient.pregnant,
        trimester=patient.pregnancy_trimester,
    )

    # an eGFR the laboratory printed, or one estimated from the creatinine
    labs, egfr_source = with_estimated_egfr(visit.biomarkers or {}, age, patient.sex)
    flags = score_biomarkers(labs, patient.sex, patient.pregnant)

    conditions = list(derive_conditions(flags))
    for declared in patient.conditions or []:
        if declared not in conditions:
            conditions.append(declared)
    if patient.pregnant and "pregnancy" not in conditions:
        conditions.append("pregnancy")

    exclusions = excluded_tags(conditions, patient.dietary_restrictions or [],
                               age=age, sex=patient.sex, pregnant=patient.pregnant,
                               trimester=patient.pregnancy_trimester,
                               injuries=getattr(patient, "injuries", None) or [])
    nutrition = nutrient_targets(patient.sex, patient.pregnant, flags,
                                 conditions=conditions, age=age)
    cautions = _cautions(patient, age, nutrition.pop("cautions"))

    foods = load_foods()
    recipes = load_recipes(food_index(foods))
    # the foods and dishes this patient does not eat go through the gate
    # with the conditions' and restrictions' tags
    own = excluded_foods.resolve(patient.excluded_foods, foods, recipes)
    cautions += [
        f"'{name}' is recorded as something this patient does not eat, but it is no "
        "longer in the food database, so the plan could not leave it out. Check the "
        "plan for it, and record the food again on the patient."
        for name in own.missing
    ]
    allowed_foods = [f for f in filter_items(foods, exclusions.food_tags) if own.allows(f)]
    allowed_recipes = [r for r in filter_items(recipes, exclusions.food_tags) if own.allows(r)]
    # habits come from every dish, gated or not: whether households eat a
    # food doesn't depend on this patient's exclusions
    habits = food_habits(recipes)
    # Bangladeshi foods eaten in portions, fruit only if households buy it
    # and it is grown in the country, no liver (a usual portion is over the
    # vitamin A upper limit): src.diet.offered, which the food model's
    # training script judges the model on too
    candidate_foods = offered_foods(allowed_foods, habits)
    familiarity = familiarity_map(candidate_foods, habits, unknown=median_familiarity(recipes))
    candidate_meals = meals_per_week_map(candidate_foods, habits,
                                         unknown=median_meals_per_week(habits))
    candidate_portions = portion_map(candidate_foods, habits)
    suggested_recipes = [r for r in allowed_recipes if plannable(r)]

    targets = nutrition["targets"]
    emphasize = nutrition["emphasize"]
    findings = nutrition["findings"]
    limits = nutrition["limits"]

    exercises = load_exercises()
    allowed_exercises = filter_items(exercises, exclusions.exercise_tags)

    meal_plan = build_meal_plan(
        suggested_recipes,
        # the week's fruit is in season in the month of the visit
        fruits_in_season([f for f in candidate_foods if f.food_group == "fruit"],
                         visit_month(visit.created_at)),
        energy["target_kcal"], targets, emphasize,
        familiarity=familiarity, untracked=untracked_nutrients(foods),
        foods_by_id=food_index(foods),
        sodium_limit_mg=limits.get("sodium_mg"), findings=findings,
    )
    cautions += _short_plan_cautions(
        meal_plan, dishes=len(recipes), excluded=len(recipes) - len(allowed_recipes),
        own_excluded=len(own.recipe_ids))
    potassium_tags = {"high_potassium"} & exclusions.food_tags
    cautions += _lab_cautions(
        patient, visit, flags, conditions, egfr_source, meal_plan,
        gated_dishes=sum(1 for r in recipes if potassium_tags & set(r.tags) and plannable(r)),
        gated_foods=sum(1 for f in offered_foods(foods, habits) if potassium_tags & set(f.tags)),
        recipes_by_id={r.recipe_id: r for r in recipes},
        dal_left=any(r.category == "Dal" for r in suggested_recipes))

    # diabetes as the IDF-DAR score and the ACSM screening mean it: recorded,
    # or a diabetes-range value at the visit (pre-diabetes is not diabetes)
    has_diabetes = ("diabetes" in (patient.conditions or [])
                    or any(f.label == "diabetes_range" for f in flags))
    screening = exercise_screening(patient.exercise_screening, has_diabetes=has_diabetes,
                                   has_kidney_disease="chronic_kidney_disease" in conditions)
    cautions += _screening_cautions(screening)
    ramadan = (ramadan_assessment(patient.ramadan, labs=labs, pregnant=patient.pregnant)
               if has_diabetes else None)
    if ramadan:
        cautions.append(_ramadan_caution(ramadan))

    return {
        "engine_version": ENGINE_VERSION,
        "age": age,
        "anthropometrics": energy,
        "risk_flags": [f.as_dict() for f in flags],
        "bp_category": bp_category(flags),
        "overall_risk": overall_risk(flags),
        "conditions": conditions,
        # kidney function as scored: the laboratory's eGFR or the engine's
        # estimate from the creatinine
        **({"egfr": {"value": labs["egfr"], "source": egfr_source}} if egfr_source else {}),
        "dietary_restrictions": list(exclusions.applied_restrictions),
        # the body regions with an injury the exercise gate read (0.16.0)
        "injuries": list(exclusions.applied_injuries),
        # with the row name each was chosen under, so the plan editor can find
        # them again after a dataset replacement (see _own_exclusions)
        "excluded_foods": [
            {key: entry.get(key, "")
             for key in ("id", "kind", "name_en", "name_bn", "source_name")}
            for entry in own.items
        ],
        "cautions": cautions,
        "exclusions": {
            "food_tags": sorted(exclusions.food_tags),
            "exercise_tags": sorted(exclusions.exercise_tags),
            # what the patient's own excluded foods take out, id by id: every
            # form of each food, and every dish that uses one
            "food_ids": sorted(own.food_ids),
            "recipe_ids": sorted(own.recipe_ids),
        },
        "nutrition": {
            **nutrition,
            "scoring_backend": active_backend(),
            "recipe_scoring_backend": active_recipe_backend(),
            "top_foods": rank_foods(candidate_foods, emphasize, targets,
                                    meals_per_week=candidate_meals,
                                    per_group=TOP_FOODS_PER_GROUP,
                                    portion_g=candidate_portions,
                                    findings=findings, limits=limits),
            # the same evidence split by condition: what to eat for each,
            # and what its rule leaves out
            "condition_foods": condition_food_guide(
                conditions, foods=foods, recipes=recipes, allowed_foods=candidate_foods,
                habits=habits, meals_per_week=candidate_meals,
                portion_g=candidate_portions, targets=targets,
                untracked=untracked_nutrients(foods), findings=findings, limits=limits),
            "top_recipes": rank_recipes(suggested_recipes, emphasize, targets,
                                        per_category=TOP_RECIPES_PER_CATEGORY,
                                        findings=findings, limits=limits),
            "meal_plan": meal_plan,
        },
        "exercise_plan": build_fitt_plan(
            age=age,
            sex=patient.sex,
            weight_kg=visit.weight_kg,
            bmi_category=energy["bmi_category"],
            fitness_level=patient.fitness_level,
            overall_risk=overall_risk(flags),
            exercises=allowed_exercises,
            conditions=conditions,
            start_light=screening["start_light"],
            injuries=exclusions.applied_injuries,
        ),
        # for the reviewing physician only (report_template.for_patient)
        "exercise_screening": screening,
        **({"ramadan": ramadan} if ramadan else {}),
    }


_VALID_MEALS = ("breakfast", "lunch", "dinner", "snack")
_EXERCISE_GROUPS = PLAN_GROUPS


_CATALOGUE: tuple[tuple, list[dict]] | None = None


def excludable_foods() -> list[dict]:
    """Every dish and everyday food a patient record can exclude: what the
    forms' picker lists (see src.diet.excluded_foods.catalogue). Every
    patient form asks for it and anyone may, so it is worked out once for
    the data files as they are and again only when one of them changes."""
    global _CATALOGUE
    files = tuple(path.stat().st_mtime_ns if path.exists() else None
                  for path in (FOOD_CSV, RECIPES_CSV, INGREDIENTS_CSV))
    if _CATALOGUE is None or _CATALOGUE[0] != files:
        foods = load_foods()
        _CATALOGUE = (files, excluded_foods.catalogue(foods, load_recipes(food_index(foods))))
    return _CATALOGUE[1]


def excluded_food_entries(chosen: list, kept: list[dict] | None = None) -> list[dict]:
    """The entries to store on a patient for the foods and dishes a form
    sent, each an id or an id with the name the form showed (anything with
    `id` and `name_en`); `kept` is what the patient has now. Raises
    ValueError for an id that is in neither table, or no longer under that
    name."""
    if not chosen:
        return []  # most records: nothing to look up, so the tables stay unread
    picks = [item if isinstance(item, str) else (item.id, item.name_en or None)
             for item in chosen]
    foods = load_foods()
    return excluded_foods.record(picks, foods, load_recipes(food_index(foods)), kept)


def _own_exclusions(result: dict, foods: list[Food],
                    recipes: list[Recipe]) -> excluded_foods.OwnExclusions:
    """What this assessment's patient does not eat, in the tables as they
    are now. The entries are looked up again by the row name each was chosen
    under, as the patient's own are: the ids the assessment listed are row
    numbers, and after a dataset replacement they can be other foods. An
    assessment whose entries carry no row name is held to the ids it listed
    (none before engine 0.11.0)."""
    entries = result.get("excluded_foods") or []
    if entries and all(entry.get("source_name") for entry in entries):
        return excluded_foods.resolve(entries, foods, recipes)
    listed = result["exclusions"]
    return excluded_foods.OwnExclusions(
        (), frozenset(listed.get("food_ids") or ()), frozenset(listed.get("recipe_ids") or ()), ())


def allowed_foods_for(result: dict) -> list[dict]:
    """Current dishes and foods filtered by this assessment's contraindication
    exclusions: what the plan editor may add.

    Used by the plan editor so the physician always picks from live, allowed
    items with real energy densities — never from the list frozen inside an
    old assessment (which can go stale when the dataset is replaced). Dishes
    come first: plans are built from them. Every gated-in dish is offered,
    sweets included; only the automatic planner holds those back.
    """
    food_tags = set(result["exclusions"]["food_tags"])
    all_foods = load_foods()
    all_recipes = load_recipes(food_index(all_foods))
    own = _own_exclusions(result, all_foods, all_recipes)
    foods = [f for f in filter_items(all_foods, food_tags) if own.allows(f)]
    recipes = [r for r in filter_items(all_recipes, food_tags) if own.allows(r)]
    dishes = [
        {"kind": "recipe", "recipe_id": r.recipe_id, "name_en": r.name_en, "name_bn": r.name_bn,
         "food_group": r.category or "Dish",
         "serving_size_g": round(serving_grams(r)),
         "kcal_per_100g": round(r.per_serving["kcal"] / serving_grams(r) * 100)}
        for r in sorted(recipes, key=lambda r: (r.category, r.name_en.lower()))
        if serving_grams(r) > 0
    ]
    return dishes + [
        {"kind": "food", "food_id": f.food_id, "name_en": f.name_en, "name_bn": f.name_bn,
         "food_group": f.food_group, "kcal_per_100g": round(f.nutrients["kcal"])}
        for f in sorted(foods, key=lambda f: (f.food_group, f.name_en.lower()))
    ]


def _why_excluded(item: Food | Recipe, food_tags: set,
                  own: excluded_foods.OwnExclusions) -> str:
    """What keeps a food or dish out of this patient's plan: the excluded
    tags it carries, and whether the patient does not eat it."""
    reasons = sorted(set(item.tags) & food_tags)
    if not own.allows(item):
        reasons.append("the patient does not eat it")
    return ", ".join(reasons)


def _edited_dish(item, meal: str, all_recipes: dict, allowed_recipes: dict, food_tags: set,
                 own: excluded_foods.OwnExclusions) -> tuple[dict, dict, Recipe, float]:
    """A physician's dish line, re-validated and recomputed from the recipe
    data: grams -> servings -> per-serving nutrients. Also returns the recipe
    and the servings, which the day's salt is worked out from."""
    claimed = item.name_en.strip()
    recipe = allowed_recipes.get(item.recipe_id)
    if recipe is None:
        stale = all_recipes.get(item.recipe_id)
        if stale is None or (claimed and stale.name_en != claimed):
            label = claimed or item.recipe_id
            raise ValueError(
                f"'{label}' ({meal}) is no longer in the recipe database — "
                "remove it and choose a replacement from the list"
            )
        raise ValueError(f"'{stale.name_en}' ({meal}) is excluded for this patient — "
                         f"{_why_excluded(stale, food_tags, own)}")
    if claimed and recipe.name_en != claimed:
        raise ValueError(
            f"'{claimed}' ({meal}) comes from an older version of the recipe "
            "database — remove it and add its replacement from the list"
        )
    grams = serving_grams(recipe)
    qty_g = round(item.qty_g)
    servings = qty_g / grams
    nutrients = {c: recipe.per_serving.get(c, 0.0) * servings for c in NUTRIENT_COLUMNS}
    row = {
        "recipe_id": recipe.recipe_id, "name_en": recipe.name_en, "name_bn": recipe.name_bn,
        "category": recipe.category, "servings": round(servings, 2),
        "serving_size_g": round(grams), "qty_g": qty_g,
        **line_figures(nutrients, recipe, servings),
    }
    return row, nutrients, recipe, servings


def _edited_food(item, meal: str, all_foods: dict, allowed_foods: dict, food_tags: set,
                 own: excluded_foods.OwnExclusions) -> tuple[dict, dict]:
    """A physician's single-food line, re-validated and recomputed from the
    food table."""
    claimed = item.name_en.strip()
    food = allowed_foods.get(item.food_id)
    # the engine shows foods by their display name, the editor's list by the
    # table name; either is the same food
    if (food is not None and claimed
            and claimed not in (food.name_en, display_name(food.name_en))):
        # the dataset was replaced: this id now denotes a different food
        raise ValueError(
            f"'{claimed}' ({meal}) comes from an older version of the food "
            "database — remove it and add its replacement from the list"
        )
    if food is None:
        stale = all_foods.get(item.food_id)
        if stale is None or (claimed and claimed not in (
                stale.name_en, display_name(stale.name_en))):
            label = claimed or item.food_id
            raise ValueError(
                f"'{label}' ({meal}) is no longer in the food database — "
                "remove it and choose a replacement from the list"
            )
        raise ValueError(f"'{stale.name_en}' ({meal}) is excluded for this patient — "
                         f"{_why_excluded(stale, food_tags, own)}")
    qty_g = round(item.qty_g)
    nutrients = {c: food.nutrients[c] * qty_g / 100.0 for c in NUTRIENT_COLUMNS}
    row = {
        "food_id": food.food_id, "name_en": display_name(food.name_en),
        "name_bn": food.name_bn, "qty_g": qty_g, **line_figures(nutrients),
    }
    return row, nutrients


def recompute_edited_result(result: dict, weight_kg: float, edit) -> dict:
    """Rebuild the diet/exercise plan from physician edits, deterministically.

    Every edited food/exercise is re-validated against this assessment's
    contraindication exclusions, and all derived numbers (item kcal, totals,
    coverage, weekly volume) are recomputed from the reference datasets —
    nothing numeric is trusted from the client. Each edited day's cooking
    salt is fitted to the sodium limit again, as the planner does. Raises
    ValueError on any item the gate does not allow.
    """
    edited = copy.deepcopy(result)
    food_tags = set(result["exclusions"]["food_tags"])
    exercise_tags = set(result["exclusions"]["exercise_tags"])
    targets = result["nutrition"]["targets"]
    sodium_limit_mg = (result["nutrition"].get("limits") or {}).get("sodium_mg")
    target_kcal = (
        result["nutrition"]["meal_plan"].get("target_kcal")
        or result["anthropometrics"]["target_kcal"]
    )

    food_list = load_foods()
    all_foods = food_index(food_list)
    recipe_list = load_recipes(all_foods)
    all_recipes = {r.recipe_id: r for r in recipe_list}
    own = _own_exclusions(result, food_list, recipe_list)
    allowed_foods = {f.food_id: f for f in filter_items(food_list, food_tags) if own.allows(f)}
    allowed_recipes = {r.recipe_id: r for r in filter_items(recipe_list, food_tags)
                       if own.allows(r)}
    untracked = untracked_nutrients(food_list)
    week_dishes: list[tuple[Recipe, float]] = []

    def edited_day(day_meals: dict) -> tuple[dict, dict, dict]:
        meals: dict[str, list[dict]] = {}
        totals = {c: 0.0 for c in NUTRIENT_COLUMNS}
        dishes = []
        for meal, items in day_meals.items():
            if meal not in _VALID_MEALS:
                raise ValueError(f"unknown meal: {meal}")
            rows = []
            for item in items:
                if item.recipe_id is not None:
                    row, nutrients, recipe, servings = _edited_dish(
                        item, meal, all_recipes, allowed_recipes, food_tags, own)
                    dishes.append((row, recipe, servings))
                    week_dishes.append((recipe, servings))
                else:
                    row, nutrients = _edited_food(
                        item, meal, all_foods, allowed_foods, food_tags, own)
                for c in NUTRIENT_COLUMNS:
                    totals[c] += nutrients[c]
                rows.append(row)
            meals[meal] = rows
        return meals, totals, ration_salt(dishes, totals, sodium_limit_mg)

    original_days = result["nutrition"]["meal_plan"].get("days") or []
    if original_days and edit.days is None:
        raise ValueError("this plan covers a week — send the edited plan as days")
    if edit.days is not None:
        # a week plan: keep each day's weekday from the plan being edited
        week = []
        for index, day_meals in enumerate(edit.days):
            weekday = (original_days[index]["weekday"] if index < len(original_days)
                       else WEEKDAYS[index % len(WEEKDAYS)])
            meals, totals, salt = edited_day(day_meals)
            week.append((weekday, meals, totals, salt))
        plan = summarize_week(week, target_kcal, targets, untracked)
        if result["nutrition"]["meal_plan"].get("household_caps"):
            # the edited week's meat and egg against the household caps: the
            # editor is not held to them, the physician sees where it stands
            caps = household_caps()
            planned = {kind: 0.0 for kind in caps}
            for recipe, servings in week_dishes:
                for kind, grams in capped_grams(recipe, all_foods).items():
                    if kind in planned:
                        planned[kind] += grams * servings
            plan["household_caps"] = {f"{kind}_g": {"planned": round(planned[kind], 1),
                                                    "cap": round(cap, 1)}
                                      for kind, cap in caps.items()}
    else:
        # a one-day plan from an assessment made before weekly plans (engine < 0.4.0)
        meals, totals, salt = edited_day(edit.meals or {})
        plan = {
            "meals": meals,
            "totals": {c: round(v, 1) for c, v in totals.items()},
            **salt,
            "target_kcal": round(target_kcal),
            "coverage": coverage(totals, targets, untracked),
        }
        tracked_out = sorted(n for n in untracked if n in targets and n != "kcal")
        if tracked_out:
            plan["untracked"] = tracked_out
    plan["edited_by_physician"] = True
    edited["nutrition"]["meal_plan"] = plan

    if edit.exercise is not None and result.get("exercise_plan", {}).get("time"):
        plan = copy.deepcopy(result["exercise_plan"])
        ex = edit.exercise
        all_exercises = {e.exercise_id: e for e in load_exercises()}
        allowed_exercises = {
            e.exercise_id: e
            for e in filter_items(list(all_exercises.values()), exercise_tags)
        }
        # each kept exercise is listed as the engine lists it, with the notes
        # for this patient's conditions
        ctx = context_for(result.get("age", 0), "", result.get("conditions") or [],
                          "beginner", result.get("overall_risk", "low"),
                          (result.get("anthropometrics") or {}).get("bmi_category", ""),
                          injuries=result.get("injuries") or [])
        new_type: dict[str, list[dict]] = {}
        for group in _EXERCISE_GROUPS:
            ids = ex.type.get(group)
            if ids is None:
                if group in plan["type"]:
                    new_type[group] = plan["type"][group]
                continue
            rows = []
            for exercise_id in ids:
                exercise = allowed_exercises.get(exercise_id)
                if exercise is None:
                    stale = all_exercises.get(exercise_id)
                    name = stale.name_en if stale else f"one {group} exercise"
                    raise ValueError(
                        f"'{name}' is not allowed for this patient — remove it"
                    )
                if exercise.category != group:
                    raise ValueError(
                        f"exercise '{exercise_id}' is {exercise.category}, not {group}"
                    )
                rows.append(exercise_entry(exercise, ctx))
            new_type[group] = rows

        weekly_min = ex.aerobic_min_per_session * ex.aerobic_days
        aerobic_rows = new_type.get("aerobic") or []
        aerobic_mets = [r["met_value"] for r in aerobic_rows if r.get("met_value")]
        met_avg = sum(aerobic_mets) / len(aerobic_mets) if aerobic_mets else 0.0
        met_min = met_avg * weekly_min
        plan["frequency"] = {
            "aerobic_days": ex.aerobic_days,
            "strength_days": ex.strength_days,
            "flexibility_days": ex.flexibility_days,
        }
        balance_days = (ex.balance_days if ex.balance_days is not None
                        else result["exercise_plan"]["frequency"].get("balance_days"))
        if balance_days is not None and "balance" in new_type:
            plan["frequency"]["balance_days"] = balance_days
        plan["time"] = {
            "aerobic_min_per_session": ex.aerobic_min_per_session,
            "aerobic_min_per_week": weekly_min,
        }
        plan["type"] = new_type
        plan["volume"] = {
            "met_min_per_week": round(met_min),
            "est_kcal_per_week": round(met_min / 60.0 * weight_kg),
            "volume_factor": plan["volume"]["volume_factor"],
        }
        plan["edited_by_physician"] = True
        edited["exercise_plan"] = plan

    return edited
