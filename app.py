"""
CPEN60 Final Project - Parking Lot Manager (web version)
BSCpE 2-1 Group 4

Run this file to start the app:
    python app.py

Then open http://127.0.0.1:5000
"""

import json
import math
import os
import time
from datetime import datetime, timedelta, timezone

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from campus import (BOUNDARY, BOUNDS, BUILDINGS, CAMPUS_LOTS, CENTER, GATE, GATE_OUT, ONE_WAY_ROADS,
                    LOT_LABELS, RIVER, ROADS, ROAD_POINTS, SHOPS)
from parking import ParkingSystem, VEHICLE_TYPES, compute_fee
from test_cases import run_all

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cpen60-group4-secret")

# Paste the Google Form link here once the form is made.
# The Feedback button only shows up when this is not empty.
app.config["FEEDBACK_URL"] = os.environ.get("FEEDBACK_URL", "")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")
USERS_FILE = os.path.join(BASE_DIR, "users.json")

system = ParkingSystem(DATA_FILE)
if len(system.lots) == 0:
    system.seed()

# The outline and size of each lot, in meters, straight from campus.py.
LOT_SHAPES = {}
LOT_SIZES = {}
for item in CAMPUS_LOTS:
    LOT_SHAPES[item["id"]] = item["points"]
    LOT_SIZES[item["id"]] = (item["w"], item["h"])

# Philippines is UTC+8 and has no daylight saving time.
PH_TIME = timezone(timedelta(hours=8))


# ---------------------------------------------------------------------
# Small formatting helpers
# ---------------------------------------------------------------------
def to_ph_time(timestamp):
    return datetime.fromtimestamp(timestamp, PH_TIME)


def format_time(timestamp):
    text = to_ph_time(timestamp).strftime("%I:%M %p")
    if text.startswith("0"):
        text = text[1:]
    return text


def format_date(timestamp):
    return to_ph_time(timestamp).strftime("%b %d, %Y")


def format_datetime(timestamp):
    return format_date(timestamp) + ", " + format_time(timestamp)


def format_duration(minutes):
    minutes = int(minutes)
    if minutes < 0:
        minutes = 0

    hours = minutes // 60
    rest = minutes % 60

    if hours > 0 and rest > 0:
        return str(hours) + "h " + str(rest) + "m"
    if hours > 0:
        return str(hours) + "h"
    return str(rest) + "m"


def format_money(value):
    return "PHP " + str(int(value))


def format_fee(value):
    # Free lots show "Free" instead of a zero amount.
    if int(value) <= 0:
        return "Free"
    return format_money(value)


def vehicle_word(vehicle_type):
    if vehicle_type == "Motorcycle":
        return "Motorcycles"
    return "Cars"


def lot_allows_text(lot):
    if len(lot.allows) == len(VEHICLE_TYPES):
        return "Cars + Motorcycles"
    words = []
    for vehicle_type in lot.allows:
        words.append(vehicle_word(vehicle_type))
    return " + ".join(words)


# These are used inside the templates: {{ vehicle.entry_time|clock }}
app.add_template_filter(format_time, "clock")
app.add_template_filter(format_date, "date")
app.add_template_filter(format_datetime, "datetime")
app.add_template_filter(format_duration, "duration")
app.add_template_filter(format_money, "money")
app.add_template_filter(format_fee, "fee")


# ---------------------------------------------------------------------
# Accounts (stored in users.json, passwords are hashed)
# ---------------------------------------------------------------------
def load_users():
    if not os.path.exists(USERS_FILE):
        users = [
            {
                "username": "student",
                "name": "Student Driver",
                "role": "student",
                "password": generate_password_hash("student123"),
            },
            {
                "username": "owner",
                "name": "Lot Owner",
                "role": "owner",
                "password": generate_password_hash("owner123"),
            },
        ]
        save_users(users)
        return users

    handle = open(USERS_FILE, "r")
    try:
        users = json.load(handle)
    except ValueError:
        users = []
    finally:
        handle.close()

    return users


def save_users(users):
    handle = open(USERS_FILE, "w")
    try:
        json.dump(users, handle, indent=2)
    finally:
        handle.close()


def find_user(username):
    for user in load_users():
        if user["username"] == username:
            return user
    return None


def create_student(name, username, password):
    username = username.strip().lower()

    if len(username) < 3 or len(username) > 20:
        return "Username must be 3 to 20 characters"
    for ch in username:
        if not (ch.isalnum() or ch == "_" or ch == "-"):
            return "Username can only use letters, numbers, _ and -"
    if len(password) < 6:
        return "Password must be at least 6 characters"
    if find_user(username) is not None:
        return "That username is already taken"

    users = load_users()
    users.append(
        {
            "username": username,
            "name": name.strip()[:40],
            "role": "student",
            "password": generate_password_hash(password),
        }
    )
    save_users(users)
    return None


def logged_in():
    return "username" in session


def is_owner():
    return session.get("role") == "owner"


@app.before_request
def require_login():
    if request.endpoint in ("login_page", "register_page", "guest_login", "static"):
        return None
    if not logged_in():
        return redirect(url_for("login_page"))
    return None


def owner_only():
    if not is_owner():
        flash("That page is for the lot owner account.", "err")
        return False
    return True


# ---------------------------------------------------------------------
# Map drawing data (the SVG is in templates/_map.html)
# ---------------------------------------------------------------------
def map_point(lat, lon):
    """Turn a coordinate into meters from the campus centre."""
    x = (lon - CENTER["lon"]) * 111320 * math.cos(math.radians(CENTER["lat"]))
    y = (lat - CENTER["lat"]) * 110540
    return round(x, 1), round(y, 1)


def build_map(selected_lot="", path=None):
    if path is None:
        path = []

    lots = []
    for lot in system.lots:
        x, y = map_point(lot.lat, lot.lon)
        width, height = LOT_SIZES.get(lot.lot_id, (24, 18))
        lots.append(
            {
                "id": lot.lot_id,
                "name": lot.name,
                "x": x,
                "y": y,
                "w": width,
                "h": height,
                "points": LOT_SHAPES.get(lot.lot_id, []),
                "label": LOT_LABELS.get(lot.lot_id, "top"),
                "free": lot.free_count(),
                "capacity": lot.capacity,
                "status": lot.status[1:],
                "rates": dict(lot.rates),
                "allows": lot_allows_text(lot),
                "rate": lot.rates.get("Car", 0),
                "paid": lot.is_paid(),
                "selected": lot.lot_id == selected_lot,
                "on_path": lot.lot_id in path,
                "url": url_for("map_page", lot=lot.lot_id),
            }
        )

    # The highlighted route follows the same road points as the edges.
    path_points = []
    for i in range(len(path) - 1):
        points = ROAD_POINTS.get((path[i], path[i + 1]))
        if points is None:
            first = system.get_lot(path[i])
            second = system.get_lot(path[i + 1])
            if first is None or second is None:
                continue
            points = [(first.lat, first.lon), (second.lat, second.lon)]

        for lat, lon in points:
            x, y = map_point(lat, lon)
            if len(path_points) == 0 or path_points[-1] != [x, y]:
                path_points.append([x, y])

    buildings = []
    for building in BUILDINGS:
        x, y = map_point(building["lat"], building["lon"])
        buildings.append(
            {
                "name": building["name"],
                "label": building.get("label", building["name"]),
                "x": x,
                "y": y,
                "w": building["w"],
                "h": building["h"],
                "major": building["major"],
                "points": building["points"],
            }
        )

    gate_x, gate_y = map_point(GATE["lat"], GATE["lon"])
    out_x, out_y = map_point(GATE_OUT["lat"], GATE_OUT["lon"])
    shops = []
    for shop in SHOPS:
        x, y = map_point(shop["lat"], shop["lon"])
        shops.append({"name": shop["name"], "x": x, "y": y})

    # The roads and the river are already in meters, so they go straight
    # to the map.
    roads = []
    for road in ROADS:
        line = []
        for x, y in road:
            line.append([x, y])
        roads.append(line)

    river = []
    for x, y in RIVER:
        river.append([x, y])

    # Streets you may only drive one way, in the direction the points go.
    oneway = []
    for road in ONE_WAY_ROADS:
        line = []
        for x, y in road:
            line.append([x, y])
        oneway.append(line)

    # The edge of the campus, so the grounds have a real shape.
    boundary = []
    for x, y in BOUNDARY:
        boundary.append([x, y])

    # The map covers this part of the campus, so the view fits it.
    return {
        "lots": lots,
        "buildings": buildings,
        "gate": {"x": gate_x, "y": gate_y, "name": GATE["name"]},
        "gate_out": {"x": out_x, "y": out_y, "name": GATE_OUT["name"]},
        "shops": shops,
        "roads": roads,
        "oneway": oneway,
        "river": river,
        "boundary": boundary,
        "path": path,
        "path_points": path_points,
        "bounds": dict(BOUNDS),
    }


def vehicles_in_lot(lot_id):
    result = []
    for vehicle in system.vehicles.values():
        if vehicle.lot_id == lot_id:
            result.append(vehicle)

    # simple insertion sort by slot number (the list is very short)
    for i in range(1, len(result)):
        current = result[i]
        j = i - 1
        while j >= 0 and result[j].slot_no > current.slot_no:
            result[j + 1] = result[j]
            j -= 1
        result[j + 1] = current

    return result


# ---------------------------------------------------------------------
# Login / register / logout
# ---------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login_page():
    if logged_in():
        return redirect(url_for("map_page"))

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = find_user(username)

        if user is None or not check_password_hash(user["password"], password):
            flash("Wrong username or password.", "err")
        else:
            session["username"] = user["username"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            flash("Welcome, " + user["name"] + ".", "ok")
            return redirect(url_for("map_page"))

    return render_template("login.html")


@app.route("/guest")
def guest_login():
    if logged_in():
        return redirect(url_for("map_page"))

    # A guest can look around the map without making an account.
    session["username"] = "guest"
    session["name"] = "Guest"
    session["role"] = "guest"
    flash("You are browsing as a guest.", "ok")
    return redirect(url_for("map_page"))


@app.route("/register", methods=["GET", "POST"])
def register_page():
    if logged_in():
        return redirect(url_for("map_page"))

    if request.method == "POST":
        name = request.form.get("name", "")
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if name.strip() == "":
            flash("Please enter your name.", "err")
        elif password != confirm:
            flash("The two passwords do not match.", "err")
        else:
            error = create_student(name, username, password)
            if error is None:
                session["username"] = username.strip().lower()
                session["name"] = name.strip()[:40]
                session["role"] = "student"
                flash("Account created. Welcome!", "ok")
                return redirect(url_for("map_page"))
            flash(error, "err")

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "ok")
    return redirect(url_for("login_page"))


# ---------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------
@app.route("/")
def map_page():
    selected = request.args.get("lot", "")
    lot_info = None

    if selected != "":
        lot = system.get_lot(selected)
        if lot is None:
            flash("Unknown lot", "err")
        else:
            lot_info = {
                "lot": lot,
                "allows": lot_allows_text(lot),
                "parked": vehicles_in_lot(lot.lot_id),
            }

    return render_template(
        "map.html",
        map_data=build_map(selected),
        stats=system.stats(),
        lot_info=lot_info,
        log=system.log[-6:],
    )


@app.route("/gate")
def gate_page():
    return render_template(
        "gate.html",
        lots=system.lots,
        types=VEHICLE_TYPES,
        log=list(reversed(system.log)),
    )


@app.route("/gate/enter", methods=["POST"])
def gate_enter():
    plate = request.form.get("plate", "")
    vehicle_type = request.form.get("vehicle_type", "")
    lot_id = request.form.get("lot_id", "")

    result = system.park(plate, vehicle_type, lot_id)

    if result["ok"]:
        vehicle = result["vehicle"]
        flash(
            "Parked " + vehicle.plate + " at " + vehicle.lot_id
            + " slot " + str(vehicle.slot_no) + ".",
            "ok",
        )
    else:
        flash(result["error"], "err")

    return redirect(url_for("gate_page"))


@app.route("/gate/exit", methods=["POST"])
def gate_exit():
    plate = request.form.get("plate", "")
    result = system.release(plate)

    if result["ok"]:
        vehicle = result["vehicle"]
        if result["fee"] > 0:
            fee_text = (
                ". Fee: " + format_money(result["fee"])
                + " (" + str(result["hours"]) + " hour/s)."
            )
        else:
            fee_text = ". No fee, this lot is free."
        flash(
            vehicle.plate + " left " + vehicle.lot_id + " slot " + str(vehicle.slot_no)
            + fee_text,
            "ok",
        )
    else:
        flash(result["error"], "err")

    return redirect(url_for("gate_page"))


@app.route("/search")
def search_page():
    plate = request.args.get("plate", "")
    vehicle = None
    details = None

    if plate.strip() != "":
        vehicle = system.search(plate)
        if vehicle is None:
            flash("Vehicle not found", "err")
        else:
            lot = system.get_lot(vehicle.lot_id)
            rate = 0
            if lot is not None:
                rate = lot.rate_for(vehicle.vehicle_type)

            now = time.time()
            fee, hours, minutes = compute_fee(rate, vehicle.entry_time, now)

            details = {
                "duration": format_duration(minutes),
                "fee_now": fee,
                "rate": rate,
            }

    return render_template(
        "search.html",
        plate=plate,
        vehicle=vehicle,
        details=details,
    )


@app.route("/nearest")
def nearest_page():
    start = request.args.get("start", "")
    vehicle_type = request.args.get("vehicle_type", "Car")

    if vehicle_type not in VEHICLE_TYPES:
        vehicle_type = "Car"

    result = None
    error = None

    free_lots = []
    for lot in system.lots:
        if vehicle_type in lot.allows and lot.free_count() > 0:
            free_lots.append({"lot": lot, "distance": None})

    if start != "":
        result, error = system.nearest(start, vehicle_type)
        if error is not None:
            flash(error, "err")

    path = []
    selected = ""
    path_names = []
    start_lot = system.get_lot(start) if start != "" else None

    if result is not None:
        path = result["path"]
        selected = result["lot_id"]
        for lot_id in path:
            lot = system.get_lot(lot_id)
            if lot is not None:
                path_names.append(lot.name)

    return render_template(
        "nearest.html",
        lots=system.lots,
        start=start,
        start_lot=start_lot,
        vehicle_type=vehicle_type,
        types=VEHICLE_TYPES,
        result=result,
        path_names=path_names,
        free_lots=free_lots,
        map_data=build_map(selected, path),
    )


@app.route("/route")
def route_page():
    start = request.args.get("from", "")
    end = request.args.get("to", "")

    result = None
    path = []
    path_names = []

    if start != "" and end != "":
        if system.get_lot(start) is None or system.get_lot(end) is None:
            flash("Pick two lots from the list.", "err")
        elif start == end:
            flash("Pick two different lots.", "err")
        else:
            result = system.graph.route(start, end)
            if result is None:
                flash("No road connects those two lots.", "err")
            else:
                path = result["path"]
                for lot_id in path:
                    lot = system.get_lot(lot_id)
                    if lot is not None:
                        path_names.append(lot.name)

    return render_template(
        "route.html",
        lots=system.lots,
        start=start,
        end=end,
        result=result,
        path_names=path_names,
        map_data=build_map(end, path),
    )


@app.route("/reports")
def reports_page():
    if not owner_only():
        return redirect(url_for("map_page"))

    sort_key = request.args.get("key", "entry")
    if sort_key != "duration":
        sort_key = "entry"

    now = time.time()
    vehicles = system.sort_vehicles(sort_key, now)

    rows = []
    for vehicle in vehicles:
        rows.append(
            {
                "vehicle": vehicle,
                "duration": format_duration((now - vehicle.entry_time) / 60),
            }
        )

    return render_template(
        "reports.html",
        rows=rows,
        sort_key=sort_key,
    )


@app.route("/admin")
def admin_page():
    if not owner_only():
        return redirect(url_for("map_page"))
    return render_template("admin.html", lots=system.lots, types=VEHICLE_TYPES)


@app.route("/admin/add-lot", methods=["POST"])
def admin_add_lot():
    if not owner_only():
        return redirect(url_for("map_page"))

    allows = request.form.getlist("allows")
    if len(allows) == 0:
        allows = list(VEHICLE_TYPES)

    error = system.add_lot(
        request.form.get("lot_id", ""),
        request.form.get("name", ""),
        request.form.get("capacity", "0"),
        request.form.get("lat", "14.1979"),
        request.form.get("lon", "120.8809"),
        {"Car": 0, "Motorcycle": 0},
        allows,
    )

    if error is None:
        flash("Lot added. New lots are free until you set a rate.", "ok")
    else:
        flash(error, "err")

    return redirect(url_for("admin_page"))


@app.route("/admin/add-road", methods=["POST"])
def admin_add_road():
    if not owner_only():
        return redirect(url_for("map_page"))

    error = system.add_road(
        request.form.get("lot_a", ""),
        request.form.get("lot_b", ""),
        request.form.get("distance", "0"),
    )

    if error is None:
        flash("Road added.", "ok")
    else:
        flash(error, "err")

    return redirect(url_for("admin_page"))


@app.route("/admin/rates", methods=["POST"])
def admin_rates():
    if not owner_only():
        return redirect(url_for("map_page"))

    lot_id = request.form.get("lot_id", "")
    rates = {}
    for vehicle_type in VEHICLE_TYPES:
        rates[vehicle_type] = request.form.get("rate_" + vehicle_type, "0")

    error = system.set_rates(lot_id, rates)

    if error is None:
        flash("Rates updated.", "ok")
    else:
        flash(error, "err")

    return redirect(url_for("admin_page"))


@app.route("/admin/clear", methods=["POST"])
def admin_clear():
    if not owner_only():
        return redirect(url_for("map_page"))

    system.clear_vehicles()
    flash("All vehicles were removed.", "ok")
    return redirect(url_for("admin_page"))


@app.route("/admin/reset", methods=["POST"])
def admin_reset():
    if not owner_only():
        return redirect(url_for("map_page"))

    system.reset()
    flash("Demo data restored.", "ok")
    return redirect(url_for("admin_page"))


@app.route("/structures")
def structures_page():
    if not owner_only():
        return redirect(url_for("map_page"))

    adjacency = []
    for lot in system.lots:
        neighbors = system.graph.neighbors(lot.lot_id)
        text = ""
        for i in range(len(neighbors)):
            if i > 0:
                text += ", "
            text += neighbors[i][0] + " (" + str(neighbors[i][1]) + " m)"
        adjacency.append({"lot_id": lot.lot_id, "neighbors": text})

    return render_template(
        "structures.html",
        hash_table=system.vehicles,
        lots=system.lots,
        adjacency=adjacency,
        edges=system.graph.edges(),
    )


@app.route("/trace")
def trace_page():
    if not owner_only():
        return redirect(url_for("map_page"))
    return render_template("trace.html", steps=run_trace())


@app.route("/tests")
def tests_page():
    if not owner_only():
        return redirect(url_for("map_page"))

    results = None
    passed = 0

    if request.args.get("run", "") == "1":
        results = run_all()
        for item in results:
            if item["passed"]:
                passed += 1

    return render_template(
        "tests.html",
        results=results,
        passed=passed,
        total=len(results) if results is not None else 0,
    )


# Small JSON endpoint so the map colors can refresh without a page reload.
@app.route("/api/state")
def api_state():
    lots = []
    for lot in system.lots:
        lots.append(
            {
                "id": lot.lot_id,
                "lat": lot.lat,
                "lon": lot.lon,
                "free": lot.free_count(),
                "allows": lot.allows,
                "status": lot.status[1:],
            }
        )

    return {"stats": system.stats(), "lots": lots}


# Called by the "Use my location" button.
# ---------------------------------------------------------------------
# Section 12.1 operation trace (used by /trace)
# ---------------------------------------------------------------------
def at_time(hour, minute):
    today = datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0)
    return today.timestamp()


def run_trace():
    demo = ParkingSystem()
    demo.add_lot("A", "Lot A", 3, 14.1980, 120.8810)

    steps = []

    def snapshot():
        lot = demo.get_lot("A")
        hash_rows = []
        for vehicle in demo.vehicles.values():
            hash_rows.append(vehicle.plate + " -> slot " + str(vehicle.slot_no))
        hash_rows.sort()

        return {
            "heap": lot.free_slots.items(),
            "status": lot.status[1:],
            "hash": hash_rows,
        }

    def add_step(operation, argument, result):
        steps.append(
            {
                "n": len(steps),
                "operation": operation,
                "argument": argument,
                "result": result,
                "state": snapshot(),
            }
        )

    add_step("Initial state", "Lot A, 3 slots", "None")

    result = demo.park("ABC 1234", "Car", "A", at_time(8, 0))
    add_step("Park", "ABC 1234, Car, 08:00", "Slot " + str(result["slot_no"]))

    result = demo.park("MNO 5678", "Motorcycle", "A", at_time(8, 10))
    add_step("Park", "MNO 5678, Motorcycle, 08:10", "Slot " + str(result["slot_no"]))

    result = demo.park("ABC 1234", "Car", "A", at_time(8, 15))
    add_step("Park", "ABC 1234 again", result["error"])

    result = demo.park("DEF 2468", "Car", "A", at_time(8, 20))
    add_step("Park", "DEF 2468, Car, 08:20", "Slot " + str(result["slot_no"]))

    result = demo.park("GHI 1357", "Car", "A", at_time(8, 30))
    add_step("Park", "GHI 1357, Car, 08:30", result["error"])

    result = demo.release("ABC 1234", at_time(10, 0))
    add_step("Release", "ABC 1234, exit 10:00", "Fee PHP " + str(result["fee"]))

    result = demo.park("JKL 9753", "Motorcycle", "A", at_time(10, 15))
    add_step("Park", "JKL 9753, Motorcycle, 10:15", "Slot " + str(result["slot_no"]) + " (reused)")

    return steps


if __name__ == "__main__":
    app.run(debug=True)
