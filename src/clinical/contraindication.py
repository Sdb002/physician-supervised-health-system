"""Hard safety gate: conditions, dietary restrictions and injuries → excluded
tags → filtered items.

Clinical rules live in data/reference/contraindications.yaml (cited per
condition; the injured body regions, since engine 0.16.0, under `injuries`);
what a patient does not eat for faith, choice or allergy lives in
data/reference/dietary_restrictions.yaml. This gate runs before any ranking or
planning, and its exclusions can never be overridden downstream — an item
carrying an excluded tag simply does not exist for the rest of the pipeline.
"""

from dataclasses import dataclass
from functools import lru_cache

from src.core.config import REFERENCE_DIR, load_yaml


@dataclass(frozen=True)
class ExclusionSet:
    food_tags: frozenset[str]
    exercise_tags: frozenset[str]
    applied_conditions: tuple[str, ...]
    applied_restrictions: tuple[str, ...] = ()
    applied_populations: tuple[str, ...] = ()
    applied_injuries: tuple[str, ...] = ()


@lru_cache(maxsize=1)
def _rules() -> dict:
    return load_yaml(REFERENCE_DIR / "contraindications.yaml")["conditions"]


@lru_cache(maxsize=1)
def _populations() -> dict:
    return load_yaml(REFERENCE_DIR / "contraindications.yaml").get("populations") or {}


def patient_populations(age: int | None, sex: str | None, *, pregnant: bool = False,
                        trimester: int | None = None) -> list[str]:
    """The population rules (contraindications.yaml `populations`) a patient
    falls under: older_adult from its min_age, their sex, and a pregnancy
    rule unless the trimester recorded is one it excepts (no trimester
    recorded excepts nothing)."""
    applied = []
    for key, rule in _populations().items():
        if "min_age" in rule:
            if age is not None and age >= rule["min_age"]:
                applied.append(key)
        elif rule.get("pregnant"):
            if pregnant and trimester not in (rule.get("except_trimesters") or ()):
                applied.append(key)
        elif key == sex:
            applied.append(key)
    return applied


@lru_cache(maxsize=1)
def _injuries() -> dict:
    return load_yaml(REFERENCE_DIR / "contraindications.yaml").get("injuries") or {}


def known_injuries() -> list[str]:
    """The body regions an injury can be recorded at (contraindications.yaml
    `injuries`), in the dataset's order: neck to foot."""
    return list(_injuries().keys())


def injury_label(region: str, lang: str = "en") -> str:
    rule = _injuries().get(region) or {}
    return rule.get(f"display_{lang}") or rule.get("display_en") or region


@lru_cache(maxsize=1)
def _restrictions() -> dict:
    return load_yaml(REFERENCE_DIR / "dietary_restrictions.yaml")["restrictions"]


def known_conditions() -> list[str]:
    return list(_rules().keys())


def condition_food_tags(condition: str, conditions=None) -> tuple[str, ...]:
    """The food tags one condition excludes on its own (empty for a
    condition with no food rule, or an unknown key) - what the gate leaves
    out because of that condition, for telling the patient what to avoid.
    Given the patient's `conditions`, empty too when its `requires` are not
    met, as the gate then leaves nothing out for it."""
    if conditions is not None and not rule_applies(condition, conditions):
        return ()
    rule = _rules().get(condition) or {}
    return tuple(rule.get("exclude_food_tags") or ())


def known_restrictions() -> list[str]:
    return list(_restrictions().keys())


def restriction_food_tags(restriction: str) -> tuple[str, ...]:
    """The food tags one dietary restriction excludes (empty for an unknown
    key): what the gate leaves out because of it, for telling the patient
    why a food is not in their plan."""
    rule = _restrictions().get(restriction) or {}
    return tuple(rule.get("exclude_food_tags") or ())


def rule_applies(condition: str, conditions) -> bool:
    """Whether a condition's rule applies to a patient with these
    conditions: a known key, with every condition its `requires` lists
    (hyperkalemia's food rule is for kidney disease)."""
    rule = _rules().get(condition)
    return rule is not None and set(rule.get("requires") or ()) <= set(conditions)


def excluded_tags(conditions: list[str],
                  restrictions: list[str] | tuple[str, ...] = (), *,
                  age: int | None = None, sex: str | None = None,
                  pregnant: bool = False, trimester: int | None = None,
                  injuries: list[str] | tuple[str, ...] = ()) -> ExclusionSet:
    """Union of exclusions for every recognized condition and dietary
    restriction, and for who the patient is when given: exercises not for
    adults 65 and over, written for the other sex, or done lying on the back
    after the first trimester, and those the exercise dataset rates "avoid"
    with an injury at a body region the patient has one at. Unknown keys are
    ignored (they carry no rules, so nothing can be excluded), and so is a
    condition whose `requires` the patient does not meet."""
    food: set[str] = set()
    exercise: set[str] = set()
    applied: list[str] = []
    for cond in conditions:
        if not rule_applies(cond, conditions):
            continue
        rule = _rules()[cond]
        food.update(rule.get("exclude_food_tags") or [])
        exercise.update(rule.get("exclude_exercise_tags") or [])
        applied.append(cond)
    kept: list[str] = []
    for restriction in restrictions:
        rule = _restrictions().get(restriction)
        if rule is None:
            continue
        food.update(rule.get("exclude_food_tags") or [])
        kept.append(restriction)
    populations = patient_populations(age, sex, pregnant=pregnant, trimester=trimester)
    for population in populations:
        exercise.update(_populations()[population].get("exclude_exercise_tags") or [])
    injured: list[str] = []
    for region in injuries:
        rule = _injuries().get(region)
        if rule is None or region in injured:
            continue
        exercise.update(rule.get("exclude_exercise_tags") or [])
        injured.append(region)
    return ExclusionSet(frozenset(food), frozenset(exercise), tuple(applied), tuple(kept),
                        tuple(populations), tuple(injured))


def is_allowed(item_tags: list[str] | set[str], excluded: frozenset[str]) -> bool:
    return not (set(item_tags) & excluded)


def filter_items(items: list, excluded: frozenset[str]) -> list:
    """Keep items whose .tags do not intersect the excluded set. Works for any
    object exposing a `tags` attribute (Food, Recipe, Exercise)."""
    return [item for item in items if is_allowed(item.tags, excluded)]
