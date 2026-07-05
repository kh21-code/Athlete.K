"""
utils.py
--------
Generic, dependency-free helper functions shared by the meal plan
generator (rounding, clamping, and serving-size formatting).
"""


def clamp(value, low, high):
    """Restrict `value` to the inclusive range [low, high]."""
    return max(low, min(high, value))


def round_to_nearest(value, nearest=5):
    """Round `value` to the nearest multiple of `nearest` (default: 5g)."""
    if nearest <= 0:
        return value
    return round(value / nearest) * nearest


def grams_to_pieces(food, grams):
    """
    Convert a gram amount into a whole/half number of pieces for
    piece-based foods (e.g. eggs, banana, apple, bread slices),
    using the food's 'piece_g' weight.
    """
    piece_g = food.get("piece_g", 1)
    pieces = grams / piece_g
    pieces = round(pieces * 2) / 2  # round to nearest 0.5 piece
    return max(pieces, 0.5)


def format_serving(food_key, food, grams):
    """
    Return a human-friendly serving label and the corresponding
    actual gram amount (which may differ slightly from `grams` once
    rounded to a whole/half piece for piece-based foods).

    Returns:
        (label: str, actual_grams: float)
    """
    if food.get("is_piece"):
        pieces = grams_to_pieces(food, grams)
        actual_grams = pieces * food.get("piece_g", 1)
        unit = "piece" if pieces == 1 else "pieces"
        label = f"{pieces:g} {unit} (~{actual_grams:.0f} g)"
        return label, actual_grams
    else:
        return f"{grams:.0f} g", grams
