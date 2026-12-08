"""
CPEN60 - Data Structures and Algorithm Analysis
Final Project: Parking Lot Manager - Map and Slot Finder

BSCpE 2-1  Group 4
  Salazar, John Rex G.
  Garcia, Aldine Czar A.
  Estoya, Hyeujie T.

This file contains the data structures we made for the project:
  - HashTable (separate chaining) for the parked vehicles
  - MinHeap (one per lot) for the free slot numbers
  - Graph (adjacency list) for the lots and the roads
  - merge_sort for the reports

We did not use Python's dict/heapq/sorted for these because the
project is about showing how the structures actually work.
"""

import json
import math
import time

from campus import CAMPUS_LOTS, ROAD_PATHS

VEHICLE_TYPES = ["Car", "Motorcycle"]
DEFAULT_RATES = {"Car": 20, "Motorcycle": 10}

FREE = 0
TAKEN = 1


# ---------------------------------------------------------------------
# Hash table
# ---------------------------------------------------------------------
class HashTable:
    """Separate chaining. Every bucket is a list of [key, value] pairs."""

    def __init__(self, capacity=17):
        self.capacity = capacity
        self.buckets = []
        for i in range(capacity):
            self.buckets.append([])
        self.count = 0

    def hash(self, key):
        # Simple polynomial hash based on the characters of the plate.
        # We do not use hash() because it changes every time Python runs.
        total = 0
        for ch in key:
            total = (total * 131 + ord(ch)) % 1000003
        return total % self.capacity

    def put(self, key, value):
        index = self.hash(key)
        bucket = self.buckets[index]

        # if the key is already there, just replace the value
        for item in bucket:
            if item[0] == key:
                item[1] = value
                return

        bucket.append([key, value])
        self.count += 1

        # keep the chains short
        if self.count / self.capacity > 0.75:
            self.resize(self.capacity * 2 + 1)

    def get(self, key):
        index = self.hash(key)
        for item in self.buckets[index]:
            if item[0] == key:
                return item[1]
        return None

    def delete(self, key):
        index = self.hash(key)
        bucket = self.buckets[index]
        for i in range(len(bucket)):
            if bucket[i][0] == key:
                bucket.pop(i)
                self.count -= 1
                return True
        return False

    def contains(self, key):
        return self.get(key) is not None

    def values(self):
        result = []
        for bucket in self.buckets:
            for item in bucket:
                result.append(item[1])
        return result

    def keys(self):
        result = []
        for bucket in self.buckets:
            for item in bucket:
                result.append(item[0])
        return result

    def bucket_keys(self):
        """Just the keys in each bucket, for the structures page."""
        result = []
        for bucket in self.buckets:
            keys = []
            for item in bucket:
                keys.append(item[0])
            result.append(keys)
        return result

    def load_factor(self):
        return self.count / self.capacity

    def resize(self, new_capacity):
        old_items = []
        for bucket in self.buckets:
            for item in bucket:
                old_items.append(item)

        self.capacity = new_capacity
        self.buckets = []
        for i in range(new_capacity):
            self.buckets.append([])
        self.count = 0

        for item in old_items:
            self.put(item[0], item[1])


# ---------------------------------------------------------------------
# Min-heap
# ---------------------------------------------------------------------
class MinHeap:
    """Binary min-heap on a list. Index 0 is the smallest item."""

    def __init__(self):
        self.data = []

    def size(self):
        return len(self.data)

    def is_empty(self):
        return len(self.data) == 0

    def peek(self):
        if len(self.data) == 0:
            return None
        return self.data[0]

    def insert(self, value):
        self.data.append(value)
        i = len(self.data) - 1

        # sift up
        while i > 0:
            parent = (i - 1) // 2
            if self.data[parent] > self.data[i]:
                self.data[parent], self.data[i] = self.data[i], self.data[parent]
                i = parent
            else:
                break

    def extract_min(self):
        if len(self.data) == 0:
            return None

        smallest = self.data[0]
        last = self.data.pop()

        if len(self.data) > 0:
            self.data[0] = last
            i = 0

            # sift down
            while True:
                left = 2 * i + 1
                right = 2 * i + 2
                smallest_index = i

                if left < len(self.data) and self.data[left] < self.data[smallest_index]:
                    smallest_index = left
                if right < len(self.data) and self.data[right] < self.data[smallest_index]:
                    smallest_index = right

                if smallest_index == i:
                    break

                self.data[i], self.data[smallest_index] = self.data[smallest_index], self.data[i]
                i = smallest_index

        return smallest

    def items(self):
        return list(self.data)


# ---------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------
class Graph:
    """Adjacency list of lots. adj[lot_id] = [(neighbor, distance), ...]"""

    def __init__(self):
        self.adj = {}

    def add_lot(self, lot_id):
        if lot_id not in self.adj:
            self.adj[lot_id] = []

    def remove_lot(self, lot_id):
        if lot_id in self.adj:
            del self.adj[lot_id]
        for neighbors in self.adj.values():
            i = 0
            while i < len(neighbors):
                if neighbors[i][0] == lot_id:
                    neighbors.pop(i)
                else:
                    i += 1

    def add_road(self, lot_a, lot_b, distance):
        self.add_lot(lot_a)
        self.add_lot(lot_b)
        self.adj[lot_a].append((lot_b, distance))
        self.adj[lot_b].append((lot_a, distance))

    def remove_road(self, lot_a, lot_b):
        if lot_a in self.adj:
            keep = []
            for pair in self.adj[lot_a]:
                if pair[0] != lot_b:
                    keep.append(pair)
            self.adj[lot_a] = keep
        if lot_b in self.adj:
            keep = []
            for pair in self.adj[lot_b]:
                if pair[0] != lot_a:
                    keep.append(pair)
            self.adj[lot_b] = keep

    def has_road(self, lot_a, lot_b):
        if lot_a not in self.adj:
            return False
        for neighbor, distance in self.adj[lot_a]:
            if neighbor == lot_b:
                return True
        return False

    def neighbors(self, lot_id):
        if lot_id not in self.adj:
            return []
        return list(self.adj[lot_id])

    def edges(self):
        # returns every road once (A-B but not B-A)
        result = []
        seen = []
        for lot_a in self.adj:
            for lot_b, distance in self.adj[lot_a]:
                pair = [lot_a, lot_b]
                pair.sort()
                key = pair[0] + "|" + pair[1]
                if key not in seen:
                    seen.append(key)
                    result.append((pair[0], pair[1], distance))
        return result

    def dijkstra(self, start, lots, vehicle_type=None, skip_start=False):
        """Find the nearest lot that still has a free slot.

        If vehicle_type is given, lots that do not accept that type are
        skipped. If skip_start is True the lot the driver is already in is
        not offered back to them, so the answer is a lot with a real route
        to it. Returns a dict with lot_id, path and distance, or None if
        every reachable lot is full or not allowed.
        """
        if start not in self.adj:
            return None

        # dist[] and prev[] like in the pseudocode
        dist = {}
        prev = {}
        for lot_id in self.adj:
            dist[lot_id] = float("inf")
            prev[lot_id] = None
        dist[start] = 0

        queue = MinHeap()
        queue.insert((0, start))

        while not queue.is_empty():
            current_dist, lot_id = queue.extract_min()

            # skip old entries that were replaced by a shorter distance
            if current_dist > dist[lot_id]:
                continue

            # stop at the first lot with a free slot
            lot = lots[lot_id]
            allowed = vehicle_type is None or vehicle_type in lot.allows
            if skip_start and lot_id == start:
                allowed = False
            if lot.free_count() > 0 and allowed:
                path = []
                node = lot_id
                while node is not None:
                    path.append(node)
                    node = prev[node]
                path.reverse()
                return {"lot_id": lot_id, "path": path, "distance": current_dist}

            for neighbor, distance in self.adj[lot_id]:
                new_dist = current_dist + distance
                if new_dist < dist[neighbor]:
                    dist[neighbor] = new_dist
                    prev[neighbor] = lot_id
                    queue.insert((new_dist, neighbor))

        return None

    def route(self, start, end):
        """Shortest road path between two lots, even if the end lot is full.

        This is the same Dijkstra as above, but it stops when it reaches the
        lot the driver asked for instead of the first lot with a free slot.
        """
        if start not in self.adj or end not in self.adj:
            return None

        dist = {}
        prev = {}
        for lot_id in self.adj:
            dist[lot_id] = float("inf")
            prev[lot_id] = None
        dist[start] = 0

        queue = MinHeap()
        queue.insert((0, start))

        while not queue.is_empty():
            current_dist, lot_id = queue.extract_min()

            if current_dist > dist[lot_id]:
                continue

            if lot_id == end:
                path = []
                node = end
                while node is not None:
                    path.append(node)
                    node = prev[node]
                path.reverse()
                return {"lot_id": end, "path": path, "distance": current_dist}

            for neighbor, distance in self.adj[lot_id]:
                new_dist = current_dist + distance
                if new_dist < dist[neighbor]:
                    dist[neighbor] = new_dist
                    prev[neighbor] = lot_id
                    queue.insert((new_dist, neighbor))

        return None


# ---------------------------------------------------------------------
# Merge sort
# ---------------------------------------------------------------------
def merge_sort(items, key):
    """Stable merge sort. Returns a new list sorted by key(item)."""
    if len(items) <= 1:
        return list(items)

    middle = len(items) // 2
    left = merge_sort(items[:middle], key)
    right = merge_sort(items[middle:], key)
    return merge(left, right, key)


def merge(left, right, key):
    result = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1

    while i < len(left):
        result.append(left[i])
        i += 1

    while j < len(right):
        result.append(right[j])
        j += 1

    return result


# ---------------------------------------------------------------------
# Validation and fees
# ---------------------------------------------------------------------
def clean_plate(text):
    if text is None:
        return ""
    text = text.strip().upper()
    return " ".join(text.split())


def plate_ok(plate):
    # 3 letters then 3 or 4 digits, with an optional space or dash
    if len(plate) < 6 or len(plate) > 8:
        return False

    letters = plate[0:3]
    for ch in letters:
        if ch < "A" or ch > "Z":
            return False

    rest = plate[3:]
    if rest.startswith(" ") or rest.startswith("-"):
        rest = rest[1:]

    if len(rest) != 3 and len(rest) != 4:
        return False

    for ch in rest:
        if ch < "0" or ch > "9":
            return False

    return True


def demo_plate(number):
    """Unique plate for the demo data: A + two letters + four digits."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return ("A" + letters[number % 26] + letters[(number // 26) % 26]
            + " " + str(1000 + number))


def compute_fee(rate, entry_time, exit_time):
    """Rate per hour, rounded up, minimum of one hour."""
    seconds = exit_time - entry_time
    if seconds < 0:
        seconds = 0

    minutes = int(seconds // 60)
    hours = int(math.ceil(seconds / 3600.0))
    if hours < 1:
        hours = 1

    return hours * rate, hours, minutes


def distance_between(lat1, lon1, lat2, lon2):
    """Straight-line distance in meters between two coordinates."""
    earth_radius = 6371000.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (math.sin(delta_phi / 2) ** 2
         + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2)
    c = 2 * math.asin(math.sqrt(a))

    return int(round(earth_radius * c))


# ---------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------
class Vehicle:
    """One parked vehicle. This is what we store in the hash table."""

    def __init__(self, plate, vehicle_type, lot_id, slot_no, entry_time):
        self.plate = plate
        self.vehicle_type = vehicle_type
        self.lot_id = lot_id
        self.slot_no = slot_no
        self.entry_time = entry_time

    def to_dict(self):
        return {
            "plate": self.plate,
            "vehicle_type": self.vehicle_type,
            "lot_id": self.lot_id,
            "slot_no": self.slot_no,
            "entry_time": self.entry_time,
        }

    @staticmethod
    def from_dict(data):
        return Vehicle(
            data["plate"],
            data["vehicle_type"],
            data["lot_id"],
            int(data["slot_no"]),
            float(data["entry_time"]),
        )


class Lot:
    """A lot has a fixed slot array, a heap of free slot numbers and fees.

    allows = the vehicle types that may park here (cars only, motorcycles
    only, or both).
    """

    def __init__(self, lot_id, name, capacity, lat, lon, rates=None, allows=None):
        self.lot_id = lot_id
        self.name = name
        self.capacity = int(capacity)
        self.lat = float(lat)
        self.lon = float(lon)

        if rates is None:
            self.rates = dict(DEFAULT_RATES)
        else:
            self.rates = dict(rates)

        if allows is None:
            self.allows = list(VEHICLE_TYPES)
        else:
            self.allows = list(allows)

        # status[1..capacity], 0 = free, 1 = taken
        # index 0 is not used so that the slot number is the index
        self.status = [FREE] * (self.capacity + 1)

        self.free_slots = MinHeap()
        for number in range(1, self.capacity + 1):
            self.free_slots.insert(number)

    def free_count(self):
        return self.free_slots.size()

    def taken_count(self):
        return self.capacity - self.free_count()

    def take_slot(self, slot_no):
        self.status[slot_no] = TAKEN

    def free_slot(self, slot_no):
        self.status[slot_no] = FREE
        self.free_slots.insert(slot_no)

    def rate_for(self, vehicle_type):
        if vehicle_type in self.rates:
            return self.rates[vehicle_type]
        return 0

    def is_paid(self):
        # A lot charges only if at least one vehicle type has a rate above 0.
        for vehicle_type in self.rates:
            if self.rates[vehicle_type] > 0:
                return True
        return False

    def to_dict(self):
        return {
            "lot_id": self.lot_id,
            "name": self.name,
            "capacity": self.capacity,
            "lat": self.lat,
            "lon": self.lon,
            "rates": self.rates,
            "allows": self.allows,
            "status": self.status[1:],
        }

    @staticmethod
    def from_dict(data):
        lot = Lot(
            data["lot_id"],
            data["name"],
            data["capacity"],
            data["lat"],
            data["lon"],
            data["rates"],
            data.get("allows", VEHICLE_TYPES),
        )

        status = data.get("status", [])
        lot.status = [FREE] * (lot.capacity + 1)
        lot.free_slots = MinHeap()

        for i in range(lot.capacity):
            value = 0
            if i < len(status):
                value = status[i]
            if value == TAKEN:
                lot.status[i + 1] = TAKEN
            else:
                lot.status[i + 1] = FREE
                lot.free_slots.insert(i + 1)

        return lot


# ---------------------------------------------------------------------
# The system itself
# ---------------------------------------------------------------------
class ParkingSystem:
    def __init__(self, data_file=None):
        self.lots = []
        self.graph = Graph()
        self.vehicles = HashTable()
        self.log = []
        self.data_file = data_file

        if data_file is not None:
            self.load()

    # -- lookups -------------------------------------------------------
    def get_lot(self, lot_id):
        for lot in self.lots:
            if lot.lot_id == lot_id:
                return lot
        return None

    def lot_ids(self):
        result = []
        for lot in self.lots:
            result.append(lot.lot_id)
        return result

    def parked_count(self):
        return self.vehicles.count

    def total_slots(self):
        total = 0
        for lot in self.lots:
            total += lot.capacity
        return total

    def total_free(self):
        total = 0
        for lot in self.lots:
            total += lot.free_count()
        return total

    def stats(self):
        return {
            "lots": len(self.lots),
            "slots": self.total_slots(),
            "free": self.total_free(),
            "parked": self.parked_count(),
        }

    def add_log(self, kind, text):
        self.log.append({"kind": kind, "text": text, "time": time.time()})
        if len(self.log) > 12:
            self.log.pop(0)

    # -- admin ---------------------------------------------------------
    def add_lot(self, lot_id, name, capacity, lat, lon, rates=None, allows=None):
        lot_id = lot_id.strip().upper()

        if lot_id == "":
            return "Lot id is required"
        if self.get_lot(lot_id) is not None:
            return "Lot already exists"

        try:
            capacity = int(capacity)
            lat = float(lat)
            lon = float(lon)
        except ValueError:
            return "Capacity and coordinates must be numbers"

        if capacity < 1 or capacity > 60:
            return "Capacity must be 1 to 60"
        if lat < -90 or lat > 90:
            return "Latitude must be between -90 and 90"
        if lon < -180 or lon > 180:
            return "Longitude must be between -180 and 180"

        lot = Lot(lot_id, name.strip(), capacity, lat, lon, rates, allows)
        self.lots.append(lot)
        self.graph.add_lot(lot_id)
        self.add_log("admin", "Lot " + lot_id + " added with " + str(capacity) + " slots")
        self.save()
        return None

    def add_road(self, lot_a, lot_b, distance=None):
        lot_a = lot_a.strip().upper()
        lot_b = lot_b.strip().upper()

        first = self.get_lot(lot_a)
        second = self.get_lot(lot_b)

        if first is None or second is None:
            return "Both lots must exist"
        if lot_a == lot_b:
            return "A road needs two different lots"
        if self.graph.has_road(lot_a, lot_b):
            return "Road already exists"

        if distance is None:
            # campus roads use the real distance between the two lots
            distance = distance_between(first.lat, first.lon, second.lat, second.lon)
        else:
            try:
                distance = int(distance)
            except ValueError:
                return "Distance must be a number"

        if distance <= 0:
            return "Distance must be greater than 0"

        self.graph.add_road(lot_a, lot_b, distance)
        self.add_log("admin", "Road " + lot_a + " - " + lot_b + " (" + str(distance) + " m) added")
        self.save()
        return None

    def set_rates(self, lot_id, rates):
        lot = self.get_lot(lot_id)
        if lot is None:
            return "Unknown lot"

        for vehicle_type in VEHICLE_TYPES:
            if vehicle_type not in rates:
                continue
            try:
                value = int(rates[vehicle_type])
            except ValueError:
                return "Rates must be whole numbers"
            if value < 0:
                return "Rates cannot be negative"
            lot.rates[vehicle_type] = value

        self.add_log("admin", "Rates updated for lot " + lot_id)
        self.save()
        return None

    def clear_vehicles(self):
        self.vehicles = HashTable()
        for lot in self.lots:
            lot.status = [FREE] * (lot.capacity + 1)
            lot.free_slots = MinHeap()
            for number in range(1, lot.capacity + 1):
                lot.free_slots.insert(number)
        self.add_log("admin", "All vehicles were removed")
        self.save()

    # -- FR-2 / FR-3: park ---------------------------------------------
    def park(self, plate, vehicle_type, lot_id, entry_time=None):
        plate = clean_plate(plate)

        if plate == "" or not plate_ok(plate) or vehicle_type not in VEHICLE_TYPES:
            self.add_log("error", "Entry rejected: Invalid input")
            return {"ok": False, "error": "Invalid input"}

        lot = self.get_lot(lot_id)
        if lot is None:
            self.add_log("error", "Entry rejected: Unknown lot")
            return {"ok": False, "error": "Unknown lot"}

        if vehicle_type not in lot.allows:
            self.add_log("error", "Entry rejected for " + plate + ": Vehicle type not allowed here")
            return {"ok": False, "error": "Vehicle type not allowed in this lot"}

        if self.vehicles.contains(plate):
            self.add_log("error", "Entry rejected for " + plate + ": Duplicate plate")
            return {"ok": False, "error": "Duplicate plate"}

        if lot.free_slots.is_empty():
            self.add_log("error", "Entry rejected for " + plate + ": Lot is full")
            return {"ok": False, "error": "Lot is full"}

        # the smallest free slot number is the one we assign
        slot_no = lot.free_slots.extract_min()
        lot.take_slot(slot_no)

        if entry_time is None:
            entry_time = time.time()

        vehicle = Vehicle(plate, vehicle_type, lot.lot_id, slot_no, entry_time)
        self.vehicles.put(plate, vehicle)

        self.add_log(
            "enter",
            plate + " (" + vehicle_type + ") parked at " + lot.lot_id + " slot " + str(slot_no),
        )
        self.save()
        return {"ok": True, "slot_no": slot_no, "vehicle": vehicle}

    # -- FR-4: release -------------------------------------------------
    def release(self, plate, exit_time=None):
        plate = clean_plate(plate)
        vehicle = self.vehicles.get(plate)

        if vehicle is None:
            self.add_log("error", "Exit rejected for " + plate + ": Vehicle not found")
            return {"ok": False, "error": "Vehicle not found"}

        if exit_time is None:
            exit_time = time.time()

        if exit_time < vehicle.entry_time:
            self.add_log("error", "Exit rejected for " + plate + ": Invalid exit time")
            return {"ok": False, "error": "Invalid exit time"}

        lot = self.get_lot(vehicle.lot_id)
        rate = 0
        if lot is not None:
            rate = lot.rate_for(vehicle.vehicle_type)

        fee, hours, minutes = compute_fee(rate, vehicle.entry_time, exit_time)

        if lot is not None:
            lot.free_slot(vehicle.slot_no)

        self.vehicles.delete(plate)
        if fee > 0:
            self.add_log(
                "exit",
                plate + " left " + vehicle.lot_id + " slot " + str(vehicle.slot_no)
                + ", fee PHP " + str(fee),
            )
        else:
            self.add_log(
                "exit",
                plate + " left " + vehicle.lot_id + " slot " + str(vehicle.slot_no)
                + ", no fee (free lot)",
            )
        self.save()

        return {
            "ok": True,
            "fee": fee,
            "paid": fee > 0,
            "hours": hours,
            "minutes": minutes,
            "vehicle": vehicle,
            "exit_time": exit_time,
        }

    # -- FR-5: search --------------------------------------------------
    def search(self, plate):
        plate = clean_plate(plate)
        if plate == "":
            return None
        return self.vehicles.get(plate)

    # -- FR-6: nearest lot ---------------------------------------------
    def nearest(self, start, vehicle_type=None, skip_start=False):
        if self.get_lot(start) is None:
            return None, "Unknown lot"

        lots_by_id = {}
        for lot in self.lots:
            lots_by_id[lot.lot_id] = lot

        result = self.graph.dijkstra(start, lots_by_id, vehicle_type, skip_start)
        if result is None:
            return None, "No lot with free space"

        result["lot"] = lots_by_id[result["lot_id"]]
        return result, None

    # -- FR-7: reports -------------------------------------------------
    def sort_vehicles(self, sort_key="entry", now=None):
        if now is None:
            now = time.time()

        vehicles = self.vehicles.values()

        if sort_key == "duration":
            return merge_sort(vehicles, lambda v: now - v.entry_time)

        return merge_sort(vehicles, lambda v: v.entry_time)

    # -- save / load ---------------------------------------------------
    def save(self):
        if self.data_file is None:
            return

        data = {"lots": [], "roads": [], "vehicles": []}

        for lot in self.lots:
            data["lots"].append(lot.to_dict())

        for lot_a, lot_b, distance in self.graph.edges():
            data["roads"].append({"a": lot_a, "b": lot_b, "distance": distance})

        for vehicle in self.vehicles.values():
            data["vehicles"].append(vehicle.to_dict())

        handle = open(self.data_file, "w")
        try:
            json.dump(data, handle, indent=2)
        finally:
            handle.close()

    def load(self):
        try:
            handle = open(self.data_file, "r")
        except OSError:
            return False

        try:
            data = json.load(handle)
        except ValueError:
            return False
        finally:
            handle.close()

        self.lots = []
        try:
            for item in data.get("lots", []):
                self.lots.append(Lot.from_dict(item))
        except KeyError:
            # an old data file from before the map change
            self.lots = []
            return False

        self.graph = Graph()
        for lot in self.lots:
            self.graph.add_lot(lot.lot_id)
        for road in data.get("roads", []):
            self.graph.add_road(road["a"], road["b"], road["distance"])

        self.vehicles = HashTable()
        for item in data.get("vehicles", []):
            vehicle = Vehicle.from_dict(item)
            self.vehicles.put(vehicle.plate, vehicle)

        return len(self.lots) > 0

    # -- demo data -----------------------------------------------------
    def seed(self):
        # CvSU Main Campus lots (see campus.py)
        for item in CAMPUS_LOTS:
            self.add_lot(
                item["id"],
                item["name"],
                item["capacity"],
                item["lat"],
                item["lon"],
                item.get("rates"),
                item["allows"],
            )

        # Campus roads, taken from OpenStreetMap (see campus.py). The
        # distance is the length along the road, not a straight line.
        for lot_a, lot_b, distance, points in ROAD_PATHS:
            self.add_road(lot_a, lot_b, distance)

        now = time.time()

        # Fill a few lots so the map shows a mix of full and free slots.
        for i in range(21):
            self.park(demo_plate(i), "Car", "ADM", now - (6.0 - i * 0.2) * 3600)

        for i in range(20):
            self.park(demo_plate(30 + i), "Motorcycle", "LIB",
                      now - (5.0 - i * 0.15) * 3600)

        for i in range(8):
            self.park(demo_plate(60 + i), "Car", "MALL",
                      now - (1.6 - i * 0.05) * 3600)

        self.log = []
        self.save()

    def reset(self):
        self.lots = []
        self.graph = Graph()
        self.vehicles = HashTable()
        self.log = []
        self.seed()
