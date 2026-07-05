"""
nutrition.py
------------
Small helper module responsible for:
  - loading the built-in food database (foods.json)
  - computing calories/protein/carbs/fat for any given serving size

This module has no dependency on the rest of the app, so it can be
reused anywhere nutrition math is needed.
"""

import json
import os

_FOODS_FILENAME = "foods.json"


def load_food_database(filepath=None):
    """
    Load the food database from foods.json and return it as a dict:
        { "chicken_breast": {"name": ..., "calories": ..., ...}, ... }

    If no filepath is given, foods.json is loaded from the same
    directory as this file, so it works regardless of the caller's
    current working directory.
    """
    if filepath is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        filepath = os.path.join(base_dir, _FOODS_FILENAME)

    with open(filepath, "r") as f:
        return json.load(f)


def compute_nutrients(food, grams):
    """
    Compute the calories/protein/carbs/fat contributed by `grams`
    grams of `food`, where `food` is a per-100g nutrition dict
    (as stored in foods.json).
    """
    factor = grams / 100.0
    return {
        "calories": food["calories"] * factor,
        "protein": food["protein"] * factor,
        "carbs": food["carbs"] * factor,
        "fat": food["fat"] * factor,
    }


# ============================================================
# Core calculators (BMI / BMR / TDEE / protein)
# ------------------------------------------------------------
# These are the exact formulas from the original command-line
# app, lifted into standalone, reusable functions so the web
# app (and anything else) can call them directly instead of
# re-implementing the math.
# ============================================================

# Activity level multipliers used for TDEE, matching the original
# CLI's [1]-[4] activity menu.
ACTIVITY_MULTIPLIERS = {
    1: 1.2,    # sedentary (little or no exercise)
    2: 1.375,  # lightly active (1-3 days/week)
    3: 1.55,   # moderately active (3-5 days/week)
    4: 1.725,  # very active (6-7 days/week)
}

# Calorie adjustment and protein-per-kg target for each goal,
# matching the original CLI's [1]-[3] goal menu.
GOAL_CALORIE_ADJUSTMENT = {
    1: 450,   # Bulking: surplus
    2: -400,  # Cutting: deficit
    3: 0,     # Maintenance
}

GOAL_PROTEIN_PER_KG = {
    1: 1.7,  # Bulking
    2: 2.1,  # Cutting
    3: 1.6,  # Maintenance
}


def calculate_bmi(weight_kg, height_cm):
    """Body Mass Index = kg / (height in meters)^2."""
    height_m = height_cm / 100.0
    return weight_kg / (height_m ** 2)


def calculate_bmr(weight_kg, height_cm, age, gender):
    """
    Mifflin-St Jeor BMR formula, exactly as used in the original app:
        Male:   10*kg + 6.25*cm - 5*age + 5
        Female: 10*kg + 6.25*cm - 5*age - 161
    `gender` is "M" or "F" (case-insensitive).
    """
    gender = gender.upper()
    if gender == "M":
        return 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    elif gender == "F":
        return 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
    raise ValueError("Invalid input. Please choose M or F.")


def calculate_protein_target(weight_kg, goal):
    """Daily protein target in grams, based on goal (1=Bulk, 2=Cut, 3=Maintain)."""
    per_kg = GOAL_PROTEIN_PER_KG.get(goal)
    if per_kg is None:
        raise ValueError("Invalid input. Please choose a goal [1] [2] or [3]")
    return weight_kg * per_kg


def calculate_tdee(bmr, activity_level, goal):
    """
    Total Daily Energy Expenditure = BMR * activity multiplier,
    plus/minus the goal's calorie adjustment.
    """
    multiplier = ACTIVITY_MULTIPLIERS.get(activity_level)
    if multiplier is None:
        raise ValueError("Invalid input. Please choose a number [1]-[4]")
    adjustment = GOAL_CALORIE_ADJUSTMENT.get(goal)
    if adjustment is None:
        raise ValueError("Invalid input. Please choose a goal [1] [2] or [3]")
    return bmr * multiplier + adjustment


def get_bmi_category(bmi):
    """Standard WHO BMI category label for display purposes."""
    if bmi < 18.5:
        return "Underweight"
    elif bmi < 25:
        return "Normal weight"
    elif bmi < 30:
        return "Overweight"
    return "Obese"
