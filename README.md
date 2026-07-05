# Athlete.K

A precision nutrition web app: BMI, BMR, TDEE, protein targets, and a full
daily meal plan (breakfast, morning snack, lunch, afternoon snack, dinner),
generated from your stats and goal.

Athlete.K is a Flask front end wrapped around the original nutrition
calculation engine — the same BMR/TDEE formulas and meal-generation logic
from the command-line version, now served through a dark, modern,
Bootstrap-5 UI.

## Features

- BMI, BMR, TDEE, and daily protein target (Mifflin-St Jeor formula)
- Goal-based macro targets: **Bulking**, **Cutting**, **Maintenance**
- A complete 5-meal daily plan built from a 32-item whole-food database
- Per-food breakdown: serving size, calories, protein, carbs, fat
- Daily totals vs. targets, with animated macro progress rings and bars
- Fully responsive, dark-theme UI

## Project structure

```
Athlete.K/
├── app.py                 # Flask routes / web layer
├── nutrition.py           # BMI / BMR / TDEE / protein calculators + food DB helpers
├── meal_generator.py      # Builds the 5-meal daily plan from targets
├── utils.py                # Rounding / clamping / serving-size helpers
├── foods.json              # Whole-food nutrition database (per 100g)
├── requirements.txt
├── Procfile                # Render/gunicorn process definition
├── README.md
│
├── templates/
│   ├── base.html            # Shared layout (nav, footer, Bootstrap/CSS includes)
│   ├── index.html           # Landing page
│   ├── calculator.html      # Stats input form
│   └── result.html          # BMI/BMR/TDEE + meal plan results
│
└── static/
    ├── css/style.css        # Athlete.K design system
    ├── js/main.js
    └── images/
```

All of the original calculation logic (`nutrition.py`, `meal_generator.py`,
`utils.py`, `foods.json`) is reused as-is; `nutrition.py` was only extended
with small, standalone `calculate_bmi`, `calculate_bmr`, `calculate_tdee`,
and `calculate_protein_target` functions that wrap the exact formulas from
the original command-line script, so `app.py` never re-implements the math.

## Running locally

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:5000** in your browser.

## Deploying to Render

1. Push this project to a GitHub repository.
2. On [Render](https://render.com), create a new **Web Service** from that repo.
3. Render will detect Python automatically. Use:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn app:app` (already defined in `Procfile`)
4. Deploy — Render will assign a public URL automatically.

The app reads the `PORT` environment variable (set automatically by Render)
when run directly with `python app.py`, and `gunicorn app:app` is used in
production via the `Procfile`.

## Tech stack

- **Backend:** Flask (Python)
- **Frontend:** HTML, CSS, Bootstrap 5, vanilla JavaScript
- **Data:** JSON-based whole-food nutrition database

## Disclaimer

Athlete.K provides general fitness and nutrition estimates for informational
purposes only. It is not medical advice — consult a healthcare professional
before making significant changes to your diet or exercise routine.
