"""
data_manager.py   (MODULE 1: DATA INPUT AND RECORD MANAGEMENT)
--------------------------------------------------------------
Responsible for:
  - reporting lost and found items (with input validation)
  - generating unique IDs (L001, L002 ... / F001, F002 ...)
  - reading and writing the CSV files
  - updating, deleting and resolving records

Every record is stored as a Python DICTIONARY, for example:
  {"item_id": "L001", "item_name": "Wireless Earphones", "category": "Electronics", ...}
A list of these dictionaries holds all lost (or all found) items.
"""

import csv
import os
from datetime import datetime

from utils import (print_header, print_subheader, success, error, warning, info,
                   get_text, get_date, get_contact, get_menu_choice, choose_from_list,
                   get_yes_no, is_missing, status_label, colour, print_line)

# ----------------------------------------------------------------------
# File locations (always relative to this file, so the program works
# no matter which folder it is started from)
# ----------------------------------------------------------------------
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
DATA_FOLDER = os.path.join(BASE_FOLDER, "data")
LOST_FILE = os.path.join(DATA_FOLDER, "lost_items.csv")
FOUND_FILE = os.path.join(DATA_FOLDER, "found_items.csv")
MATCH_FILE = os.path.join(DATA_FOLDER, "match_results.csv")

# Column names used in lost_items.csv and found_items.csv
FIELDNAMES = ["item_id", "item_name", "category", "brand", "colour", "location",
              "date", "description", "features", "contact", "status",
              "matched_with", "reported_on"]

MATCH_FIELDNAMES = ["run_time", "lost_id", "found_id", "score", "confidence"]

# Fixed list of categories. Choosing from a list (instead of typing)
# guarantees that categories can be compared exactly.
CATEGORIES = [
    "Electronics",
    "Wallets & Purses",
    "Bags",
    "Keys",
    "ID Cards & Documents",
    "Jewellery & Accessories",
    "Clothing",
    "Books & Stationery",
    "Water Bottles",
    "Spectacles",
    "Other",
]

STATUS_OPEN = "Open"
STATUS_RESOLVED = "Resolved"

FILES = {"lost": LOST_FILE, "found": FOUND_FILE}
PREFIXES = {"lost": "L", "found": "F"}


# ======================================================================
# CSV FILE HANDLING
# ======================================================================

def create_file_if_missing(file_path, fieldnames):
    """Create an empty CSV file with a header row if it does not exist."""
    if not os.path.exists(file_path):
        with open(file_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()


def ensure_data_files():
    """Make sure the data folder and all three CSV files exist."""
    try:
        os.makedirs(DATA_FOLDER, exist_ok=True)
        create_file_if_missing(LOST_FILE, FIELDNAMES)
        create_file_if_missing(FOUND_FILE, FIELDNAMES)
        create_file_if_missing(MATCH_FILE, MATCH_FIELDNAMES)
        return True
    except OSError as problem:
        error(f"Could not create data files: {problem}")
        return False


def load_records(file_path, show_warnings=True):
    """
    Read all records from a CSV file into a list of dictionaries.
    - Rows without an ID are skipped.
    - Rows with a DUPLICATE ID are skipped (the first one is kept).
    - Missing columns are filled with empty text.
    """
    records = []
    seen_ids = []
    try:
        with open(file_path, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                item_id = (row.get("item_id") or "").strip().upper()
                if item_id == "":
                    if show_warnings:
                        warning(f"Skipped a row with no ID in {os.path.basename(file_path)}.")
                    continue
                if item_id in seen_ids:
                    if show_warnings:
                        warning(f"Duplicate ID {item_id} found in "
                                f"{os.path.basename(file_path)} - extra copy ignored.")
                    continue
                seen_ids.append(item_id)

                record = {}
                for field in FIELDNAMES:
                    value = row.get(field)
                    record[field] = value.strip() if value else ""
                record["item_id"] = item_id
                if record["status"] == "":
                    record["status"] = STATUS_OPEN
                records.append(record)
    except FileNotFoundError:
        if show_warnings:
            warning(f"{os.path.basename(file_path)} not found - starting with no records.")
    except (OSError, csv.Error) as problem:
        error(f"Could not read {os.path.basename(file_path)}: {problem}")
    return records


def save_records(file_path, records):
    """Write the whole list of records back to the CSV file."""
    try:
        with open(file_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
            writer.writeheader()
            for record in records:
                writer.writerow(record)
        return True
    except PermissionError:
        error("Could not save: the file is open in another program (e.g. Excel). "
              "Close it and try again.")
    except OSError as problem:
        error(f"Could not save the file: {problem}")
    return False


def load_lost():
    return load_records(LOST_FILE)


def load_found():
    return load_records(FOUND_FILE)


def save_match_results(lost_id, ranked_matches):
    """
    Append the results of a matching run to match_results.csv.
    ranked_matches is a list of (found_record, result_dictionary) pairs.
    """
    run_time = datetime.now().strftime("%d-%m-%Y %H:%M")
    try:
        with open(MATCH_FILE, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=MATCH_FIELDNAMES)
            for found_record, result in ranked_matches:
                writer.writerow({
                    "run_time": run_time,
                    "lost_id": lost_id,
                    "found_id": found_record["item_id"],
                    "score": result["score"],
                    "confidence": result["confidence"],
                })
        return True
    except OSError as problem:
        error(f"Could not save match results: {problem}")
        return False


# ======================================================================
# IDs AND SEARCHING BY ID
# ======================================================================

def generate_id(records, prefix):
    """
    Create the next unique ID.
    Finds the highest number already used and adds 1, so IDs are never
    reused even after a record is deleted from the middle of the list.
    Example: existing L001, L002, L005  ->  returns "L006"
    """
    highest = 0
    for record in records:
        item_id = record["item_id"]
        number_part = item_id[len(prefix):]
        if item_id.startswith(prefix) and number_part.isdigit():
            if int(number_part) > highest:
                highest = int(number_part)
    return f"{prefix}{highest + 1:03d}"


def find_record(records, item_id):
    """Linear search: return the record with this ID, or None."""
    item_id = item_id.strip().upper()
    for record in records:
        if record["item_id"] == item_id:
            return record
    return None


def kind_from_id(item_id):
    """Return 'lost' for IDs starting with L, 'found' for F, else None."""
    item_id = item_id.strip().upper()
    if item_id.startswith("L"):
        return "lost"
    if item_id.startswith("F"):
        return "found"
    return None


# ======================================================================
# INPUT OF ITEM DETAILS
# ======================================================================

def input_item_details(kind, existing=None):
    """
    Ask the user for all details of an item and return them as a dictionary.
    If 'existing' is given (when updating), the old values are shown and
    the user can press Enter to keep them.
    """
    word = "lost" if kind == "lost" else "found"
    print_subheader("Enter item details  (fields marked * are required)")
    if existing is None:
        info("If you do not know the brand or colour, just press Enter.")
        existing = {}          # empty dictionary: no old values to show

    # old values (or None when reporting a new item)
    old = {}
    for field in FIELDNAMES:
        old[field] = existing.get(field)

    details = {}
    details["item_name"] = get_text("* Item name (e.g. Wireless Earphones)",
                                    max_length=40, default=old["item_name"])
    details["category"] = choose_from_list("* Category", CATEGORIES, default=old["category"])

    brand = get_text("  Brand", required=False, max_length=30, default=old["brand"])
    details["brand"] = "Unknown" if is_missing(brand) else brand

    item_colour = get_text("  Colour", required=False, max_length=30, default=old["colour"])
    details["colour"] = "Unknown" if is_missing(item_colour) else item_colour

    details["location"] = get_text(f"* Location where it was {word}",
                                   max_length=50, default=old["location"])
    details["date"] = get_date(f"* Date it was {word}", default=old["date"])

    while True:
        description = get_text("* Description", max_length=200, default=old["description"])
        if len(description.split()) >= 3:
            break
        error("Please describe the item in at least 3 words.")
    details["description"] = description

    features = get_text("  Distinctive features (scratches, stickers, marks...)",
                        required=False, max_length=150, default=old["features"])
    details["features"] = "" if is_missing(features) else features

    details["contact"] = get_contact("* Contact (10-digit phone or email)",
                                     default=old["contact"])
    return details


def display_summary(record):
    """Show one record's details in a neat block."""
    labels = [("ID", "item_id"), ("Item name", "item_name"), ("Category", "category"),
              ("Brand", "brand"), ("Colour", "colour"), ("Location", "location"),
              ("Date", "date"), ("Description", "description"),
              ("Features", "features"), ("Contact", "contact")]
    print_line("-")
    for label, field in labels:
        value = record.get(field, "") or "-"
        print(f"  {label:<13}: {value}")
    print(f"  {'Status':<13}: {status_label(record.get('status', STATUS_OPEN))}")
    if record.get("matched_with"):
        print(f"  {'Matched with':<13}: {record['matched_with']}")
    if record.get("reported_on"):
        print(f"  {'Reported on':<13}: {record['reported_on']}")
    print_line("-")


# ======================================================================
# REPORTING NEW ITEMS
# ======================================================================

def report_item(kind):
    """
    Register a new lost or found item.
    Returns the new ID if saved, otherwise None.
    """
    title = "Report a Lost Item" if kind == "lost" else "Report a Found Item"
    print_header(title)

    records = load_records(FILES[kind])
    new_id = generate_id(records, PREFIXES[kind])
    info(f"New {kind} item ID will be: {new_id}")

    details = input_item_details(kind)
    record = {"item_id": new_id}
    record.update(details)
    record["status"] = STATUS_OPEN
    record["matched_with"] = ""
    record["reported_on"] = datetime.now().strftime("%d-%m-%Y")

    print()
    info("Please check the details:")
    display_summary(record)
    if not get_yes_no("Save this report?"):
        warning("Report cancelled. Nothing was saved.")
        return None

    records.append(record)
    if save_records(FILES[kind], records):
        success(f"{kind.capitalize()} item saved with ID {new_id}.")
        return new_id
    return None


# ======================================================================
# MANAGING EXISTING RECORDS
# ======================================================================

def ask_for_record():
    """
    Ask for an item ID (L... or F...) and return (record, records, kind).
    Returns (None, None, None) if the ID is not found.
    """
    item_id = get_text("Enter the item ID (e.g. L001 or F004)", max_length=10).upper()
    kind = kind_from_id(item_id)
    if kind is None:
        error("IDs start with L (lost) or F (found).")
        return None, None, None
    records = load_records(FILES[kind])
    record = find_record(records, item_id)
    if record is None:
        error(f"No record found with ID {item_id}.")
        return None, None, None
    return record, records, kind


def update_record():
    print_subheader("Update a record")
    record, records, kind = ask_for_record()
    if record is None:
        return
    display_summary(record)
    info("Press Enter to keep the current value of any field.")
    new_details = input_item_details(kind, existing=record)
    record.update(new_details)
    if save_records(FILES[kind], records):
        success(f"Record {record['item_id']} updated.")


def delete_record():
    print_subheader("Delete a record")
    record, records, kind = ask_for_record()
    if record is None:
        return
    display_summary(record)
    if not get_yes_no(colour("Are you sure you want to permanently delete this record?", "red")):
        warning("Delete cancelled.")
        return

    records.remove(record)
    if save_records(FILES[kind], records):
        success(f"Record {record['item_id']} deleted.")
        # If another record was linked to this one, remove the link.
        linked_id = record.get("matched_with", "")
        if linked_id:
            other_kind = kind_from_id(linked_id)
            if other_kind is not None:
                other_records = load_records(FILES[other_kind])
                other = find_record(other_records, linked_id)
                if other is not None:
                    other["matched_with"] = ""
                    save_records(FILES[other_kind], other_records)
                    info(f"Link removed from {linked_id}.")


def mark_resolved():
    """Mark a record as Resolved (returned to owner), optionally linking a pair."""
    print_subheader("Mark a record as resolved / returned")
    record, records, kind = ask_for_record()
    if record is None:
        return
    if record["status"] == STATUS_RESOLVED:
        warning(f"{record['item_id']} is already resolved.")
        if get_yes_no("Re-open it instead?"):
            record["status"] = STATUS_OPEN
            if save_records(FILES[kind], records):
                success(f"{record['item_id']} is open again.")
        return

    other_kind = "found" if kind == "lost" else "lost"
    other_records = load_records(FILES[other_kind])
    other = None
    if get_yes_no(f"Was it matched with a {other_kind} item?"):
        other_id = get_text(f"Enter the {other_kind} item ID", max_length=10).upper()
        other = find_record(other_records, other_id)
        if other is None:
            error(f"No {other_kind} item with ID {other_id}. Nothing changed.")
            return
        if other["status"] == STATUS_RESOLVED:
            error(f"{other_id} is already resolved. Nothing changed.")
            return

    record["status"] = STATUS_RESOLVED
    if other is not None:
        record["matched_with"] = other["item_id"]
        other["status"] = STATUS_RESOLVED
        other["matched_with"] = record["item_id"]

    if save_records(FILES[kind], records):
        if other is not None:
            save_records(FILES[other_kind], other_records)
            success(f"{record['item_id']} and {other['item_id']} marked as resolved.")
        else:
            success(f"{record['item_id']} marked as resolved.")


def manage_records_menu():
    """Sub-menu for updating, deleting and resolving records."""
    while True:
        print_header("Manage Records")
        print("  1. Update a record")
        print("  2. Delete a record")
        print("  3. Mark as resolved / returned (or re-open)")
        print("  4. Back to main menu")
        choice = get_menu_choice("\nEnter your choice", 1, 4)
        if choice == 1:
            update_record()
        elif choice == 2:
            delete_record()
        elif choice == 3:
            mark_resolved()
        else:
            return
