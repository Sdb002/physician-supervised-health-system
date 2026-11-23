"""Fasting in Ramadan with diabetes: the IDF-DAR 2021 risk score.

The elements, their scores and the risk levels are in
data/reference/ramadan_risk.yaml (IDF-DAR Practical Guidelines 2021, Table 2
and Figure 1); this module only adds up the answers. HbA1c and eGFR come from
the visit, pregnancy from the patient record, everything else from the
answers the physician records on the patient (Patient.ramadan). An element
with no answer counts 0 and is listed as missing, so the score is then the
lowest the patient could have and the category is "at least" that one.

Nothing here changes the plan: the score and the guideline's advice are for
the reviewing physician (src/api/services.py puts them in the cautions).
"""

from functools import lru_cache

from src.core.config import REFERENCE_DIR, load_yaml


@lru_cache(maxsize=1)
def _table() -> dict:
    return load_yaml(REFERENCE_DIR / "ramadan_risk.yaml")


def elements() -> dict:
    """Element key -> {label, answers: {key: {label, score, ...}}, from_lab?}."""
    return _table()["elements"]


def answer_keys() -> dict[str, list[str]]:
    """The answers a patient record may hold, per element it is asked for
    (the lab-read elements are not asked)."""
    return {key: list(spec["answers"]) for key, spec in elements().items()
            if not spec.get("from_lab") and key != "pregnancy"}


def _in_range(spec: dict, value: float) -> bool:
    lo, hi = spec.get("min"), spec.get("max")
    if lo is not None and (value < lo or (spec.get("min_exclusive") and value == lo)):
        return False
    if hi is not None and (value > hi or (spec.get("max_exclusive") and value == hi)):
        return False
    return True


def _lab_answer(element: dict, value: float | None) -> str | None:
    if value is None:
        return None
    return next((key for key, spec in element["answers"].items() if _in_range(spec, value)), None)


def category_for(score: float) -> dict:
    """The Figure 1 risk level a total falls in (low 0-3, moderate 3.5-6,
    high above 6), with its advice."""
    for category in _table()["categories"]:
        if "max" not in category or score <= category["max"]:
            return category
    raise ValueError(score)


def ramadan_assessment(answers: dict | None, *, labs: dict, pregnant: bool) -> dict | None:
    """The patient's IDF-DAR score, or None when they are not recorded as
    planning to fast. `answers` is the patient record's Ramadan section
    ({"fasting": True, "diabetes_type": "type2", ...}); `labs` the visit's
    values (HbA1c in %, eGFR). Call it only for a patient with diabetes: the
    score is written for them."""
    if not answers or not answers.get("fasting"):
        return None
    lab_values = {"hba1c": labs.get("hba1c"), "egfr": labs.get("egfr")}
    rows, missing = [], []
    score = 0.0
    possible_max = 0.0
    for key, element in elements().items():
        if element.get("from_lab"):
            answer = _lab_answer(element, lab_values[element["from_lab"]])
            source = "visit"
        elif key == "pregnancy":
            source = "patient record"
            answer = "not_pregnant" if not pregnant else answers.get("pregnancy")
            if answer not in ("within_targets", "not_within_targets"):
                answer = None if pregnant else answer
        else:
            answer = answers.get(key)
            source = "answered"
        scores = [spec["score"] for spec in element["answers"].values()]
        if answer not in element["answers"]:
            missing.append(key)
            possible_max += max(scores)
            rows.append({"element": key, "label": element["label"], "answer": None,
                         "score": None, "source": source})
            continue
        value = float(element["answers"][answer]["score"])
        score += value
        possible_max += value
        rows.append({"element": key, "label": element["label"], "answer": answer,
                     "answer_label": element["answers"][answer]["label"], "score": value,
                     "source": source})
    category = category_for(score)
    result = {
        "score": score,
        "complete": not missing,
        "possible_max": possible_max,
        "category": category["key"],
        "advice_en": category["advice_en"].strip(),
        "elements": rows,
        "missing": missing,
        "source": _table()["source"].strip(),
    }
    if pregnant:
        result["pregnancy_note"] = _table()["pregnancy_note"].strip()
    return result
