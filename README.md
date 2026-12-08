# Parking Lot Manager

CPEN60 final project, BSCpE 2-1 Group 4. A web version of the campus parking
lot manager for the CvSU Main Campus in Indang.

Students look for a free slot on a drawn campus map and get the shortest route
along the real roads. The lot owner sees the reports, the structures and the
test page.

## Run it

```
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000

The first run creates `data.json` (lots, roads, demo vehicles) and `users.json`
(two accounts). Delete either file to start over.

Accounts: `student` / `student123` and `owner` / `owner123`. You can also press
"Continue as guest" on the login page, or register a new student account.

## What is in here

| File | What it does |
| --- | --- |
| `app.py` | Flask routes, login, and the map data the browser draws |
| `parking.py` | Hand-written hash table, min-heap, graph with Dijkstra, merge sort |
| `campus.py` | Map data: buildings, lots, roads, river, gate (generated, see below) |
| `test_cases.py` | The TC-01 to TC-11 test cases |
| `static/map.js` | Draws the map with Leaflet (no map tiles, no picture) |
| `templates/` | Pages |
| `wsgi.py` | Entry point for PythonAnywhere |

## The map

The map is drawn from data, not a photo. `campus.py` stores metres measured from
the middle of the campus, with y pointing up, converted from a 1570x1216 picture
where one pixel is 0.45 m.

`campus.py` is generated - do not edit it by hand. The builders live in the
`_pa/layout_v2` folder outside this repo: `build_layout.py` writes the traced
coordinates, `rotate_buildings.py` turns each building to its angle in the
picture, and `build_campus6.py` writes `campus.py`.
