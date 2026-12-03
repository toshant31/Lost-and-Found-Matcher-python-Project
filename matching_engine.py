"""
matching_engine.py   (MODULE 2: MATCHING ALGORITHM)
--------------------------------------------------
The "brain" of the project.

It compares ONE lost item with ONE found item and returns a similarity
score from 0 to 100 using a WEIGHTED SIMILARITY algorithm:

    Match Score = Sum of (Attribute Weight x Attribute Similarity)

Every attribute similarity is a number between 0.0 (completely different)
and 1.0 (identical). Weights add up to 100, so the final score is always
between 0 and 100.

IMPORTANT: a high score means the two reports are SIMILAR.
It does NOT prove that the found item belongs to the person who lost it.

This module only works with dictionaries (records). It does not read
files or ask for input, which makes it easy to test.
"""

import difflib
from utils import is_missing, normalize_text, parse_date

# ======================================================================
# CONFIGURATION  -  change the algorithm's settings here, in ONE place
# ======================================================================

# Attribute weights (must add up to 100)
WEIGHTS = {
    "category": 25,
    "location": 20,
    "brand": 15,
    "colour": 15,
    "date": 15,
    "description": 10,
}

# Similarity given for the number of days between the two dates.
# Any gap not listed here (3 days or more) gets 0.
DATE_SIMILARITY = {
    0: 1.00,    # same day
    1: 0.67,    # one day apart
    2: 0.33,    # two days apart
}

# Brand/colour spellings at least this similar count as a "minor spelling
# difference" (e.g. "Samsung" vs "Samsng"). Anything lower scores 0.
SPELLING_THRESHOLD = 0.80

# Similarity given when one value is contained in the other as a whole
# word, e.g. colour "Navy Blue" vs "Blue".
CONTAINED_WORD_SIMILARITY = 0.80

# Confidence levels: (minimum score, label). Checked from top to bottom.
CONFIDENCE_LEVELS = [
    (90, "VERY HIGH"),
    (75, "HIGH"),
    (50, "MODERATE"),
    (0, "LOW"),
]

# A pair scoring at least this much is counted as a "potential match".
POTENTIAL_MATCH_THRESHOLD = 50

# Matches below this score are not shown in the results list at all.
MIN_SCORE_TO_DISPLAY = 30

# How many matches to show on screen.
TOP_N_MATCHES = 5

# Common words that carry no meaning when comparing descriptions.
STOP_WORDS = [
    "a", "an", "the", "and", "or", "of", "with", "in", "on", "at", "to",
    "for", "is", "it", "its", "has", "have", "had", "was", "were", "be",
    "this", "that", "my", "some", "from", "near", "by", "inside", "into",
    "very", "also", "one", "item", "found", "lost",
]

# Different words that describe the same thing. Each word on the left is
# replaced by the word on the right before comparing descriptions.
SYNONYMS = {
    "earbuds": "earphones", "earbud": "earphones", "earphone": "earphones",
    "headphone": "earphones", "headphones": "earphones", "airpods": "earphones",
    "tws": "earphones",
    "mobile": "phone", "cellphone": "phone", "smartphone": "phone",
    "handset": "phone",
    "purse": "wallet", "billfold": "wallet",
    "backpack": "bag", "rucksack": "bag", "schoolbag": "bag", "satchel": "bag",
    "flask": "bottle", "sipper": "bottle",
    "specs": "spectacles", "glasses": "spectacles", "eyeglasses": "spectacles",
    "keychain": "keyring",
    "adapter": "charger", "adaptor": "charger",
    "hoodie": "sweatshirt", "hooded": "sweatshirt",
    "id": "idcard", "identity": "idcard",
    "steel": "metal", "metallic": "metal", "aluminium": "metal",
    "3": "three", "2": "two",
    "bluetooth": "wireless", "cordless": "wireless",
    "scratched": "scratch", "scratches": "scratch",
    "torn": "tear", "ripped": "tear",
}

# Colour words that mean the same colour.
COLOUR_SYNONYMS = {
    "grey": "gray",
    "golden": "gold",
    "silver grey": "silver",
    "maroon": "dark red",
    "navy": "navy blue",
}


def check_weights():
    """Make sure the weights add up to 100. Returns True if they do."""
    total = 0
    for attribute in WEIGHTS:
        total = total + WEIGHTS[attribute]
    return total == 100


# ======================================================================
# BASIC TEXT SIMILARITY TOOLS
# ======================================================================

def text_similarity(text_a, text_b):
    """
    Use Python's built-in difflib to measure how alike two strings are.
    Returns a number from 0.0 to 1.0.
    Example: text_similarity("samsung", "samsng") -> about 0.92
    """
    return difflib.SequenceMatcher(None, text_a, text_b).ratio()


def word_overlap(words_a, words_b):
    """
    Fraction of words shared by two word lists, compared with the
    SHORTER list. Example: ["central", "library"] vs ["library"] -> 1.0
    """
    set_a = set(words_a)
    set_b = set(words_b)
    if len(set_a) == 0 or len(set_b) == 0:
        return 0.0
    shared = set_a & set_b                      # words present in both
    return len(shared) / min(len(set_a), len(set_b))


def simple_stem(word):
    """
    Very small 'stemmer': removes a plural 's' so that
    'keys' and 'key' are treated as the same word.
    """
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def prepare_words(text, use_synonyms=True):
    """
    Turn free text into a clean list of meaningful words:
      1. normalise (lowercase, remove punctuation)
      2. remove stop words
      3. replace synonyms with one common word
      4. remove plural 's'
    """
    words = []
    for word in normalize_text(text).split():
        if word in STOP_WORDS:
            continue
        if use_synonyms and word in SYNONYMS:
            word = SYNONYMS[word]
        word = simple_stem(word)
        if word not in words:                    # keep each word once
            words.append(word)
    return words


# ======================================================================
# ATTRIBUTE COMPARISON FUNCTIONS
# Each returns a similarity from 0.0 to 1.0, or None if data is missing.
# ======================================================================

def compare_category(category_a, category_b):
    """Exact category match = 1.0, different categories = 0.0."""
    if is_missing(category_a) or is_missing(category_b):
        return None
    if normalize_text(category_a) == normalize_text(category_b):
        return 1.0
    return 0.0


def compare_short_text(value_a, value_b, synonyms=None):
    """
    Compare short values such as brand and colour.
      - exact match (after normalising)            -> 1.0
      - minor spelling difference (>= threshold)   -> the difflib ratio
      - one value is a whole word inside the other  -> 0.8
      - anything else                               -> 0.0
    """
    if is_missing(value_a) or is_missing(value_b):
        return None

    a = normalize_text(value_a)
    b = normalize_text(value_b)
    if synonyms is not None:
        a = synonyms.get(a, a)
        b = synonyms.get(b, b)

    if a == b:
        return 1.0

    ratio = text_similarity(a, b)
    if ratio >= SPELLING_THRESHOLD:
        return round(ratio, 2)

    # e.g. "navy blue" contains the whole word "blue"
    if a in b.split() or b in a.split():
        return CONTAINED_WORD_SIMILARITY

    return 0.0


def compare_brand(brand_a, brand_b):
    return compare_short_text(brand_a, brand_b)


def compare_colour(colour_a, colour_b):
    return compare_short_text(colour_a, colour_b, COLOUR_SYNONYMS)


def compare_location(location_a, location_b):
    """
    Compare two location names.
      - same words (in any order)  -> 1.0
      - otherwise: average of
          (a) difflib similarity of the sorted words, and
          (b) word overlap
        so "Canteen" vs "Main Canteen" gets a high partial score and
        "Canteen" vs "Central Library" gets a low score.
    """
    if is_missing(location_a) or is_missing(location_b):
        return None

    words_a = prepare_words(location_a, use_synonyms=False)
    words_b = prepare_words(location_b, use_synonyms=False)
    if len(words_a) == 0 or len(words_b) == 0:
        return None

    sorted_a = " ".join(sorted(words_a))
    sorted_b = " ".join(sorted(words_b))
    if sorted_a == sorted_b:
        return 1.0

    ratio = text_similarity(sorted_a, sorted_b)
    overlap = word_overlap(words_a, words_b)
    similarity = (ratio + overlap) / 2

    # A partial match must never be as good as an exact match.
    if similarity > 0.95:
        similarity = 0.95
    return round(similarity, 2)


def days_between(date_text_a, date_text_b):
    """Number of days between two DD-MM-YYYY dates, or None if invalid."""
    date_a = parse_date(date_text_a)
    date_b = parse_date(date_text_b)
    if date_a is None or date_b is None:
        return None
    return abs((date_a - date_b).days)


def compare_dates(date_text_a, date_text_b):
    """Same day = 1.0, 1 day = 0.67, 2 days = 0.33, more = 0.0."""
    gap = days_between(date_text_a, date_text_b)
    if gap is None:
        return None
    return DATE_SIMILARITY.get(gap, 0.0)


def build_description_text(record):
    """Join the item name, description and distinctive features."""
    parts = [record.get("item_name", ""),
             record.get("description", ""),
             record.get("features", "")]
    return " ".join(parts)


def compare_descriptions(text_a, text_b):
    """
    Compare two free-text descriptions.
    Steps:
      1. Clean both texts with prepare_words() (lowercase, no punctuation,
         no stop words, synonyms replaced, plurals removed).
      2. Sort the words so that word ORDER does not matter.
      3. similarity = average of difflib ratio and word overlap.
    """
    words_a = prepare_words(text_a)
    words_b = prepare_words(text_b)
    if len(words_a) == 0 or len(words_b) == 0:
        return None

    sorted_a = " ".join(sorted(words_a))
    sorted_b = " ".join(sorted(words_b))

    ratio = text_similarity(sorted_a, sorted_b)
    overlap = word_overlap(words_a, words_b)
    return round((ratio + overlap) / 2, 2)


# ======================================================================
# FINAL SCORE
# ======================================================================

def classify_confidence(score):
    """Turn a score (0-100) into a confidence label."""
    for minimum, label in CONFIDENCE_LEVELS:
        if score >= minimum:
            return label
    return "LOW"


def calculate_match_score(lost_item, found_item):
    """
    Compare one lost item with one found item.

    Returns a dictionary:
      {
        "score": 87.4,                 # final score, 0 to 100
        "confidence": "HIGH",
        "compared": 6,                 # attributes that had data
        "breakdown": [                 # one entry per attribute
            {"attribute": "category", "weight": 25,
             "similarity": 1.0, "points": 25.0, "note": "Exact match"},
            ...
        ]
      }

    MISSING DATA RULE: if an attribute is missing or invalid in either
    record, it earns 0 points. Its weight is NOT given to other
    attributes, so missing data can only LOWER a score, never inflate it.
    """
    similarities = {
        "category": compare_category(lost_item.get("category"), found_item.get("category")),
        "location": compare_location(lost_item.get("location"), found_item.get("location")),
        "brand": compare_brand(lost_item.get("brand"), found_item.get("brand")),
        "colour": compare_colour(lost_item.get("colour"), found_item.get("colour")),
        "date": compare_dates(lost_item.get("date"), found_item.get("date")),
        "description": compare_descriptions(build_description_text(lost_item),
                                            build_description_text(found_item)),
    }

    total = 0.0
    compared = 0
    breakdown = []

    for attribute in WEIGHTS:
        weight = WEIGHTS[attribute]
        similarity = similarities[attribute]

        if similarity is None:
            points = 0.0
            note = "Missing/invalid data - no points"
        else:
            compared = compared + 1
            points = weight * similarity
            if similarity == 1.0:
                note = "Exact match"
            elif similarity == 0.0:
                note = "No match"
            else:
                note = "Partial match"

        # Extra explanation for the date attribute
        if attribute == "date" and similarity is not None:
            gap = days_between(lost_item.get("date"), found_item.get("date"))
            if gap == 0:
                note = "Same day"
            else:
                note = note + f" ({gap} day(s) apart)"

        total = total + points
        breakdown.append({
            "attribute": attribute,
            "weight": weight,
            "similarity": similarity,
            "points": round(points, 2),
            "note": note,
        })

    # Safety check: keep the score inside 0-100
    if total < 0:
        total = 0.0
    if total > 100:
        total = 100.0

    score = round(total, 1)
    return {
        "score": score,
        "confidence": classify_confidence(score),
        "compared": compared,
        "breakdown": breakdown,
    }
