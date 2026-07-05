"""
app.py
------
Athlete.K — Flask web application.

This is the web front-end for the existing nutrition/meal-planning
engine (nutrition.py, meal_generator.py, utils.py, foods.json).
No calculation logic lives here: every number on the page comes
from the same functions the original command-line app used.
"""

from flask import Flask, render_template, request, redirect, url_for, flash

from nutrition import (
    calculate_bmi,
    calculate_bmr,
    calculate_tdee,
    calculate_protein_target,
    get_bmi_category,
)
from meal_generator import generate_meal_plan, MEAL_ORDER

app = Flask(__name__)
app.secret_key = "athlete-k-dev-secret-key"  # only used for flashing form errors

GOAL_LABELS = {1: "Bulking", 2: "Cutting", 3: "Maintenance"}
ACTIVITY_LABELS = {
    1: "Sedentary (little or no exercise)",
    2: "Lightly active (1-3 days/week)",
    3: "Moderately active (3-5 days/week)",
    4: "Very active (6-7 days/week)",
}


@app.route("/")
def index():
    """Landing / marketing page."""
    return render_template("index.html")


@app.route("/calculator")
def calculator():
    """Input form for age, gender, height, weight, activity, goal."""
    return render_template("calculator.html")


@app.route("/calculate", methods=["POST"])
def calculate():
    """
    Validate the submitted form, run the existing calculation
    engine (BMI/BMR/TDEE/protein + meal plan generator), and
    render the results page.
    """
    try:
        age = int(request.form["age"])
        gender = request.form["gender"].upper()
        height = float(request.form["height"])
        weight = float(request.form["weight"])
        activity_level = int(request.form["activity_level"])
        goal = int(request.form["goal"])
    except (KeyError, ValueError):
        flash("Please fill in every field with a valid value.")
        return redirect(url_for("calculator"))

    # Same validation ranges as the original CLI app.
    errors = []
    if not (0 <= age <= 120):
        errors.append("Please enter a valid age (0-120).")
    if not (50 <= height <= 250):
        errors.append("Please enter a valid height in cm (50-250).")
    if not (20 <= weight <= 500):
        errors.append("Please enter a valid weight in kg (20-500).")
    if gender not in ("M", "F"):
        errors.append("Please choose a valid gender.")
    if activity_level not in ACTIVITY_LABELS:
        errors.append("Please choose a valid activity level.")
    if goal not in GOAL_LABELS:
        errors.append("Please choose a valid goal.")

    if errors:
        for error in errors:
            flash(error)
        return redirect(url_for("calculator"))

    bmi = calculate_bmi(weight, height)
    bmr = calculate_bmr(weight, height, age, gender)
    protein_target = calculate_protein_target(weight, goal)
    tdee = calculate_tdee(bmr, activity_level, goal)
    meal_plan = generate_meal_plan(tdee, protein_target, goal)

    context = {
        "age": age,
        "gender": "Male" if gender == "M" else "Female",
        "height": height,
        "weight": weight,
        "activity_label": ACTIVITY_LABELS[activity_level],
        "goal_label": GOAL_LABELS[goal],
        "bmi": bmi,
        "bmi_category": get_bmi_category(bmi),
        "bmr": bmr,
        "tdee": tdee,
        "protein_target": protein_target,
        "meal_plan": meal_plan,
        "meal_order": MEAL_ORDER,
    }
    return render_template("result.html", **context)


if __name__ == "__main__":
    import os

    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port , debug=False) 
