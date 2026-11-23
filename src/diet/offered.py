"""The foods the engine offers by themselves, before a patient's own
exclusions.

One definition, used by the assessment (src.api.services) and by the food
recommender's training script for the items a model is judged on, so that a
model is scored on the list the app ranks. The two drifted once: engine
0.14.0 stopped offering imported and non-survey fruit in the assessment,
while the training script went on judging the model over every fresh fruit.

A food is offered when it is a Bangladeshi food eaten in portions
(src.diet.food_db), households cook with it in portion-sized amounts or it
is whole fresh fruit (src.diet.habits), it is not a fruit that households do
not buy or that is imported (src.diet.household_fruit), and a usual portion
is not over the vitamin A upper limit (liver, src.diet.meal_plan).
"""

from src.diet.food_db import Food, eaten_in_portions, recommendable_foods
from src.diet.habits import FoodHabit, habitual_foods, typical_portion_g
from src.diet.household_fruit import household_foods
from src.diet.meal_plan import MAX_VIT_A_UG_PER_SERVING


def offered_foods(foods: list[Food], habits: dict[str, FoodHabit]) -> list[Food]:
    """The foods of `foods` the engine may suggest by themselves, in the
    order given. `habits` comes from every dish (src.diet.habits.food_habits),
    gated or not."""
    return [
        f for f in household_foods(
            habitual_foods(eaten_in_portions(recommendable_foods(foods)), habits))
        if f.nutrients["vit_a_ug"] * typical_portion_g(f, habits) / 100.0
        <= MAX_VIT_A_UG_PER_SERVING
    ]
