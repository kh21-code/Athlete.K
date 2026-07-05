"""
meal_generator.py
------------------
Generates a full-day meal plan (Breakfast, Morning Snack, Lunch,
Afternoon Snack, Dinner) that matches a user's daily calorie and
protein targets as closely as possible, tailored to their goal
(Bulking / Cutting / Maintenance).

Public API:
    generate_meal_plan(tdee, protein_target, goal) -> plan dict
    print_meal_plan(plan)                          -> prints the plan

Internal building blocks (also reusable/testable on their own):
    calculate_daily_macro_targets()
    select_foods()
    calculate_meal_totals()
"""

from nutrition import load_food_database, compute_nutrients
from utils import clamp, round_to_nearest, format_serving

# Order in which meals are generated/displayed throughout the day.
MEAL_ORDER = ["Breakfast", "Morning Snack", "Lunch", "Afternoon Snack", "Dinner"]

# Typical share of total daily calories assigned to each meal.
MEAL_CALORIE_RATIO = {
    "Breakfast": 0.25,
    "Morning Snack": 0.10,
    "Lunch": 0.30,
    "Afternoon Snack": 0.10,
    "Dinner": 0.25,
}

# Goal codes match the existing app's prompt: 1=Bulking, 2=Cutting, 3=Maintenance.
GOAL_NAMES = {1: "Bulking", 2: "Cutting", 3: "Maintenance"}

# How the calories left over after protein are split between carbs and fat,
# tuned per goal (values are fractions of the *remaining* calories).
GOAL_CARB_FAT_SPLIT = {
    1: {"carb": 0.60, "fat": 0.40},  # Bulking: carb-leaning for energy & recovery
    2: {"carb": 0.45, "fat": 0.55},  # Cutting: a bit more fat for satiety
    3: {"carb": 0.50, "fat": 0.50},  # Maintenance: balanced
}

# Candidate foods for each "role" within a meal, listed in preference order.
# select_foods() rotates through these to avoid repeating the same food
# too often across the day.
MEAL_TEMPLATES = {
    "Breakfast": {
        "protein": ["eggs", "greek_yogurt", "cottage_cheese"],
        "carb": ["oats", "whole_wheat_bread", "banana"],
        "fat": ["peanut_butter", "almonds", "avocado"],
        "extra": ["blueberries", "strawberries", "banana"],
    },
    "Morning Snack": {
        "protein": ["greek_yogurt", "cottage_cheese", "almonds"],
        "carb": ["apple", "orange", "banana"],
        "fat": ["almonds", "walnuts", "peanut_butter"],
        "extra": ["carrots", "cucumbers"],
    },
    "Lunch": {
        "protein": ["chicken_breast", "tuna", "beans"],
        "carb": ["rice", "sweet_potato", "pasta"],
        "fat": ["olive_oil", "avocado"],
        "extra": ["broccoli", "spinach", "tomatoes"],
    },
    "Afternoon Snack": {
        "protein": ["cottage_cheese", "greek_yogurt", "walnuts"],
        "carb": ["banana", "apple", "orange"],
        "fat": ["walnuts", "almonds", "peanut_butter"],
        "extra": ["cucumbers", "carrots"],
    },
    "Dinner": {
        "protein": ["salmon", "beef", "chicken_breast", "tuna"],
        "carb": ["sweet_potato", "potato", "rice", "pasta"],
        "fat": ["olive_oil", "avocado"],
        "extra": ["spinach", "broccoli", "tomatoes"],
    },
}

EXTRA_SERVING_G = 80  # default serving size for the veggie/fruit "extra" item

# Carb and fat sources naturally carry some incidental protein too (oats,
# peanut butter, nuts, beans...). To avoid stacking a full protein target
# on top of that, the dedicated "protein" role only aims for a portion of
# the meal's protein target; the rest is picked up organically from the
# other roles.
PROTEIN_ROLE_SHARE = 0.65


def calculate_daily_macro_targets(tdee, protein_target, goal):
    """
    Turn total daily calories + protein target + goal into full daily
    macro targets (protein/carbs/fat in grams, plus calories).
    """
    protein_calories = protein_target * 4
    remaining_calories = max(tdee - protein_calories, 0)

    split = GOAL_CARB_FAT_SPLIT.get(goal, GOAL_CARB_FAT_SPLIT[3])
    carb_calories = remaining_calories * split["carb"]
    fat_calories = remaining_calories * split["fat"]

    return {
        "calories": tdee,
        "protein": protein_target,
        "carbs": carb_calories / 4,
        "fat": fat_calories / 9,
    }


def _pick_candidate(role_candidates, used_counts):
    """Pick the least-used food among candidates, to avoid over-repeating foods."""
    chosen = sorted(role_candidates, key=lambda f: used_counts.get(f, 0))[0]
    used_counts[chosen] = used_counts.get(chosen, 0) + 1
    return chosen


def _serving_for_target(food, target_grams_of_nutrient, nutrient_per_100):
    """
    Work out a realistic gram serving of `food` that would deliver
    roughly `target_grams_of_nutrient` of the relevant macro, clamped
    to a sensible serving-size range for that food.
    """
    if nutrient_per_100 <= 0:
        grams = food.get("min_g", 50)
    else:
        grams = (target_grams_of_nutrient / nutrient_per_100) * 100
    grams = clamp(grams, food.get("min_g", 20), food.get("max_g", 300))
    return round_to_nearest(grams, 5)


def _build_item(food_key, food, grams):
    """Build a display/summary dict for one food item at a given serving size."""
    serving_label, actual_grams = format_serving(food_key, food, grams)
    nutrients = compute_nutrients(food, actual_grams)
    return {
        "key": food_key,
        "name": food["name"],
        "serving": serving_label,
        "grams": actual_grams,
        "calories": nutrients["calories"],
        "protein": nutrients["protein"],
        "carbs": nutrients["carbs"],
        "fat": nutrients["fat"],
    }


def _capped_item(food_key, food, grams, remaining_calories):
    """
    Build an item for `food` at `grams`, but scale the serving down
    (never below the food's minimum serving) if it would blow through
    the meal's remaining calorie budget. Returns (item, calories_used).
    """
    calories_at_grams = food["calories"] * grams / 100.0
    # Always leave at least a small budget to scale toward, even if the
    # meal is already over budget from earlier items in the meal.
    budget = max(remaining_calories, 5)
    if calories_at_grams > budget:
        scale = budget / calories_at_grams
        grams = clamp(grams * scale, food.get("min_g", 20), food.get("max_g", 300))
        grams = round_to_nearest(grams, 5)
    item = _build_item(food_key, food, grams)
    return item, item["calories"]


def select_foods(meal_type, targets, used_counts, food_db):
    """
    Choose a protein source, a carb source, a fat source, and a
    veggie/fruit "extra" for one meal, each sized to approximate that
    meal's macro targets as closely as possible without blowing past
    the meal's overall calorie budget.

    Returns a list of item dicts (see _build_item) ready to be summed
    by calculate_meal_totals().
    """
    template = MEAL_TEMPLATES[meal_type]
    items = []
    remaining_calories = targets["calories"]

    # --- Protein source (targets a share of protein; the rest comes
    #     organically from the carb/fat sources below) ---
    protein_key = _pick_candidate(template["protein"], used_counts)
    protein_food = food_db[protein_key]
    protein_grams = _serving_for_target(
        protein_food, targets["protein"] * PROTEIN_ROLE_SHARE, protein_food["protein"]
    )
    item, used = _capped_item(protein_key, protein_food, protein_grams, remaining_calories)
    items.append(item)
    remaining_calories -= used

    # --- Carb source ---
    carb_key = _pick_candidate(template["carb"], used_counts)
    carb_food = food_db[carb_key]
    carb_grams = _serving_for_target(carb_food, targets["carbs"], carb_food["carbs"])
    item, used = _capped_item(carb_key, carb_food, carb_grams, remaining_calories)
    items.append(item)
    remaining_calories -= used

    # --- Fat source ---
    fat_key = _pick_candidate(template["fat"], used_counts)
    fat_food = food_db[fat_key]
    fat_grams = _serving_for_target(fat_food, targets["fat"], fat_food["fat"])
    item, used = _capped_item(fat_key, fat_food, fat_grams, remaining_calories)
    items.append(item)
    remaining_calories -= used

    # --- Extra veggie/fruit for balance, fiber and micronutrients ---
    extra_key = _pick_candidate(template["extra"], used_counts)
    extra_food = food_db[extra_key]
    extra_grams = clamp(EXTRA_SERVING_G, extra_food.get("min_g", 50), extra_food.get("max_g", 150))
    item, used = _capped_item(extra_key, extra_food, extra_grams, remaining_calories)
    items.append(item)

    return items


def calculate_meal_totals(items):
    """Sum calories/protein/carbs/fat across all food items in a single meal."""
    totals = {"calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0}
    for item in items:
        for key in totals:
            totals[key] += item[key]
    return totals


def generate_meal_plan(tdee, protein_target, goal):
    """
    Build a complete, realistic daily meal plan matching the given
    calorie/protein targets as closely as possible for the chosen goal.

    Args:
        tdee: total daily calories target (float)
        protein_target: total daily protein target in grams (float)
        goal: 1 = Bulking, 2 = Cutting, 3 = Maintenance

    Returns a dict:
        {
            "goal": "Bulking" | "Cutting" | "Maintenance",
            "targets": {calories, protein, carbs, fat},
            "meals": {meal_name: {"items": [...], "totals": {...}}, ...},
            "daily_totals": {calories, protein, carbs, fat},
        }
    """
    food_db = load_food_database()
    daily_targets = calculate_daily_macro_targets(tdee, protein_target, goal)

    # Protein is spread evenly across all 5 meals.
    protein_per_meal = daily_targets["protein"] / len(MEAL_ORDER)

    used_counts = {}
    meals = {}
    daily_totals = {"calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0}

    for meal_name in MEAL_ORDER:
        ratio = MEAL_CALORIE_RATIO[meal_name]
        meal_targets = {
            "calories": daily_targets["calories"] * ratio,
            "protein": protein_per_meal,
            "carbs": daily_targets["carbs"] * ratio,
            "fat": daily_targets["fat"] * ratio,
        }
        items = select_foods(meal_name, meal_targets, used_counts, food_db)
        totals = calculate_meal_totals(items)
        meals[meal_name] = {"items": items, "totals": totals}
        for key in daily_totals:
            daily_totals[key] += totals[key]

    return {
        "goal": GOAL_NAMES.get(goal, "Maintenance"),
        "targets": daily_targets,
        "meals": meals,
        "daily_totals": daily_totals,
    }


def print_meal_plan(plan):
    """Nicely print a full-day meal plan produced by generate_meal_plan()."""
    print("\n" + "=" * 64)
    print(f" PERSONALIZED MEAL PLAN  —  Goal: {plan['goal']}")
    print("=" * 64)

    for meal_name in MEAL_ORDER:
        meal = plan["meals"][meal_name]
        print(f"\n--- {meal_name} ---")
        for item in meal["items"]:
            print(
                f"  {item['name']:<28} {item['serving']:<18} "
                f"{item['calories']:6.1f} kcal | "
                f"P:{item['protein']:5.1f}g  C:{item['carbs']:5.1f}g  F:{item['fat']:5.1f}g"
            )
        t = meal["totals"]
        print(
            f"  {'>> Meal Total':<28} {'':<18} "
            f"{t['calories']:6.1f} kcal | "
            f"P:{t['protein']:5.1f}g  C:{t['carbs']:5.1f}g  F:{t['fat']:5.1f}g"
        )

    dt = plan["daily_totals"]
    tg = plan["targets"]
    print("\n" + "-" * 64)
    print("DAILY TOTALS vs YOUR TARGETS")
    print("-" * 64)
    print(f"{'':<12}{'Generated':>14}{'Target':>14}{'Difference':>16}")
    for label, key in [("Calories", "calories"), ("Protein (g)", "protein"),
                        ("Carbs (g)", "carbs"), ("Fat (g)", "fat")]:
        diff = dt[key] - tg[key]
        print(f"{label:<12}{dt[key]:>14.1f}{tg[key]:>14.1f}{diff:>+16.1f}")
    print("=" * 64 + "\n")
