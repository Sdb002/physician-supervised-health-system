"""The plan assistant's answers: for each kind of question, the part of the
approved plan that answers it, as data the dashboard words in English or
Bangla (dashboard/components/chat-reply.tsx).

Every answer is read from one approved plan: the physician's edited version
when there is one, without what is written for the physician
(report_template.for_patient). A dish's steps come from the plan's recipe
list, or, for a dish in the approved week that is not on it, from the recipe
dataset (the text the recipe pages show). Whether something a patient names
suits them is answered with the plan's own entries - the week's dishes and
foods, its lists of foods to eat and to avoid, the foods the patient does not
eat - and with the gate's tags (src/clinical/contraindication.py): a food or
dish carrying a tag the plan's gate excluded is "left out", never
"suitable". What the plan says nothing about is "not in your plan", with the
patient's doctor to ask.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache

from src.api.report_template import for_patient
from src.chat.names import Subject
from src.chat.text import find, phrase, question
from src.chat.understand import EXERCISE_KINDS, FOOD_KINDS, MEALS, Intent
from src.clinical.contraindication import condition_food_tags, restriction_food_tags
from src.diet.food_db import display_name, food_index, load_foods
from src.diet.matcher import recipe_details
from src.diet.recipe import load_recipes
from src.lifestyle.exercise_db import load_exercises
from src.lifestyle.schedule import WEEK, groups_on, weekly_schedule

# Bangladesh's national emergency service (police, fire and ambulance)
EMERGENCY_NUMBER = "999"
MAX_ITEMS = 6
MAX_RECIPES = 3
MAX_EXERCISES = 4

REPLY_KINDS = ("meals", "exercise_day", "recipe", "exercise", "check", "avoid_list", "eat_list",
               "why", "salt", "doctor_notes", "help", "medicine", "red_flag", "out_of_scope",
               "not_understood", "no_plan")

# what a week's plan line shows (as the daily task list does, and the dish's kind)
_LINE_FIELDS = ("food_id", "recipe_id", "name_en", "name_bn", "qty_g", "servings",
                "serving_size_g", "kcal", "category", "course")
# a "why" about salt is the high blood pressure finding's reason, and so on
TOPIC_CONDITIONS = {
    "salt": ("hypertension",), "sugar": ("diabetes",), "fat": ("high_cholesterol",),
    "iron": ("anemia",), "potassium": ("chronic_kidney_disease", "hyperkalemia"),
    "pregnancy": ("pregnancy",), "knee": ("knee_osteoarthritis",),
}


@dataclass(frozen=True)
class ApprovedPlan:
    """The plan the assistant answers from."""
    visit_id: int
    approved_at: datetime
    approved_by: str
    result: dict            # as approved: the physician's edited version when there is one
    comment: str = ""       # the physician's remark with the approval
    notes: tuple = ()       # the visit's doctor's notes: {"note", "physician_name", "created_at", "updated_at"}


@lru_cache(maxsize=1)
def _datasets() -> tuple[dict, dict, dict]:
    foods = load_foods()
    recipes = load_recipes(food_index(foods))
    return ({f.food_id: f for f in foods}, {r.recipe_id: r for r in recipes},
            {e.exercise_id: e for e in load_exercises()})


def weekday_of(day: date) -> str:
    # date.weekday() counts from Monday; the plan's week starts on Saturday
    return WEEK[(day.weekday() + 2) % 7]


def _when(day: str | None, today: date) -> tuple[str, str | None]:
    """The weekday asked about, and whether it is today or tomorrow."""
    tomorrow = today + timedelta(days=1)
    if day in (None, "today"):
        return weekday_of(today), "today"
    if day == "tomorrow":
        return weekday_of(tomorrow), "tomorrow"
    relative = ("today" if day == weekday_of(today)
                else "tomorrow" if day == weekday_of(tomorrow) else None)
    return day, relative


class _Plan:
    """Lookups over one approved result."""

    def __init__(self, result: dict):
        self.result = result
        self.nutrition = result.get("nutrition") or {}
        self.meal_plan = self.nutrition.get("meal_plan") or {}
        exclusions = result.get("exclusions") or {}
        self.food_tags = frozenset(exclusions.get("food_tags") or ())
        self.exercise_tags = frozenset(exclusions.get("exercise_tags") or ())
        self.own_food_ids = frozenset(exclusions.get("food_ids") or ())
        self.own_recipe_ids = frozenset(exclusions.get("recipe_ids") or ())
        self.conditions = list(result.get("conditions") or [])
        self.restrictions = list(result.get("dietary_restrictions") or [])
        self.exercise = result.get("exercise_plan") or {}

    def day(self, weekday: str) -> dict:
        days = self.meal_plan.get("days") or []
        if days:
            return next((d for d in days if d.get("weekday") == weekday), {})
        return self.meal_plan  # a one-day plan (before engine 0.4.0): every day the same

    def meals_on(self, weekday: str) -> dict[str, list]:
        if self.meal_plan.get("note"):
            return {}
        meals = self.day(weekday).get("meals") or {}
        return {meal: meals[meal] for meal in MEALS if meals.get(meal)}

    def week_lines(self):
        """(weekday, meal, line) for each line of the week, in order."""
        for weekday in WEEK:
            for meal, lines in self.meals_on(weekday).items():
                for line in lines:
                    yield weekday, meal, line

    def schedule(self) -> dict[str, list[str]]:
        frequency = self.exercise.get("frequency")
        return weekly_schedule(frequency) if frequency and not self.exercise.get("note") else {}

    def reasons(self, tags) -> dict:
        """Which of the patient's conditions and food restrictions leave out
        food with these tags."""
        tags = set(tags)
        return {
            "tags": sorted(tags),
            "conditions": [c for c in self.conditions
                           if set(condition_food_tags(c, self.conditions)) & tags],
            "restrictions": [r for r in self.restrictions if set(restriction_food_tags(r)) & tags],
        }

    def recipe_card(self, recipe_id: str) -> dict | None:
        """A dish as the recipe pages show it, and when the week has it."""
        listed = next((r for r in self.nutrition.get("top_recipes") or []
                       if r.get("recipe_id") == recipe_id), None)
        if listed is not None:
            card = dict(listed)
        else:
            recipe = _datasets()[1].get(recipe_id)
            if recipe is None:
                return None
            card = recipe_details(recipe)
        # the dataset's notes on a dish are for the physician, as on the recipe pages
        for key in ("score", "notes", "tags"):
            card.pop(key, None)
        card["when"] = [{"day": d, "meal": m} for d, m, line in self.week_lines()
                        if line.get("recipe_id") == recipe_id][:7]
        return card

    def in_plan(self, recipe_id: str) -> bool:
        return (any(line.get("recipe_id") == recipe_id for _, _, line in self.week_lines())
                or any(r.get("recipe_id") == recipe_id for r in self.nutrition.get("top_recipes") or []))


def _line(line: dict) -> dict:
    return {key: line[key] for key in _LINE_FIELDS if key in line}


def _name(entry: dict) -> dict:
    shown = {key: entry[key] for key in ("food_id", "recipe_id", "exercise_id") if entry.get(key)}
    return {**shown, "name_en": entry.get("name_en") or "", "name_bn": entry.get("name_bn") or ""}


_DISH_WORDS: dict[str, tuple] = {}


def _named_in(subject: Subject, name_en: str, name_bn: str) -> bool:
    """Whether a dish's name puts it under a food or kind of food ("potato"
    in Spiced Potato Stir-fry, মাছ in শিং মাছ দিয়ে লাল শাক)."""
    words = _DISH_WORDS.get(subject.key)
    if words is None:
        words = _DISH_WORDS[subject.key] = tuple(p for p in map(phrase, subject.dish_words) if p)
    english, bangla = question(name_en or ""), question(name_bn or "")
    return any(find(p, english if p.is_english else bangla) for p in words)


class _Matcher:
    """Whether an entry of a plan - a line of its week, a food or dish on one
    of its lists - is the thing a patient asked about."""

    def __init__(self, subject: Subject):
        self.subject = subject
        self.foods, self.recipes, _ = _datasets()

    def food(self, food_id: str | None, food_group: str | None = None) -> bool:
        if not food_id:
            return False
        if food_id in self.subject.food_ids:
            return True
        group = food_group or (self.foods[food_id].food_group if food_id in self.foods else None)
        return group is not None and group in self.subject.food_groups

    def dish(self, recipe_id: str | None, category: str | None, name_en: str, name_bn: str) -> bool:
        if not recipe_id:
            return False
        if recipe_id in self.subject.recipe_ids:
            return True
        if self.subject.kind == "dish":
            return False
        recipe = self.recipes.get(recipe_id)
        category = category or (recipe.category if recipe else None)
        if category and category in self.subject.categories:
            return True
        return bool(self.subject.dish_words) and _named_in(self.subject, name_en, name_bn)

    def entry(self, entry: dict) -> bool:
        if entry.get("recipe_id"):
            return self.dish(entry["recipe_id"], entry.get("category"), entry.get("name_en", ""),
                             entry.get("name_bn", ""))
        return self.food(entry.get("food_id"), entry.get("food_group"))

    def tags(self, entry: dict) -> frozenset:
        """The tags the dataset gives an entry's food or dish now."""
        if entry.get("recipe_id") in self.recipes:
            return frozenset(self.recipes[entry["recipe_id"]].tags)
        if entry.get("food_id") in self.foods:
            return frozenset(self.foods[entry["food_id"]].tags)
        return frozenset()


def _key(entry: dict) -> str:
    return entry.get("recipe_id") or entry.get("food_id") or entry.get("name_en", "")


def check_food(subject: Subject, plan: _Plan) -> dict:
    """What the approved plan says about a food, a dish or a kind of food."""
    match = _Matcher(subject)
    own: list[dict] = []
    avoid: dict[str, dict] = {}
    planned: dict[str, dict] = {}
    suitable: dict[str, dict] = {}

    def left_out(entry: dict, tags, conditions=None) -> None:
        reasons = plan.reasons(tags)
        if conditions is not None:
            reasons["conditions"] = sorted(set(reasons["conditions"]) | set(conditions))
        found = avoid.setdefault(_key(entry), {**_name(entry), "tags": [], "conditions": [],
                                               "restrictions": []})
        for field in ("tags", "conditions", "restrictions"):
            found[field] = sorted(set(found[field]) | set(reasons[field]))

    # what the patient told their doctor they do not eat
    for entry in plan.result.get("excluded_foods") or []:
        as_entry = ({"recipe_id": entry.get("id")} if entry.get("kind") == "recipe"
                    else {"food_id": entry.get("id")})
        if match.entry({**as_entry, "name_en": entry.get("name_en", ""),
                        "name_bn": entry.get("name_bn", "")}):
            own.append(_name(entry))
    if not own and (subject.food_ids & plan.own_food_ids or subject.recipe_ids & plan.own_recipe_ids):
        # a dish with a food in it they do not eat
        own.append({"name_en": subject.name_en, "name_bn": subject.name_bn, "contains": True})

    # the plan's lists of what to avoid for each condition
    for guide in plan.nutrition.get("condition_foods") or []:
        for entry in (guide.get("avoid_foods") or []) + (guide.get("avoid_dishes") or []):
            if match.entry(entry):
                left_out(entry, entry.get("reasons") or [], [guide.get("condition")])

    # the gate: a food or dish carrying a tag it excluded for this patient
    gated = False  # the thing asked about itself, not only some of its kind
    if subject.kind == "dish":
        for recipe_id in subject.recipe_ids:
            recipe = match.recipes.get(recipe_id)
            if recipe and set(recipe.tags) & plan.food_tags:
                gated = True
                left_out({"recipe_id": recipe_id, "name_en": recipe.name_en, "name_bn": recipe.name_bn},
                         set(recipe.tags) & plan.food_tags)
    elif subject.kind == "food":
        rows = [match.foods[f] for f in sorted(subject.food_ids) if f in match.foods]
        excluded = [(f, set(f.tags) & plan.food_tags) for f in rows if set(f.tags) & plan.food_tags]
        if rows and len(excluded) == len(rows):
            gated = True
            left_out({"food_id": rows[0].food_id, "name_en": subject.name_en, "name_bn": subject.name_bn},
                     set().union(*(tags for _, tags in excluded)))
        else:
            for food, tags in excluded[:3]:
                left_out({"food_id": food.food_id, "name_en": display_name(food.name_en),
                          "name_bn": food.name_bn}, tags)
    elif subject.kind == "food_kind" and subject.restriction_tags & plan.food_tags:
        left_out({"name_en": subject.name_en, "name_bn": subject.name_bn},
                 subject.restriction_tags & plan.food_tags)

    # where the approved week has it
    for weekday, meal, line in plan.week_lines():
        if match.entry(line):
            found = planned.setdefault(_key(line), {**_name(line), "when": []})
            if len(found["when"]) < 7:
                found["when"].append({"day": weekday, "meal": meal})

    # the plan's lists of foods and dishes that suit the patient
    lists = [plan.nutrition.get("top_foods") or [], plan.nutrition.get("top_recipes") or []]
    lists += [guide.get("eat") or [] for guide in plan.nutrition.get("condition_foods") or []]
    for entry in (e for listed in lists for e in listed):
        if match.entry(entry) and _key(entry) not in planned:
            suitable.setdefault(_key(entry), _name(entry))

    # nothing the gate excludes is offered as suitable, whatever a list says:
    # an entry whose food now carries an excluded tag moves to the left-out list
    for listing in (planned, suitable):
        for key, entry in list(listing.items()):
            tags = match.tags(entry) & plan.food_tags
            if tags:
                left_out(entry, tags)
                if listing is suitable:
                    del listing[key]
    conflict = bool(set(planned) & set(avoid))

    if own and subject.kind in ("food", "dish"):
        status = "not_eaten"
    elif gated:
        status = "avoid"  # even with a dish of it in the week: the food itself is left out
    elif planned:
        status = "planned"
    elif avoid:
        status = "avoid"
    elif suitable:
        status = "suitable"
    elif own:
        status = "not_eaten"
    else:
        status = "not_in_plan"
    return {
        "subject": subject.as_dict(), "status": status, "own": own[:MAX_ITEMS],
        "avoid": list(avoid.values())[:MAX_ITEMS], "planned": list(planned.values())[:MAX_ITEMS],
        "suitable": list(suitable.values())[:MAX_ITEMS], "conflict": conflict,
    }


def check_exercise(subject: Subject, plan: _Plan) -> dict:
    """What the approved plan says about an exercise or a kind of exercise."""
    exercises = _datasets()[2]
    schedule = plan.schedule()
    planned = []
    for group, items in (plan.exercise.get("type") or {}).items():
        for item in items or []:
            if item.get("exercise_id") in subject.exercise_ids:
                planned.append({"group": group, "days": schedule.get(group, []), "item": item})
    if planned:
        status = "planned"
    else:
        known = [exercises[i] for i in sorted(subject.exercise_ids) if i in exercises]
        left_out = [e for e in known if set(e.tags) & plan.exercise_tags]
        status = "avoid" if known and len(left_out) == len(known) else "not_in_plan"
    return {"subject": subject.as_dict(), "status": status, "planned": planned[:MAX_EXERCISES]}


def _check(subject: Subject, plan: _Plan) -> dict:
    return check_exercise(subject, plan) if subject.kind in EXERCISE_KINDS else check_food(subject, plan)


def _asks_doctor(check: dict) -> bool:
    return check["status"] in ("not_in_plan", "unknown") or check.get("conflict", False)


def _meals(intent: Intent, plan: _Plan, today: date) -> dict:
    weekday, relative = _when(intent.day, today)
    meals = plan.meals_on(weekday)
    if intent.meal:
        meals = {intent.meal: meals.get(intent.meal, [])}
    day = plan.day(weekday)
    return {
        "kind": "meals", "day": weekday, "relative": relative, "meal": intent.meal,
        "meals": {meal: [_line(line) for line in lines] for meal, lines in meals.items()},
        "kcal": round(sum(line.get("kcal", 0) for lines in plan.meals_on(weekday).values()
                          for line in lines)),
        "target_kcal": plan.meal_plan.get("target_kcal"),
        "salt_g": day.get("salt_g"), "recipe_salt_g": day.get("recipe_salt_g"),
        "unplanned": not any(plan.meals_on(d) for d in WEEK),
    }


def _exercise_day(intent: Intent, plan: _Plan, today: date) -> dict:
    weekday, relative = _when(intent.day, today)
    frequency = plan.exercise.get("frequency")
    groups = []
    if frequency and not plan.exercise.get("note"):
        for group in groups_on(frequency, weekday):
            items = (plan.exercise.get("type") or {}).get(group) or []
            if items:
                groups.append({
                    "group": group, "items": items,
                    "minutes": ((plan.exercise.get("time") or {}).get("aerobic_min_per_session")
                                if group == "aerobic" else None),
                })
    return {
        "kind": "exercise_day", "day": weekday, "relative": relative, "groups": groups,
        "target_hr_bpm": (plan.exercise.get("intensity") or {}).get("target_hr_bpm"),
        "unplanned": not (frequency and not plan.exercise.get("note")),
    }


def _recipe(intent: Intent, plan: _Plan, today: date) -> dict:
    cards: list[dict] = []
    checks: list[dict] = []
    reply = {"kind": "recipe"}
    if not intent.subjects:
        # "how do I cook today's lunch": the dishes of that meal, or that day
        weekday, relative = _when(intent.day, today)
        meals = plan.meals_on(weekday)
        if intent.meal:
            meals = {intent.meal: meals.get(intent.meal, [])}
        ids = list(dict.fromkeys(line["recipe_id"] for lines in meals.values()
                                 for line in lines if line.get("recipe_id")))
        cards = [card for card in map(plan.recipe_card, ids) if card][:MAX_RECIPES]
        reply.update(day=weekday, relative=relative, meal=intent.meal)
    for subject in intent.subjects:
        if subject.kind == "dish":
            recipe_id = next(iter(subject.recipe_ids))
            card = plan.recipe_card(recipe_id) if plan.in_plan(recipe_id) else None
            if card and not _check(subject, plan)["avoid"]:
                cards.append(card)
                continue
        elif subject.kind in FOOD_KINDS:
            # a food or a kind of food: its dishes in the approved week
            check = check_food(subject, plan)
            ids = [p["recipe_id"] for p in check["planned"] if p.get("recipe_id")]
            found = [card for card in map(plan.recipe_card, ids[:2]) if card]
            if found and check["status"] == "planned":
                cards.extend(found)
                continue
        checks.append(_check(subject, plan))
    unique = list({card["recipe_id"]: card for card in cards}.values())
    reply.update(recipes=unique[:MAX_RECIPES], checks=checks,
                 forward=any(_asks_doctor(c) for c in checks))
    return reply


def _exercise(intent: Intent, plan: _Plan, today: date) -> dict:
    items: dict[str, dict] = {}
    checks: list[dict] = []
    for subject in intent.subjects:
        check = _check(subject, plan)
        if check["status"] == "planned" and subject.kind in EXERCISE_KINDS:
            for planned in check["planned"]:
                items.setdefault(planned["item"].get("exercise_id") or planned["item"]["name_en"], planned)
        else:
            checks.append(check)
    if not intent.subjects:
        return _exercise_day(intent, plan, today)
    return {"kind": "exercise", "items": list(items.values())[:MAX_EXERCISES], "checks": checks,
            "forward": any(_asks_doctor(c) for c in checks)}


def _food_check(intent: Intent, plan: _Plan, today: date) -> dict:
    checks = [_check(subject, plan) for subject in intent.subjects]
    checks += [{"subject": {"key": None, "kind": "unknown", "name_en": words, "name_bn": words},
                "status": "unknown"} for words in intent.unmatched]
    if not checks:
        checks = [{"subject": None, "status": "unknown"}]
    return {"kind": "check", "checks": checks, "forward": any(_asks_doctor(c) for c in checks)}


def _avoid_list(intent: Intent, plan: _Plan, today: date) -> dict:
    keep = ("condition", "avoid_tags", "avoid_foods", "avoid_dishes", "avoid_advice")
    return {
        "kind": "avoid_list",
        "conditions": [{key: guide.get(key) for key in keep if guide.get(key) is not None}
                       for guide in plan.nutrition.get("condition_foods") or []
                       if guide.get("avoid_foods") or guide.get("avoid_dishes") or guide.get("avoid_advice")],
        "own": [_name(e) for e in plan.result.get("excluded_foods") or []],
        "restrictions": plan.restrictions,
    }


def _eat_list(intent: Intent, plan: _Plan, today: date) -> dict:
    return {
        "kind": "eat_list",
        "foods": [_name(f) | {"food_group": f.get("food_group")}
                  for f in (plan.nutrition.get("top_foods") or [])[:8]],
        "conditions": [{"condition": guide.get("condition"), "nutrients": guide.get("nutrients") or [],
                        "eat": [_name(f) for f in (guide.get("eat") or [])[:MAX_ITEMS]]}
                       for guide in plan.nutrition.get("condition_foods") or [] if guide.get("eat")],
    }


def _why(intent: Intent, plan: _Plan, today: date) -> dict:
    said = plan.nutrition.get("patient_rationales") or {}
    reasons = [{"condition": c, "en": text.get("en", ""), "bn": text.get("bn", "")}
               for c, text in said.items()]
    wanted = TOPIC_CONDITIONS.get(intent.topic or "")
    about_topic = [r for r in reasons if wanted and r["condition"] in wanted]
    return {
        "kind": "why", "topic": intent.topic,
        "reasons": about_topic or reasons, "topic_found": bool(about_topic),
        "conditions": plan.conditions,
        "gate_applied": bool(plan.food_tags or plan.exercise_tags),
    }


def _salt(intent: Intent, plan: _Plan, today: date) -> dict:
    weekday, relative = _when(intent.day, today)
    day = plan.day(weekday)
    return {
        "kind": "salt", "day": weekday, "relative": relative,
        "salt_g": day.get("salt_g"), "recipe_salt_g": day.get("recipe_salt_g"),
        "sodium_limit_mg": (plan.nutrition.get("limits") or {}).get("sodium_mg"),
    }


_HANDLERS = {
    "meals": _meals, "exercise_day": _exercise_day, "recipe": _recipe, "exercise": _exercise,
    "food_check": _food_check, "avoid_list": _avoid_list, "eat_list": _eat_list, "why": _why,
    "salt": _salt,
}


def compose(intent: Intent, plan: ApprovedPlan | None, today: date) -> dict:
    """The answer to a question, read from the patient's approved plan."""
    if intent.kind == "red_flag":
        reply = {"kind": "red_flag", "emergency_number": EMERGENCY_NUMBER, "forward": True}
    elif intent.kind == "medicine":
        reply = {"kind": "medicine", "forward": True}
    elif intent.kind == "other":
        reply = {"kind": "out_of_scope", "forward": True}
    elif intent.kind == "help":
        reply = {"kind": "help"}
    elif plan is None:
        reply = {"kind": "no_plan"}
    elif intent.kind == "doctor_notes":
        reply = {"kind": "doctor_notes", "comment": plan.comment, "notes": list(plan.notes)}
    elif intent.kind in _HANDLERS:
        reply = _HANDLERS[intent.kind](intent, _Plan(for_patient(plan.result)), today)
    else:
        reply = {"kind": "not_understood", "forward": True}
    reply.setdefault("forward", False)
    reply["understood_by"] = intent.understood_by
    reply["plan"] = None if plan is None else {
        "visit_id": plan.visit_id, "approved_at": plan.approved_at, "approved_by": plan.approved_by}
    return reply
