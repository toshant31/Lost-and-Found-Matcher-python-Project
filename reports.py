"""
reports.py   (MODULE 3: SEARCH, RANKING AND REPORTING)
------------------------------------------------------
Responsible for:
  - ranking potential matches (uses the matching engine)
  - displaying match results with percentage bars and explanations
  - searching and filtering records
  - viewing all records in tables
  - generating statistics (the terminal dashboard)
"""

import data_manager as dm
import matching_engine as me
from utils import (print_header, print_subheader, print_line, success, error, warning,
                   info, colour, percentage_bar, confidence_colour, status_label,
                   truncate, get_text, BAR_FULL, get_menu_choice, get_yes_no, normalize_text, is_missing,
                   SCREEN_WIDTH)


# ======================================================================
# RANKING
# ======================================================================

def sort_by_score(matches):
    """
    INSERTION SORT: arrange (found_record, result) pairs from the highest
    score to the lowest. If two scores are equal, the smaller found ID
    comes first, so the order is always the same.
    """
    sorted_list = list(matches)               # work on a copy
    for i in range(1, len(sorted_list)):
        current = sorted_list[i]
        j = i - 1
        # move bigger-scoring items left of 'current'
        while j >= 0 and comes_after(sorted_list[j], current):
            sorted_list[j + 1] = sorted_list[j]
            j = j - 1
        sorted_list[j + 1] = current
    return sorted_list


def comes_after(pair_a, pair_b):
    """True if pair_a should appear AFTER pair_b in the ranked list."""
    score_a = pair_a[1]["score"]
    score_b = pair_b[1]["score"]
    if score_a != score_b:
        return score_a < score_b
    return pair_a[0]["item_id"] > pair_b[0]["item_id"]


def rank_matches(lost_item, found_items, include_resolved=False):
    """
    Compare one lost item with every found item and return a list of
    (found_record, result) pairs ranked from best to worst.
    Resolved found items are skipped unless include_resolved=True.
    """
    matches = []
    for found_item in found_items:
        if found_item["status"] == dm.STATUS_RESOLVED and not include_resolved:
            continue
        result = me.calculate_match_score(lost_item, found_item)
        matches.append((found_item, result))
    return sort_by_score(matches)


# ======================================================================
# DISPLAYING MATCHES
# ======================================================================

def describe_item(record):
    """Short description such as 'Black Wireless Earphones'.
    The colour is added only if it is known and not already in the name."""
    name = record["item_name"]
    item_colour = record["colour"]
    if is_missing(item_colour) or item_colour.lower() in name.lower():
        return name
    return item_colour + " " + name


def display_breakdown(lost_item, found_item, result):
    """Explain, attribute by attribute, how a score was calculated."""
    print_subheader(f"Score breakdown: {lost_item['item_id']} vs {found_item['item_id']}")
    print(f"  {'Attribute':<12}{'Lost':<17}{'Found':<17}{'Sim.':>5} x{'Wt':>3} = {'Pts':>5}")
    print_line("-")
    for row in result["breakdown"]:
        attribute = row["attribute"]
        if attribute == "description":
            lost_value, found_value = "(text)", "(text)"
        else:
            lost_value = lost_item.get(attribute, "")
            found_value = found_item.get(attribute, "")
        if row["similarity"] is None:
            similarity_text = "  -  "
        else:
            similarity_text = f"{row['similarity']:.2f}"
        print(f"  {attribute.capitalize():<12}{truncate(lost_value, 16):<17}"
              f"{truncate(found_value, 16):<17}{similarity_text:>5} x{row['weight']:>3} = "
              f"{row['points']:>5.1f}")
        print(colour(f"  {'':<12}-> {row['note']}", "blue"))
    print_line("-")
    print(f"  {'TOTAL MATCH SCORE':<52}{result['score']:>5.1f}%")
    print(f"  Attributes with usable data: {result['compared']} of {len(me.WEIGHTS)}")
    if result["compared"] < len(me.WEIGHTS):
        warning("Some details were missing, so this score may be lower than it would be "
                "with complete information.")
    for row in result["breakdown"]:
        if row["attribute"] == "category" and row["similarity"] == 0.0:
            warning("The categories are different - treat this match with caution.")


def display_match_list(lost_item, ranked):
    """Show the top matches for a lost item."""
    print_header("Potential Matches")
    print(f"Lost Item ID : {lost_item['item_id']}")
    print(f"Item         : {describe_item(lost_item)}"
          f"  ({lost_item['category']})")
    print(f"Lost at      : {lost_item['location']} on {lost_item['date']}")
    print_line("-")

    shown = []
    for found_item, result in ranked:
        if result["score"] >= me.MIN_SCORE_TO_DISPLAY and len(shown) < me.TOP_N_MATCHES:
            shown.append((found_item, result))

    if len(shown) == 0:
        warning("No potential matches found yet.")
        info(f"No found item scored {me.MIN_SCORE_TO_DISPLAY}% or more. "
             "Please check again when new found items are reported.")
        return shown

    for position, (found_item, result) in enumerate(shown, start=1):
        level = result["confidence"]
        bar = colour(percentage_bar(result["score"]), confidence_colour(level))
        print(f"\n{position}. Found ID: {colour(found_item['item_id'], 'bold')}"
              f"  -  {describe_item(found_item)}")
        print(f"   Match Score: {bar} {result['score']:5.1f}%")
        print(f"   Confidence : {colour(level, confidence_colour(level))}")
        print(f"   Found at   : {found_item['location']} on {found_item['date']}")

    print()
    print_line("=")
    info("Scores show how SIMILAR the reports are. They do not prove ownership -")
    info("always verify the item's distinctive features before returning it.")
    return shown


def find_matches_menu(lost_id=None):
    """Main menu option 3: find and rank matches for a lost item."""
    print_header("Find Potential Matches")
    lost_items = dm.load_lost()
    found_items = dm.load_found()

    if len(lost_items) == 0:
        warning("There are no lost item reports yet.")
        return
    if len(found_items) == 0:
        warning("There are no found item reports to compare with yet.")
        return

    if lost_id is None:
        open_items = [item for item in lost_items if item["status"] == dm.STATUS_OPEN]
        info(f"Open lost items: {', '.join(item['item_id'] for item in open_items) or 'none'}")
        lost_id = get_text("Enter the Lost Item ID (e.g. L001)", max_length=10).upper()

    lost_item = dm.find_record(lost_items, lost_id)
    if lost_item is None:
        error(f"No lost item with ID {lost_id}.")
        return
    if lost_item["status"] == dm.STATUS_RESOLVED:
        warning(f"{lost_id} is already resolved (matched with "
                f"{lost_item['matched_with'] or 'no recorded item'}).")
        if not get_yes_no("Search for matches anyway?"):
            return

    ranked = rank_matches(lost_item, found_items)
    shown = display_match_list(lost_item, ranked)
    if len(shown) == 0:
        return

    dm.save_match_results(lost_item["item_id"], shown)
    success("Results saved to data/match_results.csv")

    # Let the user see exactly how any score was calculated
    while get_yes_no("\nSee the score breakdown for one of these matches?"):
        number = get_menu_choice(f"Match number (1-{len(shown)})", 1, len(shown))
        found_item, result = shown[number - 1]
        display_breakdown(lost_item, found_item, result)


# ======================================================================
# SEARCHING
# ======================================================================

SEARCH_FIELDS = [("Category", "category"), ("Brand", "brand"), ("Colour", "colour"),
                 ("Location", "location"), ("Item ID", "item_id"),
                 ("Keyword (name / description)", "keyword")]


def search_records(records, field, keyword):
    """
    LINEAR SEARCH: return every record whose field contains the keyword
    (not case-sensitive). field='keyword' searches name, description
    and features together.
    """
    keyword = normalize_text(keyword)
    results = []
    if keyword == "":
        return results
    for record in records:
        if field == "keyword":
            text = record["item_name"] + " " + record["description"] + " " + record["features"]
        else:
            text = record.get(field, "")
        if keyword in normalize_text(text):
            results.append(record)
    return results


def search_records_menu():
    """Main menu option 4."""
    print_header("Search Records")
    for number, (label, field) in enumerate(SEARCH_FIELDS, start=1):
        print(f"  {number}. Search by {label}")
    print(f"  {len(SEARCH_FIELDS) + 1}. Back to main menu")
    choice = get_menu_choice("\nEnter your choice", 1, len(SEARCH_FIELDS) + 1)
    if choice == len(SEARCH_FIELDS) + 1:
        return
    label, field = SEARCH_FIELDS[choice - 1]

    if field == "category":
        for number, category in enumerate(dm.CATEGORIES, start=1):
            print(f"  {number:>2}. {category}")
        info("Type a category name (or part of it), e.g. 'elec' or 'bags'.")
    keyword = get_text(f"Enter {label.lower()} to search for", max_length=50)

    lost_results = search_records(dm.load_lost(), field, keyword)
    found_results = search_records(dm.load_found(), field, keyword)

    display_table(lost_results, f"Lost items matching '{keyword}'")
    display_table(found_results, f"Found items matching '{keyword}'")
    total = len(lost_results) + len(found_results)
    if total == 0:
        warning("No records matched your search.")
        return
    success(f"{total} record(s) found.")

    # View one record in full
    while get_yes_no("View a record in full?"):
        item_id = get_text("Enter the ID", max_length=10).upper()
        record = dm.find_record(lost_results + found_results, item_id)
        if record is None:
            error(f"{item_id} is not in these search results.")
        else:
            dm.display_summary(record)


# ======================================================================
# VIEWING RECORDS
# ======================================================================

def display_table(records, title):
    """Print a list of records as an aligned table."""
    print_subheader(f"{title}  ({len(records)})")
    if len(records) == 0:
        print("  (no records)")
        return
    print(f"  {'ID':<6}{'Item':<20}{'Category':<17}{'Colour':<10}{'Location':<18}"
          f"{'Date':<12}Status")
    print("  " + "-" * (SCREEN_WIDTH + 30))
    for record in records:
        print(f"  {record['item_id']:<6}{truncate(record['item_name'], 19):<20}"
              f"{truncate(record['category'], 16):<17}{truncate(record['colour'], 9):<10}"
              f"{truncate(record['location'], 17):<18}{record['date']:<12}"
              f"{status_label(record['status'])}")


def view_all_records():
    """Main menu option 5."""
    print_header("All Records")
    display_table(dm.load_lost(), "LOST ITEMS")
    display_table(dm.load_found(), "FOUND ITEMS")
    if get_yes_no("\nView a record in full?"):
        item_id = get_text("Enter the ID", max_length=10).upper()
        kind = dm.kind_from_id(item_id)
        records = dm.load_lost() if kind == "lost" else dm.load_found()
        record = dm.find_record(records, item_id) if kind else None
        if record is None:
            error(f"No record with ID {item_id}.")
        else:
            dm.display_summary(record)


# ======================================================================
# STATISTICS / REPORTS
# ======================================================================

def count_by_status(records):
    """Return (open_count, resolved_count)."""
    open_count = 0
    resolved_count = 0
    for record in records:
        if record["status"] == dm.STATUS_RESOLVED:
            resolved_count = resolved_count + 1
        else:
            open_count = open_count + 1
    return open_count, resolved_count


def category_frequency(records):
    """
    Count how many reports exist for each category.
    Returns a list of (category, count) sorted from most to least common.
    """
    counts = {}
    for record in records:
        category = record["category"] or "Unspecified"
        counts[category] = counts.get(category, 0) + 1
    pairs = list(counts.items())
    # sort by count (highest first), then alphabetically
    pairs.sort(key=lambda pair: (-pair[1], pair[0]))
    return pairs


def find_potential_matches(lost_items, found_items):
    """
    Compare every OPEN lost item with every OPEN found item.
    Returns a list of (lost_id, found_id, score) for pairs scoring at
    least POTENTIAL_MATCH_THRESHOLD.
    """
    pairs = []
    for lost_item in lost_items:
        if lost_item["status"] == dm.STATUS_RESOLVED:
            continue
        for found_item in found_items:
            if found_item["status"] == dm.STATUS_RESOLVED:
                continue
            result = me.calculate_match_score(lost_item, found_item)
            if result["score"] >= me.POTENTIAL_MATCH_THRESHOLD:
                pairs.append((lost_item["item_id"], found_item["item_id"], result["score"]))
    return pairs


def generate_report():
    """Main menu option 7: the statistics dashboard."""
    print_header("Lost & Found Report")
    lost_items = dm.load_lost()
    found_items = dm.load_found()

    lost_open, lost_resolved = count_by_status(lost_items)
    found_open, found_resolved = count_by_status(found_items)
    potential = find_potential_matches(lost_items, found_items)

    print_subheader("Summary")
    print(f"  {'Total lost items reported':<32}: {len(lost_items)}")
    print(f"  {'Total found items reported':<32}: {len(found_items)}")
    print(f"  {'Lost items  - open / resolved':<32}: {lost_open} / {lost_resolved}")
    print(f"  {'Found items - open / resolved':<32}: {found_open} / {found_resolved}")
    print(f"  {'Potential matches (>= ' + str(me.POTENTIAL_MATCH_THRESHOLD) + '%)':<32}: "
          f"{len(potential)}")

    total = len(lost_items) + len(found_items)
    resolved = lost_resolved + found_resolved
    if total > 0:
        rate = resolved / total * 100
        print(f"  {'Resolution rate':<32}: {percentage_bar(rate, 20)} {rate:.1f}%")

    print_subheader("Most frequently reported categories")
    frequency = category_frequency(lost_items + found_items)
    if len(frequency) == 0:
        print("  (no records)")
    else:
        highest = frequency[0][1]
        for category, count in frequency:
            bar = BAR_FULL * int(round(count / highest * 20))
            print(f"  {category:<24}{bar:<21}{count}")

    if len(potential) > 0:
        print_subheader("Open lost items with potential matches")
        best = {}                       # best score for each lost item
        for lost_id, found_id, score in potential:
            if lost_id not in best or score > best[lost_id][1]:
                best[lost_id] = (found_id, score)
        for lost_id in sorted(best):
            found_id, score = best[lost_id]
            level = me.classify_confidence(score)
            print(f"  {lost_id} -> best: {found_id}  {score:5.1f}%  "
                  f"{colour(level, confidence_colour(level))}")

    unmatched = []
    for lost_item in lost_items:
        if lost_item["status"] == dm.STATUS_OPEN:
            has_match = False
            for lost_id, found_id, score in potential:
                if lost_id == lost_item["item_id"]:
                    has_match = True
            if not has_match:
                unmatched.append(lost_item["item_id"])
    if len(unmatched) > 0:
        print_subheader("Open lost items with no potential match yet")
        print("  " + ", ".join(unmatched))
