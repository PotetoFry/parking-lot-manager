"""
Test cases TC-01 to TC-11 from the proposal (section 13).

Run from the terminal:
    python test_cases.py

The same tests are also used by the /tests page of the web app.
"""

import time

from parking import ParkingSystem


def demo_system():
    """The 4 lots and 5 roads from the proposal, with no vehicles yet."""
    system = ParkingSystem()

    system.add_lot("A", "Lot A", 3, 14.1980, 120.8800)
    system.add_lot("B", "Lot B", 4, 14.1982, 120.8806)
    system.add_lot("C", "Lot C", 2, 14.1974, 120.8796)
    system.add_lot("D", "Lot D", 3, 14.1972, 120.8809)

    system.add_road("A", "B", 120)
    system.add_road("B", "D", 140)
    system.add_road("A", "C", 200)
    system.add_road("C", "D", 90)
    system.add_road("B", "C", 300)

    return system


def fill_lot(system, lot_id):
    """Park cars until the lot is full. Returns the plates used."""
    plates = []
    counter = 1000

    while system.get_lot(lot_id).free_count() > 0:
        plate = "AAA " + str(counter)
        counter += 1
        result = system.park(plate, "Car", lot_id)
        if result["ok"]:
            plates.append(plate)

    return plates


# ---------------------------------------------------------------------
# TC-01  FR-1  Lot details on the map
# ---------------------------------------------------------------------
def tc01():
    system = demo_system()
    lot = system.get_lot("A")

    passed = lot.free_count() == 3 and lot.status[1:] == [0, 0, 0] and len(lot.rates) == 3

    expected = "Lot A: 3 free slots, all slots free, rates for 3 vehicle types"
    actual = (
        "Lot A: " + str(lot.free_count()) + " free slots, status " + str(lot.status[1:])
        + ", rates for " + str(len(lot.rates)) + " types"
    )
    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-02  FR-2  Duplicate plate
# ---------------------------------------------------------------------
def tc02():
    system = demo_system()
    system.park("ABC 1234", "Car", "A")
    result = system.park("ABC 1234", "Car", "B")

    passed = (
        result["ok"] is False
        and result["error"] == "Duplicate plate"
        and system.get_lot("A").free_count() == 2
        and system.get_lot("B").free_count() == 4
    )

    expected = 'Entry rejected with "Duplicate plate"; no slot is taken'
    actual = 'Entry returned "' + str(result["error"]) + '"; Lot A has '
    actual += str(system.get_lot("A").free_count()) + " free, Lot B has "
    actual += str(system.get_lot("B").free_count()) + " free"
    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-03  FR-2  Blank plate and undefined vehicle type
# ---------------------------------------------------------------------
def tc03():
    system = demo_system()
    first = system.park("", "Motorcycle", "A")
    second = system.park("ABC 1234", "Spaceship", "A")

    passed = (
        first["ok"] is False
        and first["error"] == "Invalid input"
        and second["ok"] is False
        and second["error"] == "Invalid input"
    )

    expected = 'Both entries rejected with "Invalid input"'
    actual = 'Blank plate: "' + str(first["error"]) + '", bad type: "' + str(second["error"]) + '"'
    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-04  FR-3  Slots are assigned 1, 2, 3
# ---------------------------------------------------------------------
def tc04():
    system = demo_system()
    slots = []
    for plate in ["ABC 1234", "MNO 5678", "DEF 2468"]:
        result = system.park(plate, "Car", "A")
        slots.append(result["slot_no"])

    passed = slots == [1, 2, 3]

    expected = "Slots 1, 2 and 3 are assigned in that order"
    actual = "Slots assigned: " + str(slots)
    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-05  FR-8  Full lot
# ---------------------------------------------------------------------
def tc05():
    system = demo_system()
    fill_lot(system, "A")
    before = system.vehicles.count

    result = system.park("GHI 1357", "Car", "A")

    passed = (
        result["ok"] is False
        and result["error"] == "Lot is full"
        and system.vehicles.count == before
    )

    expected = '"Lot is full" is returned; hash table is unchanged'
    actual = '"' + str(result["error"]) + '"; ' + str(system.vehicles.count) + " vehicles still parked"
    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-06  FR-4  Release and fee, freed slot reused
# ---------------------------------------------------------------------
def tc06():
    system = demo_system()
    start = time.time()

    system.park("ABC 1234", "Car", "A", start)
    result = system.release("ABC 1234", start + 2 * 3600)
    next_result = system.park("MNO 5678", "Car", "A", start + 3 * 3600)

    passed = (
        result["ok"] is True
        and result["fee"] == 40
        and next_result["slot_no"] == 1
    )

    expected = "Fee PHP 40 for 2 hours; slot 1 goes back to the heap and is assigned next"
    actual = (
        "Fee PHP " + str(result["fee"]) + " for " + str(result["hours"]) + " hour/s; "
        + "next vehicle got slot " + str(next_result["slot_no"])
    )
    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-07  FR-5  Search by plate
# ---------------------------------------------------------------------
def tc07():
    system = demo_system()
    system.park("ABC 1234", "Car", "B")

    found = system.search("ABC 1234")
    missing = system.search("NOP 0000")

    passed = (
        found is not None
        and found.lot_id == "B"
        and found.slot_no == 1
        and missing is None
    )

    expected = "Lot B slot 1 for the parked plate; \"Vehicle not found\" for the unknown plate"
    if found is None:
        actual = "Parked plate was not found"
    else:
        actual = "Found at " + found.lot_id + " slot " + str(found.slot_no)
        if missing is None:
            actual += "; unknown plate returned nothing (Vehicle not found)"
        else:
            actual += "; unknown plate was found (wrong)"

    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-08  FR-6  Nearest lot with free space
# ---------------------------------------------------------------------
def tc08():
    system = demo_system()
    fill_lot(system, "A")

    result, error = system.nearest("A")

    passed = (
        error is None
        and result is not None
        and result["lot_id"] == "B"
        and result["path"] == ["A", "B"]
        and result["distance"] == 120
        and result["lot"].free_count() > 0
    )

    expected = "Nearest lot is B through A-B, 120 m"
    if error is not None:
        actual = error
    else:
        actual = (
            "Nearest lot is " + result["lot_id"] + " through "
            + "-".join(result["path"]) + ", " + str(result["distance"]) + " m"
        )

    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-09  FR-7  Merge sort by entry time and duration
# ---------------------------------------------------------------------
def tc09():
    system = demo_system()
    now = time.time()

    # plate, how many seconds ago it entered
    system.park("BBB 2001", "Car", "B", now - 3600)
    system.park("BBB 2002", "Car", "B", now - 3000)
    system.park("BBB 2003", "Car", "B", now - 3300)
    system.park("BBB 2004", "Car", "B", now - 2700)

    by_entry = []
    for vehicle in system.sort_vehicles("entry", now):
        by_entry.append(vehicle.plate)

    by_duration = []
    for vehicle in system.sort_vehicles("duration", now):
        by_duration.append(vehicle.plate)

    expected_entry = ["BBB 2001", "BBB 2003", "BBB 2002", "BBB 2004"]
    expected_duration = ["BBB 2004", "BBB 2002", "BBB 2003", "BBB 2001"]

    passed = by_entry == expected_entry and by_duration == expected_duration

    expected = "Entry: " + str(expected_entry) + " / Duration: " + str(expected_duration)
    actual = "Entry: " + str(by_entry) + " / Duration: " + str(by_duration)
    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-10  FR-7  Sort when nothing is parked
# ---------------------------------------------------------------------
def tc10():
    system = demo_system()
    vehicles = system.sort_vehicles("entry")

    passed = vehicles == []

    expected = "Empty list, no error"
    actual = "Returned " + str(len(vehicles)) + " vehicles"
    return passed, expected, actual


# ---------------------------------------------------------------------
# TC-11  FR-6  Nearest lot when every lot is full
# ---------------------------------------------------------------------
def tc11():
    system = demo_system()
    for lot in system.lots:
        fill_lot(system, lot.lot_id)

    result, error = system.nearest("A")

    passed = result is None and error == "No lot with free space"

    expected = '"No lot with free space" is returned'
    actual = '"' + str(error) + '"'
    return passed, expected, actual


TESTS = [
    ("TC-01", "FR-1", "Lot details on the map", tc01),
    ("TC-02", "FR-2", "Duplicate plate", tc02),
    ("TC-03", "FR-2", "Blank plate and bad type", tc03),
    ("TC-04", "FR-3", "Slots 1, 2, 3 in order", tc04),
    ("TC-05", "FR-8", "Full lot", tc05),
    ("TC-06", "FR-4", "Fee and freed slot", tc06),
    ("TC-07", "FR-5", "Search by plate", tc07),
    ("TC-08", "FR-6", "Nearest lot with free space", tc08),
    ("TC-09", "FR-7", "Merge sort by entry and duration", tc09),
    ("TC-10", "FR-7", "Sort when nothing is parked", tc10),
    ("TC-11", "FR-6", "Nearest lot when all are full", tc11),
]


def run_all():
    results = []

    for test_id, requirement, title, function in TESTS:
        try:
            passed, expected, actual = function()
        except Exception as error:
            passed = False
            expected = "Test runs without an error"
            actual = "Error: " + str(error)

        results.append(
            {
                "id": test_id,
                "fr": requirement,
                "title": title,
                "expected": expected,
                "actual": actual,
                "passed": passed,
            }
        )

    return results


if __name__ == "__main__":
    results = run_all()
    passed = 0

    for item in results:
        if item["passed"]:
            status = "PASS"
            passed += 1
        else:
            status = "FAIL"

        print(item["id"] + "  " + status + "  " + item["title"])
        if not item["passed"]:
            print("        expected: " + item["expected"])
            print("        actual:   " + item["actual"])

    print("")
    print(str(passed) + "/" + str(len(results)) + " tests passed")
