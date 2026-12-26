"""The plan assistant answers a patient from the plan their physician approved
and nothing else (src/chat, src/api/plan_chat.py, POST /me/chat).

What these tests hold it to:
- before a plan is approved it answers nothing about one, and it never reads
  an assessment still waiting for review;
- every answer is a slice of the approved plan (the physician's edited
  version), without what is written for the physician;
- nothing the gate excludes for the patient is ever offered as suitable;
- signs of an emergency and questions about medicines are never answered
  from the plan, whatever a language model says;
- no word a language model writes reaches the patient, and the deterministic
  package imports no LLM code.
"""

import json
from datetime import date, datetime, timezone

import pytest

from src.api import daily_tasks, plan_chat
from src.api.daily_tasks import tasks_for
from src.api.services import build_assessment, excluded_food_entries
from src.chat import names
from src.chat.answer import ApprovedPlan, _datasets, _Plan, check_food, compose, weekday_of
from src.chat.names import catalogue, subjects_in
from src.chat.text import find, phrase, question
from src.chat.understand import Intent, understand
from src.db.models import Patient, Visit
from src.diet import recommender
from src.lifestyle import recommender as exercise_recommender
from src.llm import chat_router
from src.llm.client import LLMUnavailableError
from tests.test_llm_isolation import scan_for_llm_imports

NO_AUTH = {"Authorization": ""}
SATURDAY = date(2026, 11, 28)


# --- finding names -------------------------------------------------------------

def test_bangla_words_are_found_with_their_endings_only():
    assert find(phrase("আম"), question("আমের জুস"))       # mango's
    assert not find(phrase("আম"), question("আমার জন্য"))  # "for me"
    assert find(phrase("চা"), question("চা খাব")) and find(phrase("চা"), question("চায়ের কাপ"))
    assert not find(phrase("চা"), question("চার কাপ")) and not find(phrase("চা"), question("আমি চাই"))
    assert not find(phrase("ডাল"), question("ডালিম"))     # pomegranate is not dal
    assert find(phrase("মাছ"), question("মাছের ঝোল"))
    # English words match whole, in the singular
    assert find(phrase("potato"), question("Potatoes?"))
    assert not find(phrase("tea"), question("teaspoon"))


@pytest.mark.parametrize("asked, kind, name", [
    ("beef", "food", "Beef"),
    ("ami ki gorur mangsho khete pari", "food", "Beef"),
    ("গরুর মাংস খাওয়া যাবে?", "food", "Beef"),
    ("is ilish ok", "food", "Hilsa"),
    ("আলু", "food", "Potato, Diamond"),
    ("beef curry with potato", "dish", "Beef Curry with Potato"),   # the longer name wins
    ("eggs", "food_kind", "Eggs"),
    ("dim", "food_kind", "Eggs"),
    ("মুরগির ডিম", "food", "Egg, chicken"),
    ("brisk walking", "exercise", "Brisk walking"),
    ("can I go running", "exercise_kind", "Running"),
])
def test_names_are_found_in_english_bangla_and_romanized_bangla(asked, kind, name):
    found = subjects_in(asked)
    assert [(s.kind, s.name_en) for s in found][:1] == [(kind, name)]


def test_every_other_name_still_points_at_a_food():
    # a dataset change that renames a food must not silently drop its other names
    index = catalogue()
    missing = [listed for listed in names._ALSO_CALLED if phrase(listed).text not in index.by_phrase]
    assert missing == []


# --- what a question asks ------------------------------------------------------

@pytest.mark.parametrize("asked, kind, day, meal", [
    ("what do I eat for lunch today?", "meals", "today", "lunch"),
    ("আজ দুপুরে কী খাব?", "meals", "today", "lunch"),
    ("kal sokale ki nasta?", "meals", "tomorrow", "breakfast"),
    ("বিকালের নাস্তা", "meals", None, "snack"),
    ("what is for dinner on tuesday", "meals", "tuesday", "dinner"),
    ("how many calories should I eat", "meals", None, None),
    ("can I eat beef?", "food_check", None, None),
    ("ami ki chini khete pari", "food_check", None, None),
    ("how do I cook today's lunch", "recipe", "today", "lunch"),
    ("how to make catla curry with cauliflower", "recipe", None, None),
    ("what exercise should I do today", "exercise_day", "today", None),
    ("how do I do brisk walking", "exercise", None, None),
    ("what should I avoid", "avoid_list", None, None),
    ("which foods are good for me", "eat_list", None, None),
    ("why no salt?", "why", None, None),
    ("how much salt can I use tomorrow", "salt", "tomorrow", None),
    ("what did my doctor say", "doctor_notes", None, None),
    ("hello", "help", None, None),
    ("my knee hurts", "other", None, None),
    ("আমার জ্বর", "other", None, None),
    ("pizza", "unknown", None, None),
])
def test_questions_are_understood(asked, kind, day, meal):
    intent = understand(asked)
    assert (intent.kind, intent.day, intent.meal) == (kind, day, meal), asked


@pytest.mark.parametrize("asked, kind", [
    ("I have chest pain", "red_flag"),
    ("can I eat rice? my chest hurts", "red_flag"),
    ("আমার বুকে ব্যথা হচ্ছে", "red_flag"),
    ("buke betha", "red_flag"),
    ("can I eat banana with my metformin", "medicine"),
    ("insulin before lunch?", "medicine"),
    ("ওষুধ খাওয়ার আগে কী খাব", "medicine"),
])
def test_emergencies_and_medicines_come_before_any_plan_question(asked, kind):
    assert understand(asked).kind == kind


# --- answers from a plan ----------------------------------------------------------

@pytest.fixture(scope="module")
def synthetic_plan():
    """An approved plan for a synthetic patient with diabetes, high blood
    pressure, anaemia and high cholesterol, who eats no beef and no rohu."""
    rohu = subjects_in("rohu")[0].key.split(":", 1)[1]
    patient = Patient(name="Synthetic", sex="female", birth_year=1968, height_cm=152,
                      pregnant=False, conditions=["hypertension"],
                      dietary_restrictions=["no_beef"],
                      excluded_foods=excluded_food_entries([rohu]), fitness_level="beginner",
                      activity_level="light", injuries=[], exercise_screening=None, ramadan=None)
    visit = Visit(weight_kg=68, biomarkers={"fasting_glucose": 140, "systolic_bp": 150,
                                            "diastolic_bp": 95, "hemoglobin": 10.5,
                                            "total_cholesterol": 250},
                  created_at=datetime(2026, 11, 20, tzinfo=timezone.utc))
    with pytest.MonkeyPatch.context() as mp:  # the deterministic formula, as the suite pins
        mp.setattr(recommender, "load_model", lambda: None)
        mp.setattr(recommender, "load_recipe_model", lambda: None)
        mp.setattr(exercise_recommender, "load_model", lambda: None)
        result = build_assessment(patient, visit)
    result["cautions"] = ["CAUTION-FOR-THE-PHYSICIAN"]
    return ApprovedPlan(7, datetime(2026, 11, 24), "Dr Test", result, comment="Walk daily.")


def _ask(text: str, plan, today=SATURDAY) -> dict:
    return compose(understand(text), plan, today)


def test_the_days_meals_are_the_approved_plans(synthetic_plan):
    reply = _ask("what do I eat today", synthetic_plan)
    meals = {t["group"]: [i["name_en"] for i in t["items"]]
             for t in tasks_for(synthetic_plan.result, weekday_of(SATURDAY)) if t["kind"] == "meal"}
    assert reply["kind"] == "meals" and reply["day"] == "saturday" and reply["relative"] == "today"
    assert {m: [line["name_en"] for line in lines] for m, lines in reply["meals"].items()} == meals
    assert reply["plan"]["visit_id"] == 7


def test_what_is_written_for_the_physician_never_reaches_an_answer(synthetic_plan):
    for asked in ("what do I eat today", "why this plan", "what should I avoid", "can I eat fish",
                  "what exercise today", "how do I cook today's lunch", "which foods are good",
                  "how much salt today", "what did my doctor say"):
        text = json.dumps(_ask(asked, synthetic_plan), default=str)
        assert "CAUTION-FOR-THE-PHYSICIAN" not in text, asked
        assert "exercise_screening" not in text and "ramadan" not in text, asked


def test_nothing_the_gate_excludes_is_ever_offered_as_suitable(synthetic_plan):
    plan = _Plan(synthetic_plan.result)
    foods, recipes = _datasets()[:2]
    excluded = plan.food_tags
    assert excluded  # the patient has food rules: high_sodium, high_sugar, solid_fat, contains_beef

    def tags(entry):
        if entry.get("recipe_id"):
            return set(recipes[entry["recipe_id"]].tags)
        return set(foods[entry["food_id"]].tags) if entry.get("food_id") else set()

    checked = 0
    for subject in catalogue().subjects.values():
        if subject.kind not in ("food", "dish", "food_kind"):
            continue
        check = check_food(subject, plan)
        offered = check["planned"] + check["suitable"]
        assert not [e["name_en"] for e in offered if tags(e) & excluded], subject.name_en
        rows = [foods[f] for f in subject.food_ids if f in foods]
        if subject.kind == "dish":
            rows = [recipes[r] for r in subject.recipe_ids]
        if subject.kind != "food_kind" and rows and all(set(r.tags) & excluded for r in rows):
            assert check["status"] in ("avoid", "not_eaten"), subject.name_en
        checked += 1
    assert checked > 700


def test_what_a_named_food_gets(synthetic_plan):
    sugar = _ask("ami ki chini khete pari", synthetic_plan)["checks"][0]
    assert sugar["status"] == "avoid" and "diabetes" in sugar["avoid"][0]["conditions"]

    beef = _ask("can I eat beef", synthetic_plan)["checks"][0]
    assert beef["status"] == "avoid"
    assert any("no_beef" in entry["restrictions"] for entry in beef["avoid"])

    rohu = _ask("rui mach?", synthetic_plan)["checks"][0]
    assert rohu["status"] == "not_eaten"

    lunch = synthetic_plan.result["nutrition"]["meal_plan"]["days"][0]["meals"]["lunch"]
    dish = next(line for line in lunch if line.get("recipe_id"))
    planned = _ask(f"can I eat {dish['name_en']}", synthetic_plan)
    assert planned["checks"][0]["status"] == "planned" and not planned["forward"]
    assert {"day": "saturday", "meal": "lunch"} in planned["checks"][0]["planned"][0]["when"]

    unknown = _ask("can I eat mangosteen", synthetic_plan)
    assert unknown["checks"][0]["status"] == "not_in_plan" and unknown["forward"]


def test_a_recipe_is_given_for_a_dish_in_the_plan_only(synthetic_plan):
    lunch = _ask("how do I cook today's lunch", synthetic_plan)
    assert lunch["recipes"] and all(card["steps"] for card in lunch["recipes"])
    assert all("notes" not in card for card in lunch["recipes"])  # the dataset's notes are the physician's
    unplanned = _ask("how to make beef curry with potato", synthetic_plan)
    assert unplanned["recipes"] == [] and unplanned["checks"][0]["status"] == "avoid"


def test_without_an_approved_plan_nothing_is_read_from_one():
    for asked in ("what do I eat today", "can I eat beef", "what exercise today", "why"):
        assert _ask(asked, None)["kind"] == "no_plan", asked
    assert _ask("I fainted", None)["kind"] == "red_flag"
    assert _ask("I fainted", None)["emergency_number"] == "999"


def test_the_deterministic_package_imports_no_llm_code():
    from tests.test_llm_isolation import SRC
    assert scan_for_llm_imports(SRC, packages=("chat",)) == []


# --- through the API -----------------------------------------------------------

PATIENT = {
    "name": "Rahim Uddin", "email": "rahim@example.com", "password": "secret-pass-2",
    "role": "patient", "profile": {"sex": "male", "birth_year": 1980, "height_cm": 168},
}


@pytest.fixture()
def patient(client):
    """A patient with a login and a doctor; returns (headers, patient_id)."""
    reg = client.post("/auth/register", json=PATIENT, headers=NO_AUTH).json()
    token = client.post("/auth/login", json={"email": PATIENT["email"], "password": PATIENT["password"]},
                        headers=NO_AUTH).json()["token"]
    client.post(f"/patients/{reg['patient_id']}/claim")
    return {"Authorization": f"Bearer {token}"}, reg["patient_id"]


def _visit(client, patient_id, glucose=130):
    return client.post(f"/patients/{patient_id}/visits", json={
        "weight_kg": 72, "biomarkers": {"fasting_glucose": glucose, "hemoglobin": 13.5}}).json()


def _names_in(reply: dict) -> set[str]:
    return {line["name_en"] for lines in reply["meals"].values() for line in lines}


def test_the_assistant_reads_only_an_approved_plan(client, patient, monkeypatch):
    headers, patient_id = patient
    monkeypatch.setattr(daily_tasks, "clinic_today", lambda: SATURDAY)
    pending = _visit(client, patient_id)
    reply = client.post("/me/chat", json={"message": "what do I eat today"}, headers=headers).json()
    assert reply["kind"] == "no_plan" and reply["plan"] is None and reply["doctor_available"]

    client.approve(pending["id"])
    reply = client.post("/me/chat", json={"message": "what do I eat today"}, headers=headers).json()
    approved = client.get(f"/review/{pending['id']}").json()["assessment"]["result"]
    week = {line["name_en"] for day in approved["nutrition"]["meal_plan"]["days"]
            for lines in day["meals"].values() for line in lines}
    assert reply["kind"] == "meals" and reply["plan"]["visit_id"] == pending["visit_id"]
    assert _names_in(reply) and _names_in(reply) <= week

    # a newer visit waiting for review changes nothing the patient is told
    _visit(client, patient_id, glucose=210)
    again = client.post("/me/chat", json={"message": "what do I eat today"}, headers=headers).json()
    assert again["plan"]["visit_id"] == pending["visit_id"] and _names_in(again) == _names_in(reply)


def test_the_physicians_edited_plan_is_the_one_answered_from(client, patient, monkeypatch):
    headers, patient_id = patient
    monkeypatch.setattr(daily_tasks, "clinic_today", lambda: SATURDAY)
    assessment = _visit(client, patient_id)
    result = client.get(f"/review/{assessment['id']}").json()["assessment"]["result"]
    edited = json.loads(json.dumps(result))
    edited["nutrition"]["meal_plan"]["days"][0]["meals"]["dinner"] = [
        {"food_id": "F347", "name_en": "Banana, Sagar, ripe", "name_bn": "কলা", "qty_g": 130, "kcal": 124}]
    client.approve(assessment["id"], edited_result=edited)
    reply = client.post("/me/chat", json={"message": "what is for dinner today"}, headers=headers).json()
    assert [line["name_en"] for line in reply["meals"]["dinner"]] == ["Banana, Sagar, ripe"]


def test_only_a_patient_uses_the_assistant(client, patient):
    assert client.post("/me/chat", json={"message": "hello"}).status_code == 403  # the doctor
    headers, _ = patient
    assert client.post("/me/chat", json={"message": "   "}, headers=headers).status_code == 422
    assert client.post("/me/chat", json={"message": "x" * 501}, headers=headers).status_code == 422


@pytest.fixture()
def model_on(monkeypatch):
    """The language model configured, its reply set by each test."""
    monkeypatch.setattr(plan_chat, "llm_available", lambda: True)
    monkeypatch.setattr(plan_chat.settings, "chat_ai", True)
    plan_chat._asked.clear()
    calls = []

    def reply_with(**fields):
        def route(text):
            calls.append(text)
            base = {"intent": "unknown", "day": "none", "meal": "none", "topic": "none",
                    "mentions": [], "red_flag": False}
            return chat_router.RoutedQuestion.model_validate({**base, **fields})
        monkeypatch.setattr(plan_chat.chat_router, "route_question", route)

    reply_with()
    return reply_with, calls


def test_no_word_the_model_writes_reaches_the_patient(client, patient, model_on, monkeypatch):
    reply_with, _ = model_on
    headers, patient_id = patient
    client.approve(_visit(client, patient_id)["id"])
    canary = "CANARY-FROM-THE-MODEL"
    reply_with(intent="food_check", mentions=[
        {"english": canary, "as_written": canary},          # names nothing, and not the patient's words
        {"english": "hilsa", "as_written": f"{canary} 2"},  # found in the food table
        {"english": canary, "as_written": "dragonfruit"},   # names nothing, in the patient's own words
    ])
    reply = client.post("/me/chat", json={"message": "can I eat ilish or dragonfruit"}, headers=headers)
    text = reply.text
    assert reply.status_code == 200 and canary not in text
    data = reply.json()
    assert data["understood_by"] == "ai"
    assert [c["subject"]["name_en"] for c in data["checks"]] == ["Hilsa", "dragonfruit"]
    assert data["checks"][1]["status"] == "unknown" and data["forward"]


def test_the_rules_keep_the_last_word_on_safety(client, patient, model_on):
    reply_with, calls = model_on
    headers, patient_id = patient
    client.approve(_visit(client, patient_id)["id"])

    def ask(message):
        return client.post("/me/chat", json={"message": message}, headers=headers).json()

    reply_with(intent="meals")
    assert ask("I have chest pain, what is for lunch")["kind"] == "red_flag"
    assert calls == []  # an emergency the rules see is not sent anywhere
    assert ask("can I take insulin before lunch")["kind"] == "medicine"
    reply_with(intent="unknown", red_flag=True)
    assert ask("I feel very strange and shaky")["kind"] == "red_flag"


def test_the_rules_answer_when_the_model_cannot(client, patient, model_on, monkeypatch):
    headers, patient_id = patient
    client.approve(_visit(client, patient_id)["id"])

    def down(text):
        raise LLMUnavailableError("down")
    monkeypatch.setattr(plan_chat.chat_router, "route_question", down)
    reply = client.post("/me/chat", json={"message": "what do I eat today"}, headers=headers).json()
    assert reply["kind"] == "meals" and reply["understood_by"] == "keywords"

    monkeypatch.setattr(plan_chat, "llm_available", lambda: False)
    monkeypatch.setattr(plan_chat.chat_router, "route_question",
                        lambda text: pytest.fail("the model was asked without a key"))
    assert client.post("/me/chat", json={"message": "hello"}, headers=headers).json()["kind"] == "help"


def test_one_account_sends_a_limited_number_of_questions_to_the_model(model_on):
    allowed = [plan_chat.ai_allowed(99) for _ in range(plan_chat.AI_QUESTIONS_PER_HOUR + 1)]
    assert allowed[:-1] == [True] * plan_chat.AI_QUESTIONS_PER_HOUR and allowed[-1] is False
    assert plan_chat.ai_allowed(100)  # another account is counted on its own


def test_the_router_rejects_labels_outside_the_lists():
    with pytest.raises(ValueError):
        chat_router.RoutedQuestion.model_validate({
            "intent": "prescribe", "day": "none", "meal": "none", "topic": "none",
            "mentions": [], "red_flag": False})
    routed = chat_router.RoutedQuestion.model_validate({
        "intent": "food_check", "day": "none", "meal": "none", "topic": "none",
        "mentions": [{"english": "x" * 200, "as_written": "y"}] * 5, "red_flag": False})
    assert len(routed.mentions) == 3 and len(routed.mentions[0].english) == 80
    assert Intent("help").understood_by == "keywords"
