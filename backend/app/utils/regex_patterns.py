import re

# ============================================================
# MRP / Price patterns
# ============================================================
MRP_PATTERNS = [
    # "MRP ₹120", "MRP Rs. 120", "MRP: Rs 120.50", "M.R.P. ₹ 120"
    re.compile(
        r"(?:M\.?\s*R\.?\s*P\.?|Maximum\s+Retail\s+Price|Retail\s+Sale\s+Price)"
        r"\s*[:\-]?\s*(?:Rs\.?|INR|₹)?\s*([0-9]+(?:[.,][0-9]{1,2})?)",
        re.IGNORECASE,
    ),
    # "Rs 120 MRP"
    re.compile(
        r"(?:Rs\.?|INR|₹)\s*([0-9]+(?:[.,][0-9]{1,2})?)\s*(?:M\.?R\.?P)",
        re.IGNORECASE,
    ),
]

INCLUSIVE_TAX_PATTERN = re.compile(
    r"inclusive\s+of\s+all\s+taxes?", re.IGNORECASE
)

# ============================================================
# Net Quantity patterns
# ============================================================
QUANTITY_PATTERN = re.compile(
    r"(?:Net\s*(?:Qty|Quantity|Wt|Weight|Vol|Volume)?\.?\s*[:\-]?\s*)"
    r"([0-9]+(?:[.,][0-9]+)?)\s*"
    r"(mg|g|gm|gms|gram|grams|kg|kgs|kilogram|kilograms|"
    r"ml|mL|millilitre|milliliter|millilitres|milliliters|"
    r"l|L|ltr|litre|liter|litres|liters|"
    r"pc|pcs|piece|pieces|nos|no|n|unit|units|"
    r"m|cm|mm|metre|meter)",
    re.IGNORECASE,
)

# ============================================================
# Dates
# ============================================================
MONTH_NAMES = (
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)

DATE_PATTERNS = [
    # MFG AUG 2026 / PKD 08/2026 / Packed on 15-08-2026
    re.compile(
        r"(?:MFG|MFD|Mfg|Mfd|PKD|Packed|Manufactured|Imported|Best\s+Before|Use\s+By)"
        r"\s*(?:on|date|:)?\s*"
        r"([0-9]{1,2}[\-/\.][0-9]{1,2}[\-/\.][0-9]{2,4}|"
        r"[0-9]{1,2}[\-/\.][0-9]{2,4}|"
        rf"(?:{MONTH_NAMES})\s+[0-9]{{4}}|"
        r"[0-9]{4}[\-/\.][0-9]{1,2})",
        re.IGNORECASE,
    ),
]

# ============================================================
# Consumer care
# ============================================================
EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
)

PHONE_PATTERN = re.compile(
    r"(?:(?:\+91[\s\-]?)|(?:0))?[6-9][0-9]{9}\b"
)

PHONE_PATTERN_TOLLFREE = re.compile(
    r"\b(?:1800|1860|1900)[\s\-]?[0-9]{3}[\s\-]?[0-9]{3,4}\b"
)

CONSUMER_CARE_KEYWORDS = [
    "consumer care", "customer care", "customer support",
    "consumer helpline", "customer helpline", "for complaints",
    "toll free", "toll-free", "helpline", "contact us",
    "for queries", "for feedback", "write to us", "call us",
]

# ============================================================
# Manufacturer / Packer / Importer keywords
# ============================================================
MANUFACTURER_KEYWORDS = [
    "manufactured by", "mfd by", "mfd. by", "mfg by", "mfg. by",
    "manufactured & packed by", "manufactured and packed by",
    "manufactured & marketed by", "manufactured and marketed by",
    "manufacturer", "mfd. for", "made by",
]

PACKER_KEYWORDS = [
    "packed by", "packed & marketed by", "packed and marketed by",
    "packer", "packed for",
]

IMPORTER_KEYWORDS = [
    "imported by", "imported & marketed by", "imported and marketed by",
    "importer", "imported for",
]

MARKETER_KEYWORDS = [
    "marketed by", "distributed by", "sole distributor",
]

# ============================================================
# Country of origin
# ============================================================
COUNTRY_OF_ORIGIN_PATTERN = re.compile(
    r"(?:Country\s+of\s+Origin|Made\s+in|Product\s+of|Origin\s*[:\-])\s*"
    r"([A-Za-z][A-Za-z\s]{2,30})",
    re.IGNORECASE,
)

# ============================================================
# Address (PIN code)
# ============================================================
PINCODE_PATTERN = re.compile(r"\b[1-9][0-9]{5}\b")

# ============================================================
# Unit Sale Price (USP)
# ============================================================
USP_PATTERN = re.compile(
    r"(?:Unit\s+Sale\s+Price|USP|Unit\s+Price)\s*[:\-]?\s*"
    r"(?:Rs\.?|INR|₹)?\s*([0-9]+(?:\.[0-9]{1,2})?)",
    re.IGNORECASE,
)