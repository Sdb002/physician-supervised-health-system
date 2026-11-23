"""Fruit a Bangladeshi household buys, and the fruit in season (engine 0.14.0).

Fruit is the one food the engine offers with no household dish behind it
(src.diet.habits keeps any whole fresh fruit), so until 0.14.0 every fresh
fruit in the food table could be the day's snack, and the week's variety
rule worked through them all: a plan made in November served breadfruit,
fig, monkey-jack, 200 g of emblic or elephant apple (sour fruits eaten as
pickle or chutney) and lychee, which is harvested in June and July.

Now a fruit is offered by itself only when the national household survey
names it and it is grown in the country rather than imported, and the
meal plan's fruit is also in season in the month of the visit. The lists
and their sources are in data/reference/household_fruits.yaml. The
physician's plan editor can still add any fruit the gate allows.
"""

from datetime import datetime, timedelta, timezone
from functools import lru_cache

from src.core.config import REFERENCE_DIR, load_yaml
from src.diet.food_db import Food

REFERENCE = REFERENCE_DIR / "household_fruits.yaml"

# Bangladesh Standard Time, UTC+6 all year (no daylight saving): the month
# a visit falls in is the month in Bangladesh.
BANGLADESH_TIME = timezone(timedelta(hours=6))


@lru_cache(maxsize=1)
def _entries() -> dict[str, dict]:
    """food-table name -> the survey item it is bought under."""
    entries = {}
    for item in load_yaml(REFERENCE)["fruits"]:
        for name in item.get("foods") or []:
            entries[name] = item
    return entries


def household_fruit(food: Food) -> bool:
    """A fruit the household survey names and that is grown in Bangladesh."""
    item = _entries().get(food.name_en)
    return item is not None and not item.get("imported", False)


def in_season(food: Food, month: int) -> bool:
    """Whether a household fruit is harvested in `month` (1-12): all year,
    or in one of the months the source gives. False for a fruit it gives
    no months for, and for any fruit that is not a household fruit."""
    if not household_fruit(food):
        return False
    item = _entries()[food.name_en]
    return bool(item.get("year_round")) or month in (item.get("months") or ())


def household_foods(foods: list[Food]) -> list[Food]:
    """`foods` without the fruit a household would not buy for itself:
    every food that is not fruit is kept."""
    return [f for f in foods if f.food_group != "fruit" or household_fruit(f)]


def fruits_in_season(fruits: list[Food], month: int | None) -> list[Food]:
    """The household fruits of `fruits` that are in season in `month`.
    With no month (a visit with no date) the season cannot be known, and
    every household fruit is kept."""
    if month is None:
        return [f for f in fruits if household_fruit(f)]
    return [f for f in fruits if in_season(f, month)]


def visit_month(when: datetime | None) -> int | None:
    """The month of a visit in Bangladesh. Stored times are UTC; one with no
    zone (as the database returns it) is read as UTC."""
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.astimezone(BANGLADESH_TIME).month
