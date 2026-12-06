
import re

# ============================================================
# MRP / PRICE PATTERNS
# ============================================================

MRP_PATTERNS = [
    re.compile(
        r"(?:M\.?\s*R\.?\s*P\.?|Maximum\s+Retail\s+Price|"
        r"Retail\s+Sale\s+Price)\s*[:\-]?\s*"
        r"(?:Rs\.?|INR|₹)?\s*([0-9][0-9,]*(?:[.,][0-9]{1,2})?)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:Rs\.?|INR|₹)\s*([0-9][0-9,]*(?:[.,][0-9]{1,2})?)"
        r"\s*(?:M\.?\s*R\.?\s*P\.?)",
        re.IGNORECASE,
    ),
]

# Allows OCR noise such as:
# Price %: 155.00
# Price @ 155.00
# Price: 155.00
GENERIC_PRICE_PATTERN = re.compile(
    r"\b(?:Price|Selling\s+Price)\b\s*"
    r"[^0-9]{0,12}"
    r"([0-9][0-9,]*(?:[.,][0-9]{1,2})?)",
    re.IGNORECASE,
)

INCLUSIVE_TAX_PATTERN = re.compile(
    r"inclusive\s+of\s+all\s+tax(?:es)?",
    re.IGNORECASE,
)

# ============================================================
# NET QUANTITY
# ============================================================

QUANTITY_PATTERN = re.compile(
    r"(?:Net\s*(?:Qty|Quantity|Wt|Weight|Vol|Volume)?\.?\s*[:\-]?\s*)"
    r"([0-9]+(?:[.,][0-9]+)?)\s*"
    r"(mg|g|gm|gms|gram|grams|kg|kgs|kilogram|kilograms|"
    r"ml|mL|millilitre|milliliter|millilitres|milliliters|"
    r"l|L|ltr|litre|liter|litres|liters|"
    r"pc|pcs|piece|pieces|nos|no|n|unit|units|"
    r"m|cm|mm|metre|meter)\b",
    re.IGNORECASE,
)

# ============================================================
# DATES
# ============================================================

MONTH_NAMES = (
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)

DATE_VALUE_PATTERN = (
    r"([0-9]{1,2}[\/\-.][0-9]{1,2}[\/\-.][0-9]{2,4}|"
    r"[0-9]{1,2}[\/\-.][0-9]{2,4}|"
    rf"(?:{MONTH_NAMES})\s+[0-9]{{4}}|"
    r"[0-9]{4}[\/\-.][0-9]{1,2})"
)

DATE_PATTERNS = [
    re.compile(
        r"(?:Date\s+of\s+)?"
        r"(?:Manufacture|Manufacturing|MFG|MFD|"
        r"PKD|Packed|Packing|Imported|"
        r"Best\s+Before|Use\s+By)"
        r"\s*(?:on|date)?\s*[:\-]?\s*"
        + DATE_VALUE_PATTERN,
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:MFG|MFD|PKD)\s*[:\-]?\s*"
        + DATE_VALUE_PATTERN,
        re.IGNORECASE,
    ),
]

# ============================================================
# CONSUMER CARE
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
    "consumer care",
    "customer care",
    "customer support",
    "consumer helpline",
    "customer helpline",
    "for complaints",
    "toll free",
    "toll-free",
    "helpline",
    "contact us",
    "for queries",
    "for feedback",
    "write to us",
    "call us",
]

# ============================================================
# MANUFACTURER / PACKER / IMPORTER
# ============================================================

MANUFACTURER_KEYWORDS = [
    "manufactured by",
    "mfd by",
    "mfd. by",
    "mfg by",
    "mfg. by",
    "manufactured & packed by",
    "manufactured and packed by",
    "manufactured & marketed by",
    "manufactured and marketed by",
    "manufacturer",
    "mfd. for",
    "made by",
]

PACKER_KEYWORDS = [
    "packed by",
    "packed & marketed by",
    "packed and marketed by",
    "packer",
    "packed for",
]

IMPORTER_KEYWORDS = [
    "imported by",
    "imported & marketed by",
    "imported and marketed by",
    "importer",
    "imported for",
]

MARKETER_KEYWORDS = [
    "marketed by",
    "distributed by",
    "sole distributor",
]

# ============================================================
# COUNTRY OF ORIGIN
# ============================================================

COUNTRY_OF_ORIGIN_PATTERN = re.compile(
    r"(?:Country\s+of\s+Origin|Made\s+in|Product\s+of|Origin\s*[:\-])\s*"
    r"([A-Za-z][A-Za-z\s]{2,30}?)(?=\s*(?:[.;,|]|"
    r"\b(?:Batch|Lot|MFG|MFD|PKD|Net|MRP|Price|Best\s+Before)\b|$))",
    re.IGNORECASE,
)

# ============================================================
# ADDRESS
# ============================================================

PINCODE_PATTERN = re.compile(r"\b[1-9][0-9]{5}\b")

# ============================================================
# UNIT SALE PRICE
# ============================================================

USP_PATTERN = re.compile(
    r"(?:Unit\s+Sale\s+Price|USP|Unit\s+Price)\s*[:\-]?\s*"
    r"(?:Rs\.?|INR|₹)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
    re.IGNORECASE,
)