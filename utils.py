"""
utils.py
--------
Shared helper functions used by every module of the Lost & Found Matcher.

It contains three groups of helpers:
  1. Terminal display helpers  (headings, colours, messages, percentage bars)
  2. Input helpers             (safe, validated keyboard input)
  3. Text and date helpers     (normalising text, checking dates)

Keeping these in one file avoids repeating the same code in other modules.
"""

import os
import sys
import string
from datetime import datetime, date

# ----------------------------------------------------------------------
# General settings
# ----------------------------------------------------------------------
SCREEN_WIDTH = 64            # width of headings and lines
DATE_FORMAT = "%d-%m-%Y"     # dates are entered as DD-MM-YYYY, e.g. 10-11-2026

# Values that mean "the user does not know this detail".
# Such values are treated as MISSING data by the matching algorithm.
MISSING_VALUES = ["", "unknown", "n/a", "na", "none", "not known", "-", "nil", "no brand"]


# ======================================================================
# 1. TERMINAL DISPLAY HELPERS
# ======================================================================

def _terminal_supports_colour():
    """Return True if the screen can show coloured text."""
    if os.environ.get("NO_COLOR"):          # user switched colours off
        return False
    if not hasattr(sys.stdout, "isatty"):
        return False
    return sys.stdout.isatty()              # False inside IDLE or when output is redirected


USE_COLOUR = _terminal_supports_colour()

if os.name == "nt":
    # This empty command switches on colour support in the Windows console.
    os.system("")


def _terminal_supports_symbols():
    """Return True if the screen can print symbols such as █ ░ ● ○."""
    try:
        "█░●○".encode(sys.stdout.encoding or "ascii")
        return True
    except (UnicodeEncodeError, LookupError):
        return False


# Use plain ASCII symbols on old terminals that cannot print block characters
if _terminal_supports_symbols():
    BAR_FULL, BAR_EMPTY, DOT_FULL, DOT_EMPTY = "█", "░", "●", "○"
else:
    BAR_FULL, BAR_EMPTY, DOT_FULL, DOT_EMPTY = "#", "-", "*", "o"

COLOUR_CODES = {
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "cyan": "\033[96m",
    "bold": "\033[1m",
    "reset": "\033[0m",
}


def colour(text, colour_name):
    """Wrap text in a colour code (only if the terminal supports colours)."""
    if not USE_COLOUR or colour_name not in COLOUR_CODES:
        return str(text)
    return COLOUR_CODES[colour_name] + str(text) + COLOUR_CODES["reset"]


def print_line(char="=", width=SCREEN_WIDTH):
    """Print a horizontal line, e.g. ==========."""
    print(char * width)


def print_header(title):
    """Print a centred heading between two lines."""
    print()
    print_line("=")
    print(colour(title.upper().center(SCREEN_WIDTH), "bold"))
    print_line("=")


def print_subheader(title):
    """Print a smaller heading."""
    print()
    print(colour(title, "cyan"))
    print_line("-")


def success(message):
    print(colour("[OK] " + message, "green"))


def error(message):
    print(colour("[ERROR] " + message, "red"))


def warning(message):
    print(colour("[!] " + message, "yellow"))


def info(message):
    print(colour("[i] " + message, "blue"))


def percentage_bar(percent, length=25):
    """
    Return a text bar showing a percentage, e.g.
    percentage_bar(60, 10) -> '██████░░░░'  (or '######----' on old terminals)
    """
    if percent < 0:
        percent = 0
    if percent > 100:
        percent = 100
    filled = int(round(percent / 100 * length))
    return BAR_FULL * filled + BAR_EMPTY * (length - filled)


def confidence_colour(confidence):
    """Choose a colour for each confidence level."""
    if confidence == "VERY HIGH":
        return "green"
    if confidence == "HIGH":
        return "cyan"
    if confidence == "MODERATE":
        return "yellow"
    return "red"


def status_label(status):
    """Return a coloured status indicator for a record."""
    if status == "Resolved":
        return colour(DOT_FULL + " Resolved", "green")
    return colour(DOT_EMPTY + " Open", "yellow")


def truncate(text, width):
    """Shorten text so that it fits inside a table column."""
    text = str(text)
    if len(text) <= width:
        return text
    return text[: width - 2] + ".."


def pause():
    """Wait for the user to press Enter before showing the menu again."""
    input(colour("\nPress Enter to continue...", "blue"))


# ======================================================================
# 2. INPUT HELPERS (with validation)
# ======================================================================

def get_text(prompt, required=True, max_length=100, default=None):
    """
    Ask the user for text.
    - required=True  : empty input is not accepted
    - max_length     : longer input is rejected
    - default        : value returned if the user just presses Enter
                       (used when updating a record)
    """
    while True:
        if default is not None:
            value = input(f"{prompt} [{default}]: ").strip()
            if value == "":
                return default
        else:
            value = input(f"{prompt}: ").strip()

        if value == "" and required:
            error("This field cannot be empty. Please try again.")
            continue
        if len(value) > max_length:
            error(f"Please keep this under {max_length} characters.")
            continue
        return value


def get_menu_choice(prompt, minimum, maximum):
    """Ask for a whole number between minimum and maximum (inclusive)."""
    while True:
        value = input(f"{prompt}: ").strip()
        try:
            number = int(value)
        except ValueError:
            error(f"Please enter a number from {minimum} to {maximum}.")
            continue
        if minimum <= number <= maximum:
            return number
        error(f"Please enter a number from {minimum} to {maximum}.")


def choose_from_list(title, options, default=None):
    """
    Show a numbered list and return the option the user picks.
    Example: choose_from_list("Category", ["Bags", "Keys"]) -> "Keys"
    """
    print(f"\n{title}:")
    for number, option in enumerate(options, start=1):
        print(f"  {number:>2}. {option}")
    if default is not None:
        print(f"  (Press Enter to keep: {default})")
        while True:
            value = input("Choose a number: ").strip()
            if value == "":
                return default
            if value.isdigit() and 1 <= int(value) <= len(options):
                return options[int(value) - 1]
            error(f"Please enter a number from 1 to {len(options)}.")
    choice = get_menu_choice("Choose a number", 1, len(options))
    return options[choice - 1]


def get_yes_no(prompt):
    """Return True for yes and False for no."""
    while True:
        value = input(f"{prompt} (y/n): ").strip().lower()
        if value in ("y", "yes"):
            return True
        if value in ("n", "no"):
            return False
        error("Please type y or n.")


def validate_date(text):
    """
    Check a date typed by the user.
    Returns a pair: (date_object, "") if valid, or (None, error_message) if not.
    A date must be in DD-MM-YYYY format and must not be in the future.
    """
    text = text.strip()
    try:
        entered = datetime.strptime(text, DATE_FORMAT).date()
    except ValueError:
        return None, "Invalid date. Use DD-MM-YYYY, for example 10-11-2026."
    if entered > date.today():
        return None, "The date cannot be in the future."
    if entered.year < 2000:
        return None, "Please enter a realistic year (2000 or later)."
    return entered, ""


def get_date(prompt, default=None):
    """Ask for a date until a valid one is entered. Returns it as text."""
    while True:
        if default is not None:
            text = input(f"{prompt} (DD-MM-YYYY) [{default}]: ").strip()
            if text == "":
                return default
        else:
            text = input(f"{prompt} (DD-MM-YYYY, or T for today): ").strip()
            if text.lower() == "t":
                return date.today().strftime(DATE_FORMAT)
        entered, message = validate_date(text)
        if entered is None:
            error(message)
        else:
            return entered.strftime(DATE_FORMAT)


def validate_contact(text):
    """
    A contact can be a 10-digit phone number or an email address.
    Returns True if the format looks valid.
    """
    text = text.strip()
    digits = text.replace(" ", "").replace("+91", "")
    if digits.isdigit() and len(digits) == 10:
        return True
    if "@" in text and "." in text.split("@")[-1] and " " not in text:
        return True
    return False


def get_contact(prompt, default=None):
    """Ask for a phone number or email until a valid one is entered."""
    while True:
        value = get_text(prompt, required=True, max_length=60, default=default)
        if validate_contact(value):
            return value
        error("Enter a 10-digit phone number or a valid email address.")


# ======================================================================
# 3. TEXT AND DATE HELPERS
# ======================================================================

def is_missing(value):
    """Return True if a value is empty or means 'unknown'."""
    if value is None:
        return True
    return str(value).strip().lower() in MISSING_VALUES


def normalize_text(text):
    """
    Prepare text for comparison:
      - convert to lowercase
      - replace punctuation with spaces
      - remove extra spaces
    Example: "  Black, Wireless-Earphones!! " -> "black wireless earphones"
    """
    if text is None:
        return ""
    text = str(text).lower()
    for symbol in string.punctuation:
        text = text.replace(symbol, " ")
    words = text.split()            # split() also removes extra spaces
    return " ".join(words)


def parse_date(text):
    """Convert 'DD-MM-YYYY' text to a date object. Returns None if invalid."""
    try:
        return datetime.strptime(str(text).strip(), DATE_FORMAT).date()
    except ValueError:
        return None
