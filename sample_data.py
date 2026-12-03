"""
sample_data.py
--------------
Creates realistic sample records for demonstration and testing.

Run it with:   python sample_data.py
It REPLACES the contents of data/lost_items.csv and data/found_items.csv
with the sample records below, and clears data/match_results.csv.
Use it before a demo to start from a known, clean state.

Test situations covered by this data:
  L001 -> F004 exact match, F012 different wording / 1 day apart, F009 weak
  L002 -> F001 brand spelling mistake ("Miltn"), 1 day apart
  L003 -> F002 two days apart, F010 different brand
  L004 -> F005 "Grey" vs "Gray", location words in a different order
  L005 -> F006 brand missing on both reports (score is honestly lower)
  L006 -> F007 same item type but a different brand (Dell vs HP)
  L007 -> no found item matches (no potential matches)
  L008 -> F008 more than two days apart, F013 different brand and place
  L009 -> F011 ID card (no brand), very similar otherwise
  L010 -> F015 "Navy Blue" vs "Blue", "hoodie" vs "hooded sweatshirt"
  L011 / F016 already resolved (returned to owner)
  F003, F014 have no lost report (nobody has reported them lost)
"""

import csv
from data_manager import LOST_FILE, FOUND_FILE, MATCH_FILE, FIELDNAMES, MATCH_FIELDNAMES, \
    ensure_data_files

SAMPLE_LOST = [
    {"item_id": "L001", "item_name": "Wireless Earphones", "category": "Electronics",
     "brand": "boAt", "colour": "Black", "location": "Central Library", "date": "10-11-2026",
     "description": "Black boAt Airdopes wireless earbuds in a charging case",
     "features": "Small scratch on the case lid and a star sticker",
     "contact": "9876500001", "status": "Open", "matched_with": "", "reported_on": "10-11-2026"},
    {"item_id": "L002", "item_name": "Water Bottle", "category": "Water Bottles",
     "brand": "Milton", "colour": "Blue", "location": "Sports Ground", "date": "05-11-2026",
     "description": "Steel water bottle of 1 litre with a blue cap",
     "features": "Initials RK scratched near the bottom",
     "contact": "9876500002", "status": "Open", "matched_with": "", "reported_on": "05-11-2026"},
    {"item_id": "L003", "item_name": "Leather Wallet", "category": "Wallets & Purses",
     "brand": "Woodland", "colour": "Brown", "location": "Main Canteen", "date": "12-11-2026",
     "description": "Brown leather wallet with college ID card and some cash",
     "features": "Torn stitching on one corner",
     "contact": "rk.student@example.com", "status": "Open", "matched_with": "",
     "reported_on": "12-11-2026"},
    {"item_id": "L004", "item_name": "Scientific Calculator", "category": "Electronics",
     "brand": "Casio", "colour": "Grey", "location": "Room 204 Academic Block",
     "date": "15-11-2026", "description": "Casio fx-991ES scientific calculator with cover",
     "features": "Name written on the back with a marker",
     "contact": "9876500004", "status": "Open", "matched_with": "", "reported_on": "15-11-2026"},
    {"item_id": "L005", "item_name": "Bunch of Keys", "category": "Keys",
     "brand": "Unknown", "colour": "Silver", "location": "Parking Area Gate 2",
     "date": "18-11-2026", "description": "Bunch of 3 keys including a bike key",
     "features": "Red Pulsar keychain",
     "contact": "9876500005", "status": "Open", "matched_with": "", "reported_on": "18-11-2026"},
    {"item_id": "L006", "item_name": "Laptop Charger", "category": "Electronics",
     "brand": "Dell", "colour": "Black", "location": "Computer Lab 3", "date": "20-11-2026",
     "description": "65W laptop charger with a round pin and power cable",
     "features": "White tape wrapped near the plug",
     "contact": "9876500006", "status": "Open", "matched_with": "", "reported_on": "20-11-2026"},
    {"item_id": "L007", "item_name": "Silver Ring", "category": "Jewellery & Accessories",
     "brand": "Unknown", "colour": "Silver", "location": "Girls Hostel Block B",
     "date": "08-11-2026", "description": "Thin silver ring with a small blue stone",
     "features": "Engraved letter A inside",
     "contact": "9876500007", "status": "Open", "matched_with": "", "reported_on": "08-11-2026"},
    {"item_id": "L008", "item_name": "Backpack", "category": "Bags",
     "brand": "Wildcraft", "colour": "Black", "location": "Bus Stop near Main Gate",
     "date": "21-11-2026", "description": "Black backpack with laptop compartment containing notebooks",
     "features": "Broken zip on the front pocket",
     "contact": "9876500008", "status": "Open", "matched_with": "", "reported_on": "21-11-2026"},
    {"item_id": "L009", "item_name": "Student ID Card", "category": "ID Cards & Documents",
     "brand": "N/A", "colour": "Blue", "location": "Auditorium", "date": "22-11-2026",
     "description": "College ID card of a first year mechanical student on a blue lanyard",
     "features": "Lanyard has the college logo",
     "contact": "9876500009", "status": "Open", "matched_with": "", "reported_on": "22-11-2026"},
    {"item_id": "L010", "item_name": "Hoodie", "category": "Clothing",
     "brand": "Puma", "colour": "Navy Blue", "location": "Gym", "date": "16-11-2026",
     "description": "Navy blue Puma hoodie size M with front pocket",
     "features": "Paint stain on the left sleeve",
     "contact": "9876500010", "status": "Open", "matched_with": "", "reported_on": "16-11-2026"},
    {"item_id": "L011", "item_name": "Spectacles", "category": "Spectacles",
     "brand": "Lenskart", "colour": "Black", "location": "Seminar Hall", "date": "03-11-2026",
     "description": "Black frame spectacles in a hard case",
     "features": "Case has a blue stripe",
     "contact": "9876500011", "status": "Resolved", "matched_with": "F016",
     "reported_on": "03-11-2026"},
]

SAMPLE_FOUND = [
    {"item_id": "F001", "item_name": "Steel Bottle", "category": "Water Bottles",
     "brand": "Miltn", "colour": "Blue", "location": "Sports Ground Pavilion",
     "date": "06-11-2026", "description": "Steel bottle 1 litre with blue cap",
     "features": "Letters RK scratched at the bottom",
     "contact": "9876511001", "status": "Open", "matched_with": "", "reported_on": "06-11-2026"},
    {"item_id": "F002", "item_name": "Wallet", "category": "Wallets & Purses",
     "brand": "Woodland", "colour": "Brown", "location": "Canteen", "date": "14-11-2026",
     "description": "Brown leather wallet containing an ID card",
     "features": "Stitching torn at a corner",
     "contact": "9876511002", "status": "Open", "matched_with": "", "reported_on": "14-11-2026"},
    {"item_id": "F003", "item_name": "Mobile Phone", "category": "Electronics",
     "brand": "Samsung", "colour": "Black", "location": "Main Canteen", "date": "23-11-2026",
     "description": "Samsung Galaxy smartphone with cracked screen guard",
     "features": "Transparent back cover",
     "contact": "9876511003", "status": "Open", "matched_with": "", "reported_on": "23-11-2026"},
    {"item_id": "F004", "item_name": "Wireless Earphones", "category": "Electronics",
     "brand": "boAt", "colour": "Black", "location": "Central Library 2nd Floor",
     "date": "10-11-2026", "description": "boAt Airdopes black wireless earphones with charging case",
     "features": "Star sticker on the case and a scratch on the lid",
     "contact": "9876511004", "status": "Open", "matched_with": "", "reported_on": "10-11-2026"},
    {"item_id": "F005", "item_name": "Calculator", "category": "Electronics",
     "brand": "Casio", "colour": "Gray", "location": "Academic Block Room 204",
     "date": "15-11-2026", "description": "Casio fx-991ES scientific calculator in a cover",
     "features": "Name written on back in marker",
     "contact": "9876511005", "status": "Open", "matched_with": "", "reported_on": "15-11-2026"},
    {"item_id": "F006", "item_name": "Keys", "category": "Keys",
     "brand": "", "colour": "Silver", "location": "Parking Gate 2", "date": "18-11-2026",
     "description": "Three keys with a bike key on a red key chain",
     "features": "Pulsar logo on the keychain",
     "contact": "9876511006", "status": "Open", "matched_with": "", "reported_on": "18-11-2026"},
    {"item_id": "F007", "item_name": "Laptop Charger", "category": "Electronics",
     "brand": "HP", "colour": "Black", "location": "Computer Lab 3", "date": "20-11-2026",
     "description": "HP laptop charger with a blue tip pin",
     "features": "No marks",
     "contact": "9876511007", "status": "Open", "matched_with": "", "reported_on": "20-11-2026"},
    {"item_id": "F008", "item_name": "Black Bag", "category": "Bags",
     "brand": "Wildcraft", "colour": "Black", "location": "Main Gate Bus Stop",
     "date": "24-11-2026", "description": "Black rucksack with a laptop section and notebooks inside",
     "features": "Front pocket zip is broken",
     "contact": "9876511008", "status": "Open", "matched_with": "", "reported_on": "24-11-2026"},
    {"item_id": "F009", "item_name": "Earphones", "category": "Electronics",
     "brand": "Unknown", "colour": "Black", "location": "Canteen", "date": "12-11-2026",
     "description": "Black earphones found on a table",
     "features": "",
     "contact": "9876511009", "status": "Open", "matched_with": "", "reported_on": "12-11-2026"},
    {"item_id": "F010", "item_name": "Wallet", "category": "Wallets & Purses",
     "brand": "Wildcraft", "colour": "Brown", "location": "Main Canteen", "date": "12-11-2026",
     "description": "Brown fabric wallet with bus pass",
     "features": "Velcro closure",
     "contact": "9876511010", "status": "Open", "matched_with": "", "reported_on": "12-11-2026"},
    {"item_id": "F011", "item_name": "ID Card", "category": "ID Cards & Documents",
     "brand": "", "colour": "Blue", "location": "Main Auditorium", "date": "22-11-2026",
     "description": "College identity card with blue lanyard, mechanical first year",
     "features": "College logo printed on lanyard",
     "contact": "9876511011", "status": "Open", "matched_with": "", "reported_on": "22-11-2026"},
    {"item_id": "F012", "item_name": "Earbuds", "category": "Electronics",
     "brand": "Boat", "colour": "Black", "location": "Library Reading Hall",
     "date": "11-11-2026", "description": "Bluetooth earbuds in a black case",
     "features": "Sticker on case",
     "contact": "9876511012", "status": "Open", "matched_with": "", "reported_on": "11-11-2026"},
    {"item_id": "F013", "item_name": "Trolley Bag", "category": "Bags",
     "brand": "American Tourister", "colour": "Black", "location": "Auditorium",
     "date": "21-11-2026", "description": "Small black cabin trolley bag with wheels",
     "features": "Luggage tag missing",
     "contact": "9876511013", "status": "Open", "matched_with": "", "reported_on": "21-11-2026"},
    {"item_id": "F014", "item_name": "Umbrella", "category": "Other",
     "brand": "Unknown", "colour": "Red", "location": "Block C Corridor", "date": "19-11-2026",
     "description": "Red folding umbrella with wooden handle",
     "features": "",
     "contact": "9876511014", "status": "Open", "matched_with": "", "reported_on": "19-11-2026"},
    {"item_id": "F015", "item_name": "Sweatshirt", "category": "Clothing",
     "brand": "Puma", "colour": "Blue", "location": "Gym Changing Room", "date": "17-11-2026",
     "description": "Dark blue hooded sweatshirt with Puma logo, size M",
     "features": "Paint mark on left sleeve",
     "contact": "9876511015", "status": "Open", "matched_with": "", "reported_on": "17-11-2026"},
    {"item_id": "F016", "item_name": "Spectacles", "category": "Spectacles",
     "brand": "Lenskart", "colour": "Black", "location": "Seminar Hall", "date": "03-11-2026",
     "description": "Black spectacles inside a hard case",
     "features": "Blue stripe on the case",
     "contact": "9876511016", "status": "Resolved", "matched_with": "L011",
     "reported_on": "03-11-2026"},
]


def write_csv(file_path, fieldnames, rows):
    with open(file_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_sample_data():
    """Replace the data files with the sample records."""
    ensure_data_files()
    write_csv(LOST_FILE, FIELDNAMES, SAMPLE_LOST)
    write_csv(FOUND_FILE, FIELDNAMES, SAMPLE_FOUND)
    write_csv(MATCH_FILE, MATCH_FIELDNAMES, [])


if __name__ == "__main__":
    answer = input("This will REPLACE all current records with sample data. Continue? (y/n): ")
    if answer.strip().lower() in ("y", "yes"):
        write_sample_data()
        print(f"Sample data written: {len(SAMPLE_LOST)} lost and {len(SAMPLE_FOUND)} found items.")
    else:
        print("Cancelled. No files were changed.")
