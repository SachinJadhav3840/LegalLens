import re

# ============================================================
# Unit normalization for net quantity
# ============================================================
UNIT_ALIASES = {
    # mass
    "mg": "mg", "milligram": "mg", "milligrams": "mg",
    "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kgs": "kg", "kilogram": "kg", "kilograms": "kg",
    # volume
    "ml": "ml", "millilitre": "ml", "milliliter": "ml",
    "millilitres": "ml", "milliliters": "ml",
    "l": "l", "ltr": "l", "litre": "l", "liter": "l",
    "litres": "l", "liters": "l",
    # count
    "pc": "pc", "pcs": "pc", "piece": "pc", "pieces": "pc",
    "nos": "pc", "no": "pc", "n": "pc", "unit": "pc", "units": "pc",
    # length
    "m": "m", "cm": "cm", "mm": "mm", "metre": "m", "meter": "m",
}

STANDARD_UNITS = {
    "mass": {"mg", "g", "kg"},
    "volume": {"ml", "l"},
    "count": {"pc"},
    "length": {"m", "cm", "mm"},
}

ACCEPTABLE_COMBINATIONS = [
    # e.g., "500 g" etc.
]


def normalize_unit(unit: str) -> str:
    """Convert a raw unit string to a canonical form."""
    if not unit:
        return ""
    return UNIT_ALIASES.get(unit.strip().lower(), unit.strip().lower())


def is_valid_quantity_unit(unit: str) -> bool:
    """Check if the unit is one of the Legal Metrology recognized units."""
    u = normalize_unit(unit)
    for category in STANDARD_UNITS.values():
        if u in category:
            return True
    return False


def normalize_mrp_value(raw: str) -> float | None:
    """Convert '1,299.50' or '1299.5' or '120' to float."""
    if raw is None:
        return None
    cleaned = raw.replace(",", "").replace(" ", "").strip()
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return None


def is_valid_pincode(pin: str) -> bool:
    return bool(re.fullmatch(r"[1-9][0-9]{5}", pin))


def is_valid_email(email: str) -> bool:
    if not email:
        return False
    return bool(re.fullmatch(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", email))


def is_valid_phone(phone: str) -> bool:
    if not phone:
        return False
    digits = re.sub(r"\D", "", phone)
    # Indian mobile: 10 digits starting 6-9
    if len(digits) == 10 and digits[0] in "6789":
        return True
    # With country code 91 prefix
    if len(digits) == 12 and digits.startswith("91") and digits[2] in "6789":
        return True
    # Toll-free
    if digits.startswith(("1800", "1860", "1900")) and len(digits) >= 10:
        return True
    return False


def confidence_band(confidence: float) -> str:
    """Classify OCR confidence into high / medium / low."""
    if confidence >= 0.90:
        return "high"
    if confidence >= 0.70:
        return "medium"
    return "low"