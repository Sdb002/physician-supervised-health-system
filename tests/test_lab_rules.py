"""Engine 0.15.0: the rules that came with the new laboratory values and the
patient record's new sections, through the real engine and the API.

- kidney function: eGFR (or creatinine through CKD-EPI 2021) makes kidney
  disease at G3a-G5 (KDIGO 2024); a high potassium with kidney disease takes
  potassium-rich vegetables, fruit and pulses out of the plan (KDIGO Practice
  Point 3.11.5.2, NKF), and every other combination is a caution;
- lipids: a high LDL or total cholesterol makes high cholesterol (ATP III);
- the week's meat and egg stay within HIES 2022's national grams;
- the ACSM 2015 pre-exercise screening and the IDF-DAR 2021 Ramadan score,
  for the reviewing physician only;
- rebuilding an approved plan on the current engine: the patient keeps the
  approved one until the new one is approved.
"""

import pytest

from src.api.report_template import for_patient
from src.api.services import ENGINE_VERSION, build_assessment
from src.clinical.kidney import ckd_epi_2021, with_estimated_egfr
from src.clinical.ramadan import ramadan_assessment
from src.db.models import Patient, Visit
from src.diet.food_db import food_index, load_foods
from src.diet.meal_plan import capped_grams, household_caps
from src.diet.recipe import load_recipes
from src.lifestyle.screening import screen


def _assess(visit_labs: dict | None = None, weight_kg: float = 68, **patient) -> dict:
    fields = dict(name="Lab Patient", sex="male", birth_year=1966, height_cm=165)
    fields.update(patient)
    return build_assessment(Patient(**fields), Visit(weight_kg=weight_kg,
                                                     biomarkers=visit_labs or {}))


def _planned_recipes(result: dict) -> list[str]:
    return [item["recipe_id"] for day in result["nutrition"]["meal_plan"]["days"]
            for items in day["meals"].values() for item in items if item.get("recipe_id")]


# --- kidney function ----------------------------------------------------------

def test_ckd_epi_2021_matches_the_published_equation():
    # 142 x (1.0/0.9)^-1.200 x 0.9938^50, a 50-year-old man with creatinine 1.0
    assert ckd_epi_2021(1.0, 50, "male") == 91.7
    # below K the alpha exponent applies; women x 1.012
    assert ckd_epi_2021(0.7, 50, "female") == 105.3
    assert ckd_epi_2021(2.0, 60, "male") == 37.5
    labs, source = with_estimated_egfr({"creatinine": 2.0}, 60, "male")
    assert (labs["egfr"], source) == (37.5, "ckd_epi_2021")
    # the laboratory's eGFR is used as it is
    labs, source = with_estimated_egfr({"creatinine": 2.0, "egfr": 41}, 60, "male")
    assert (labs["egfr"], source) == (41, "reported")
    assert with_estimated_egfr({}, 60, "male") == ({}, None)


def test_a_low_egfr_makes_kidney_disease_and_says_one_value_is_not_chronic():
    result = _assess({"creatinine": 2.0})
    assert result["egfr"] == {"value": 37.5, "source": "ckd_epi_2021"}
    assert "chronic_kidney_disease" in result["conditions"]
    assert any("estimated from the creatinine" in c and "Practice Point 1.1.3.2" in c
               for c in result["cautions"])
    # protein against KDIGO's 0.8 g/kg a day, and no potassium value recorded
    assert any("g per kg" in c and "3.3.1.1" in c for c in result["cautions"])
    assert any("No serum potassium is recorded" in c for c in result["cautions"])
    # without a high potassium the potassium-rich produce stays (KDIGO 3.11.5)
    assert "high_potassium" not in result["exclusions"]["food_tags"]


def test_high_potassium_with_kidney_disease_takes_potassium_rich_produce_out():
    result = _assess({"egfr": 38, "potassium": 5.6, "systolic_bp": 150, "diastolic_bp": 92})
    assert {"chronic_kidney_disease", "hyperkalemia"} <= set(result["conditions"])
    assert "high_potassium" in result["exclusions"]["food_tags"]
    assert "potassium_mg" not in result["nutrition"]["emphasize"]
    recipes = {r.recipe_id: r for r in load_recipes(food_index(load_foods()))}
    assert not any("high_potassium" in recipes[r].tags for r in _planned_recipes(result))
    assert not any("high_potassium" in f["tags"] for f in result["nutrition"]["top_foods"])
    assert any("renal dietitian" in c for c in result["cautions"])


def test_high_potassium_alone_stops_the_emphasis_but_excludes_nothing():
    result = _assess({"potassium": 5.6, "systolic_bp": 150, "diastolic_bp": 92})
    assert "hyperkalemia" in result["conditions"]
    assert "high_potassium" not in result["exclusions"]["food_tags"]
    assert "potassium_mg" not in result["nutrition"]["emphasize"]
    assert any("check kidney function" in c for c in result["cautions"])


def test_a_recorded_history_of_high_potassium_applies_with_recorded_kidney_disease():
    result = _assess({}, conditions=["chronic_kidney_disease", "hyperkalemia"])
    assert "high_potassium" in result["exclusions"]["food_tags"]
    assert any("High blood potassium is recorded" in c for c in result["cautions"])


# --- lipids and HbA1c ---------------------------------------------------------

def test_a_high_ldl_makes_the_high_cholesterol_plan():
    result = _assess({"ldl_cholesterol": 175})
    assert "high_cholesterol" in result["conditions"]
    assert "solid_fat" in result["exclusions"]["food_tags"]
    assert "fiber_g" in result["nutrition"]["emphasize"]


def test_a_borderline_ldl_is_a_caution_not_a_condition():
    result = _assess({"ldl_cholesterol": 140})
    assert "high_cholesterol" not in result["conditions"]
    assert any("ATP III sets the LDL goal" in c for c in result["cautions"])
    # with diabetes ATP III's goal is below 100
    diabetic = _assess({"ldl_cholesterol": 115, "hba1c": 7.4})
    assert "diabetes" in diabetic["conditions"]
    assert any("this patient has diabetes" in c for c in diabetic["cautions"])


def test_very_high_triglycerides_say_the_plan_is_not_very_low_fat():
    result = _assess({"triglycerides": 620})
    assert any("under 15%" in c for c in result["cautions"])


# --- the week's meat and egg --------------------------------------------------

def test_the_week_holds_meat_and_egg_to_the_household_survey():
    caps = household_caps()
    assert caps == {"meat": 280.35, "egg": 89.11}  # 7 x HIES 2022 Table 5.2
    foods = load_foods()
    recipes = {r.recipe_id: r for r in load_recipes(food_index(foods))}
    for labs, patient in (({"hemoglobin": 9.5}, {"sex": "female", "birth_year": 1995}),
                          ({}, {}), ({"fasting_glucose": 140}, {"birth_year": 1950})):
        result = _assess(labs, **patient)
        plan = result["nutrition"]["meal_plan"]
        report = plan["household_caps"]
        assert report["meat_g"]["planned"] <= report["meat_g"]["cap"]
        assert report["egg_g"]["planned"] <= report["egg_g"]["cap"]
        # the report is what the plan holds
        planned = {"meat": 0.0, "egg": 0.0}
        for day in plan["days"]:
            for items in day["meals"].values():
                for item in items:
                    if item.get("recipe_id"):
                        grams = capped_grams(recipes[item["recipe_id"]], food_index(foods))
                        for kind in planned:
                            planned[kind] += grams[kind] * item["servings"]
        assert planned["meat"] == pytest.approx(report["meat_g"]["planned"], abs=0.2)
        assert planned["egg"] == pytest.approx(report["egg_g"]["planned"], abs=0.2)


def test_a_vegetarian_is_not_held_to_the_egg_figure():
    result = _assess({}, dietary_restrictions=["vegetarian"])
    assert "egg_g" not in result["nutrition"]["meal_plan"]["household_caps"]


# --- pre-exercise screening (ACSM 2015) ---------------------------------------

@pytest.mark.parametrize("record,diabetes,clearance,light", [
    (None, False, None, False),
    ({"exercises_regularly": False, "symptoms": []}, False, "not_needed", False),
    ({"exercises_regularly": True, "symptoms": []}, False, "not_needed", False),
    ({"exercises_regularly": False, "symptoms": []}, True, "before_any", True),
    ({"exercises_regularly": True, "symptoms": []}, True, "before_vigorous", False),
    ({"exercises_regularly": True, "symptoms": ["chest_pain"]}, False, "before_any", True),
    ({"exercises_regularly": None, "cardiovascular_disease": True}, False, "before_any", True),
])
def test_the_acsm_algorithm(record, diabetes, clearance, light):
    outcome = screen(record, has_diabetes=diabetes, has_kidney_disease=False)
    assert (outcome["clearance"], outcome["start_light"]) == (clearance, light)


def test_screening_starts_the_plan_light_and_is_for_staff_only():
    record = {"exercises_regularly": False, "cardiovascular_disease": False, "symptoms": []}
    result = _assess({"hba1c": 7.0}, fitness_level="advanced", exercise_screening=record)
    assert result["exercise_screening"]["clearance"] == "before_any"
    assert result["exercise_plan"]["intensity"]["level"] == "light"
    assert any("ACSM 2015 pre-exercise screening" in c for c in result["cautions"])
    unscreened = _assess({}, fitness_level="advanced")
    assert any("pre-exercise screening is not recorded" in c for c in unscreened["cautions"])
    assert "exercise_screening" not in for_patient(result)


# --- Ramadan (IDF-DAR 2021) ---------------------------------------------------

_ANSWERS = {"fasting": True, "diabetes_type": "type2", "duration": "under_10",
            "hypoglycaemia": "none", "treatment": "other", "smbg": "as_indicated",
            "acute_complications": "none", "macrovascular": "none", "frailty": "none",
            "physical_labour": "none", "previous_ramadan": "not_negative",
            "fasting_hours": "under_16"}


def test_the_idf_dar_score_adds_the_table_up():
    low = ramadan_assessment(_ANSWERS, labs={"hba1c": 7.0, "egfr": 80}, pregnant=False)
    assert (low["score"], low["category"], low["complete"]) == (0.0, "low", True)
    # HbA1c above 9% (2) + eGFR 30-45 (4) = 6: moderate; + glibenclamide (1) = 7: high
    moderate = ramadan_assessment(_ANSWERS, labs={"hba1c": 9.4, "egfr": 40}, pregnant=False)
    assert (moderate["score"], moderate["category"]) == (6.0, "moderate")
    high = ramadan_assessment({**_ANSWERS, "treatment": "glibenclamide"},
                              labs={"hba1c": 9.4, "egfr": 40}, pregnant=False)
    assert (high["score"], high["category"]) == (7.0, "high")
    assert "should not fast" in high["advice_en"]
    # eGFR 60 is in Table 2's "45-60" row; HbA1c 9.0 in "7.5-9%"
    edge = ramadan_assessment(_ANSWERS, labs={"hba1c": 9.0, "egfr": 60}, pregnant=False)
    assert edge["score"] == 3.0
    # not fasting: nothing to score
    assert ramadan_assessment({"fasting": False}, labs={}, pregnant=False) is None


def test_an_incomplete_score_is_a_lower_bound():
    partial = ramadan_assessment({"fasting": True, "treatment": "basal_insulin"},
                                 labs={"hba1c": 8.0}, pregnant=False)
    assert partial["score"] == 2.5 and not partial["complete"]
    assert "renal" in partial["missing"] and "hypoglycaemia" in partial["missing"]
    assert partial["possible_max"] > 6


def test_the_ramadan_score_is_for_diabetes_and_for_staff_only():
    result = _assess({"hba1c": 8.0, "egfr": 50}, ramadan=_ANSWERS)
    assert result["ramadan"]["score"] == 3.0  # HbA1c 7.5-9% (1) + eGFR 45-60 (2)
    assert any("IDF-DAR 2021 risk score 3: low risk" in c for c in result["cautions"])
    assert "ramadan" not in for_patient(result)
    # without diabetes the score is not made
    assert "ramadan" not in _assess({}, ramadan=_ANSWERS)


def test_the_api_takes_the_new_record_sections_and_rejects_unknown_answers(client):
    patient = {"name": "Record Patient", "sex": "female", "birth_year": 1975, "height_cm": 152,
               "conditions": ["diabetes"],
               "exercise_screening": {"exercises_regularly": False, "symptoms": ["ankle_oedema"]},
               "ramadan": {"fasting": True, "treatment": "basal_insulin"}}
    created = client.post("/patients", json=patient)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["exercise_screening"]["symptoms"] == ["ankle_oedema"]
    assert body["ramadan"]["treatment"] == "basal_insulin"
    bad = client.patch(f"/patients/{body['id']}", json={"ramadan": {"fasting": True,
                                                                    "treatment": "magic"}})
    assert bad.status_code == 422
    bad = client.patch(f"/patients/{body['id']}",
                       json={"exercise_screening": {"symptoms": ["headache"]}})
    assert bad.status_code == 422
    visit = client.post(f"/patients/{body['id']}/visits",
                        json={"weight_kg": 60, "biomarkers": {"hba1c": 8.2, "potassium": 4.4,
                                                              "creatinine": 0.8}})
    assert visit.status_code == 201, visit.text
    result = visit.json()["result"]
    assert result["ramadan"]["score"] == 2.5  # basal insulin 1.5 + HbA1c 7.5-9% 1
    assert result["exercise_screening"]["clearance"] == "before_any"
    assert result["egfr"]["source"] == "ckd_epi_2021"


# --- re-issuing an approved plan ----------------------------------------------

def _set_engine_version(client, assessment_id: int, version: str) -> None:
    from src.api.deps import get_db
    from src.db.models import Assessment

    session = next(client.app.dependency_overrides[get_db]())
    try:
        session.get(Assessment, assessment_id).engine_version = version
        session.commit()
    finally:
        session.close()


def test_rebuilding_an_approved_plan_keeps_the_old_report_until_the_new_one_is_approved(client):
    patient_id = client.post("/patients", json={"name": "Old Plan", "sex": "male",
                                                "birth_year": 1970, "height_cm": 168}).json()["id"]
    old = client.post(f"/patients/{patient_id}/visits",
                      json={"weight_kg": 72, "biomarkers": {"fasting_glucose": 135}}).json()
    # a plan that is still pending is rebuilt with the record, not re-issued
    pending = client.post(f"/patients/{patient_id}/visits/{old['visit_id']}/reissue")
    assert pending.status_code == 409
    assert client.approve(old["id"]).status_code == 201
    current = client.post(f"/patients/{patient_id}/visits/{old['visit_id']}/reissue")
    assert current.status_code == 409 and ENGINE_VERSION in current.json()["detail"]

    listed = {v["id"]: v for v in client.get(f"/patients/{patient_id}/visits").json()}
    assert not listed[old["visit_id"]]["can_reissue"]  # made by the current engine
    _set_engine_version(client, old["id"], "0.14.0")
    listed = {v["id"]: v for v in client.get(f"/patients/{patient_id}/visits").json()}
    assert listed[old["visit_id"]]["can_reissue"]
    assert listed[old["visit_id"]]["engine_version"] == "0.14.0"
    report_before = client.get(f"/report/{old['visit_id']}").json()["text"]
    rebuilt = client.post(f"/patients/{patient_id}/visits/{old['visit_id']}/reissue")
    assert rebuilt.status_code == 201, rebuilt.text
    new = rebuilt.json()
    assert (new["status"], new["engine_version"]) == ("pending", ENGINE_VERSION)
    assert new["visit_id"] != old["visit_id"]
    visits = {v["id"]: v for v in client.get(f"/patients/{patient_id}/visits").json()}
    assert visits[new["visit_id"]]["reissue_of_visit_id"] == old["visit_id"]
    assert visits[new["visit_id"]]["biomarkers"] == {"fasting_glucose": 135}
    # one rebuild at a time
    again = client.post(f"/patients/{patient_id}/visits/{old['visit_id']}/reissue")
    assert again.status_code == 409
    assert not visits[old["visit_id"]]["can_reissue"]
    assert client.get("/health").json()["engine_version"] == ENGINE_VERSION

    # the new plan is behind the gate; the approved one is unchanged
    assert client.get(f"/report/{new['visit_id']}").status_code == 403
    assert client.get(f"/report/{old['visit_id']}").json()["text"] == report_before
    assert client.approve(new["id"]).status_code == 201
    assert client.get(f"/report/{new['visit_id']}").status_code == 200

    audit = client.get("/admin/audit", headers=client.admin_headers).json()
    assert any(row["action"] == "visit.reissue" and row["detail"]["from_engine"] == "0.14.0"
               for row in audit)


def test_the_dashboard_forms_offer_every_screening_and_ramadan_answer():
    """dashboard/lib/patient-options.ts lists these by hand: a key added to
    the reference files must be added there too (and nothing else offered)."""
    import re

    from src.clinical.ramadan import answer_keys
    from src.core.config import PROJECT_ROOT
    from src.lifestyle.screening import symptom_keys

    options = (PROJECT_ROOT / "dashboard" / "lib" / "patient-options.ts").read_text(encoding="utf-8")
    symptoms = options[options.index("SYMPTOM_OPTIONS"):options.index("RAMADAN_QUESTIONS")]
    assert re.findall(r'key: "(\w+)"', symptoms) == symptom_keys()
    questions = options[options.index("RAMADAN_QUESTIONS"):options.index("RAMADAN_PREGNANCY_ANSWERS")]
    blocks = re.split(r'\n  \{\n    key: ', questions)[1:]
    offered = {}
    for block in blocks:
        element = re.match(r'"(\w+)"', block).group(1)
        offered[element] = re.findall(r'\{ key: "(\w+)"', block)
    assert offered == answer_keys()
