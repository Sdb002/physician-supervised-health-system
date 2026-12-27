"""A day's cooking salt in teaspoons, as a patient is told it.

The planner sets each day's cooking salt in grams, the most the day can take
and stay under its sodium limit (src.diet.meal_plan.ration_salt). Few homes
weigh salt, so what the patient reads is a teaspoon measure, rounded DOWN to
one a cook can fill: the spoon never holds more salt than the plan allows.
The plan and the physician's figures stay in grams and milligrams.

dashboard/lib/salt-spoons.ts is the same rule for the app's pages;
tests/fixtures/salt_spoons.json holds the two to the same words.
"""

import math
from functools import lru_cache

from src.core.config import REFERENCE_DIR, load_yaml

# parts of a teaspoon, largest first: the ones the recipes measure salt in,
# and a quarter
_PARTS = ((3 / 4, "¾"), (2 / 3, "⅔"), (1 / 2, "½"), (1 / 3, "⅓"), (1 / 4, "¼"))
_EPSILON = 1e-9

_WORDS = {
    "en": {"none": "none", "under": "less than ¼ teaspoon"},
    "bn": {"none": "একটুও নয়", "under": "¼ চা চামচের কম"},
}
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


@lru_cache(maxsize=1)
def grams_per_teaspoon() -> float:
    """Grams of salt in a level teaspoon (cited in the reference file)."""
    return load_yaml(REFERENCE_DIR / "household_measures.yaml")["salt"]["grams_per_teaspoon"]


def teaspoons(grams: float, lang: str = "en") -> str:
    """The largest teaspoon measure holding no more than `grams` of salt:
    4.2 g is "⅔ teaspoon" (4 g), as ¾ (4.5 g) would be too much."""
    words = _WORDS.get(lang, _WORDS["en"])
    if grams <= 0:
        return words["none"]
    spoons = grams / grams_per_teaspoon()
    whole = math.floor(spoons + _EPSILON)
    part, sign = next(((size, sign) for size, sign in _PARTS
                       if spoons - whole >= size - _EPSILON), (0, ""))
    if not whole and not sign:
        return words["under"]
    amount = f"{whole or ''}{sign}"
    if lang == "bn":
        return f"{amount.translate(_BN_DIGITS)} চা চামচ"
    return f"{amount} teaspoon{'s' if whole + part > 1 else ''}"


def cut_percent(day: dict) -> int:
    """How much less cooking salt a day takes than its recipes list, in
    percent; 0 when it is cooked as written. The amounts themselves can round
    to the same spoon. Mirrors saltCutPercent (dashboard/lib/clinical-terms.ts)."""
    salt_g, recipe_g = day.get("salt_g"), day.get("recipe_salt_g")
    if salt_g is None or not recipe_g or salt_g >= recipe_g:
        return 0
    return math.floor((1 - salt_g / recipe_g) * 100 + 0.5)
