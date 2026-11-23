"""Pre-exercise screening: the 2015 ACSM preparticipation algorithm.

The algorithm, its disease and symptom lists and the recommendation of each
branch are in data/reference/exercise_screening.yaml (cited there). This
module only walks it, from three things:

- whether the patient exercises regularly now (recorded on the patient);
- known cardiovascular, metabolic or renal disease: cardiovascular disease as
  recorded on the patient, diabetes (recorded, or a diabetes-range glucose or
  HbA1c at the visit; a pre-diabetes value is not diabetes) and kidney
  disease (recorded, or an eGFR below 60);
- signs or symptoms, as recorded on the patient.

Medical clearance is approval from a healthcare professional to exercise: the
reviewing physician approves the exercise plan. Where the algorithm asks for
it before exercise of any intensity, the plan starts light and the review
screen says why. Vigorous work is never planned automatically, so the
"before vigorous" branch changes nothing in the plan.
"""

from functools import lru_cache

from src.core.config import REFERENCE_DIR, load_yaml

CLEARANCE_LEVELS = ("not_needed", "before_vigorous", "before_any")


@lru_cache(maxsize=1)
def _reference() -> dict:
    return load_yaml(REFERENCE_DIR / "exercise_screening.yaml")


def symptom_keys() -> list[str]:
    return list(_reference()["symptoms"])


def symptom_label(key: str, lang: str = "en") -> str:
    spec = _reference()["symptoms"].get(key) or {}
    return (spec.get(lang) or spec.get("en") or key).strip()


def screen(record: dict | None, *, has_diabetes: bool, has_kidney_disease: bool) -> dict:
    """The patient's screening outcome. `record` is the patient's
    exercise_screening section ({"exercises_regularly": bool | None,
    "cardiovascular_disease": bool | None, "symptoms": [keys]}), or None when
    the screening has not been done. Returns the answers the algorithm used,
    the clearance level ("not_needed", "before_vigorous", "before_any", or
    None when not recorded), whether the plan starts light for it, and the
    recommendation quoted from the reference file."""
    reference = _reference()
    diseases = []
    record = record or {}
    if record.get("cardiovascular_disease"):
        diseases.append("cardiovascular")
    if has_diabetes:
        diseases.append("metabolic")
    if has_kidney_disease:
        diseases.append("renal")
    symptoms = [s for s in (record.get("symptoms") or []) if s in reference["symptoms"]]
    active = record.get("exercises_regularly")
    recorded = bool(record)

    assumed = []
    if recorded and active is None:
        # not answered: take the branch that asks for more (not exercising)
        assumed.append("exercises_regularly")
        active = False
    if symptoms:
        clearance, outcome = "before_any", "before_any_symptoms"
    elif not recorded:
        clearance, outcome = None, None
    elif diseases:
        clearance, outcome = (("before_vigorous", "before_vigorous_active_disease") if active
                              else ("before_any", "before_any_inactive_disease"))
    else:
        clearance = "not_needed"
        outcome = "not_needed_active" if active else "not_needed_inactive"

    return {
        "recorded": recorded,
        "exercises_regularly": record.get("exercises_regularly"),
        "known_disease": diseases,
        "symptoms": symptoms,
        "assumed": assumed,
        "clearance": clearance,
        "start_light": clearance == "before_any",
        "recommendation_en": reference["outcomes"][outcome].strip() if outcome else None,
        "source": reference["source"].strip(),
    }
