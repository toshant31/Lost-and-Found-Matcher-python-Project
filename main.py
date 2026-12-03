"""
main.py
-------
Starting point of the Lost & Found Matcher.
Run it with:   python main.py

It shows the main menu and calls the functions of the three modules:
  Module 1 - data_manager.py     (reporting and managing records)
  Module 2 - matching_engine.py  (the weighted matching algorithm)
  Module 3 - reports.py          (matching results, search, statistics)
"""

import data_manager as dm
import matching_engine as me
import reports
from utils import (print_header, colour, success, error, warning, info,
                   get_menu_choice, get_yes_no, pause)


def show_main_menu():
    print_header("Lost & Found Matcher")
    lost_items = dm.load_records(dm.LOST_FILE, show_warnings=False)
    found_items = dm.load_records(dm.FOUND_FILE, show_warnings=False)
    print(colour(f"  Records: {len(lost_items)} lost | {len(found_items)} found", "blue"))
    print()
    print("  1. Report Lost Item")
    print("  2. Report Found Item")
    print("  3. Find Potential Matches")
    print("  4. Search Records")
    print("  5. View All Records")
    print("  6. Manage Records")
    print("  7. Generate Reports")
    print("  8. How the Matching Score Works")
    print("  9. Exit")


def explain_algorithm():
    """Show users how the match score is calculated."""
    print_header("How the Matching Score Works")
    print("Each lost item is compared with each found item, attribute by attribute.")
    print("Every attribute gets a similarity from 0.00 (different) to 1.00 (same).\n")
    print("  Match Score = Sum of (Attribute Weight x Attribute Similarity)\n")
    print(f"  {'Attribute':<14}{'Weight':>7}   How it is compared")
    print("  " + "-" * 60)
    rules = {
        "category": "exact match = 1, different = 0",
        "location": "same words = 1, similar names = partial, different = low",
        "brand": "exact = 1, minor spelling difference = partial, else 0",
        "colour": "exact = 1, 'grey'='gray', 'navy blue'~'blue', else 0",
        "date": "same day = 1, 1 day = 0.67, 2 days = 0.33, more = 0",
        "description": "difflib similarity + shared words (synonyms handled)",
    }
    for attribute in me.WEIGHTS:
        print(f"  {attribute.capitalize():<14}{me.WEIGHTS[attribute]:>6}%   {rules[attribute]}")
    print("  " + "-" * 60)
    print(f"  {'Total':<14}{sum(me.WEIGHTS.values()):>6}%\n")
    print("Confidence levels:")
    print("  90-100% VERY HIGH | 75-89% HIGH | 50-74% MODERATE | below 50% LOW\n")
    info("Missing details (e.g. brand 'Unknown') earn 0 points, so a score is never")
    info("inflated by guesswork. A high score means the reports are SIMILAR - it does")
    info("not prove ownership.")


def main():
    # Safety checks before starting
    if not me.check_weights():
        error("The weights in matching_engine.py do not add up to 100. Please fix them.")
        return
    if not dm.ensure_data_files():
        return

    while True:
        show_main_menu()
        choice = get_menu_choice("\nEnter your choice", 1, 9)

        if choice == 1:
            new_id = dm.report_item("lost")
            if new_id is not None and get_yes_no("Look for matches for this item now?"):
                reports.find_matches_menu(new_id)
        elif choice == 2:
            dm.report_item("found")
        elif choice == 3:
            reports.find_matches_menu()
        elif choice == 4:
            reports.search_records_menu()
        elif choice == 5:
            reports.view_all_records()
        elif choice == 6:
            dm.manage_records_menu()
            continue                    # the sub-menu has its own Back option
        elif choice == 7:
            reports.generate_report()
        elif choice == 8:
            explain_algorithm()
        else:
            success("Thank you for using Lost & Found Matcher. Goodbye!")
            break
        pause()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        warning("Program closed by the user (Ctrl+C).")
    except EOFError:
        print()
        warning("Input ended. Program closed.")
