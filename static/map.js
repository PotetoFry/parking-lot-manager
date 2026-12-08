// Campus map drawn by the app itself (no map tiles).
// Leaflet is only used for panning, zooming and the popups.
// The JSON block from _map.html already has everything in meters.

(function () {
  var container = document.getElementById("campus-map");
  var dataBlock = document.getElementById("map-data");

  if (container === null || dataBlock === null || typeof L === "undefined") {
    return;
  }

  var data = JSON.parse(dataBlock.textContent);
  var b = data.bounds;

  var map = L.map(container, {
    crs: L.CRS.Simple,
    minZoom: -3,
    maxZoom: 3,
    zoomSnap: 0.25,
    scrollWheelZoom: true
  });

  var bounds = [[b.min_y, b.min_x], [b.max_y, b.max_x]];

  // The furthest you can zoom out is the zoom where the whole campus
  // just fits, so the map never shrinks into a little dot.
  function wholeCampusZoom() {
    return map.getBoundsZoom(bounds, false, [10, 10]);
  }

  map.setMinZoom(wholeCampusZoom());
  map.fitBounds(bounds, { padding: [6, 6] });

  window.addEventListener("resize", function () {
    map.setMinZoom(wholeCampusZoom());
  });

  // The campus is drawn, not photographed: the ground, then the campus
  // edge, then the roads, the buildings and the lots on top of it.
  L.rectangle(bounds, {
    color: "#dcdad2",
    weight: 1,
    fillColor: "#f7f6f1",
    fillOpacity: 1
  }).addTo(map);

  if (data.boundary && data.boundary.length > 2) {
    L.polygon(outline(data.boundary), {
      color: "#c6cfb6",
      weight: 1.5,
      fillColor: "#e9efdb",
      fillOpacity: 1
    }).addTo(map);
  }

  // The river runs through the campus, so it goes down before the roads.
  if (data.river && data.river.length > 1) {
    var water = [];
    data.river.forEach(function (point) {
      water.push([point[1], point[0]]);
    });
    L.polyline(water, {
      color: "#8fb4d9",
      weight: 9,
      opacity: 0.95,
      lineCap: "round",
      lineJoin: "round"
    }).addTo(map);
  }

  // The roads arrive as short pieces that start and stop at the junctions.
  // Two pieces that carry on in the same direction are glued back together,
  // so one road is drawn as one line and has no bump in the middle of it.
  function roadKey(point) {
    return point[0].toFixed(1) + "," + point[1].toFixed(1);
  }

  function carriesOn(before, joint, after) {
    var ax = joint[0] - before[0];
    var ay = joint[1] - before[1];
    var bx = after[0] - joint[0];
    var by = after[1] - joint[1];
    var la = Math.sqrt(ax * ax + ay * ay);
    var lb = Math.sqrt(bx * bx + by * by);
    if (la === 0 || lb === 0) {
      return false;
    }
    // 1 is dead straight, 0 is a right angle
    return (ax * bx + ay * by) / (la * lb) > 0.72;
  }

  function joinRoads(roads) {
    var lines = roads.map(function (road) {
      return road.slice();
    });

    var joined = true;
    while (joined) {
      joined = false;

      for (var i = 0; i < lines.length; i++) {
        var last = lines[i][lines[i].length - 1];

        for (var j = 0; j < lines.length; j++) {
          if (i === j) {
            continue;
          }
          if (roadKey(lines[j][0]) !== roadKey(last)) {
            continue;
          }
          if (lines[i].length < 2 || lines[j].length < 2) {
            continue;
          }
          if (!carriesOn(lines[i][lines[i].length - 2], last, lines[j][1])) {
            continue;
          }

          lines[i] = lines[i].concat(lines[j].slice(1));
          lines.splice(j, 1);
          joined = true;
          break;
        }

        if (joined) {
          break;
        }
      }
    }

    return lines;
  }

  var roadLines = joinRoads(data.roads).map(function (road) {
    var line = [];
    road.forEach(function (point) {
      line.push([point[1], point[0]]);
    });
    return line;
  });

  // Every grey edge goes down first, then every white road on top of it.
  // Drawn one road at a time, the grey edge of the next road would cut
  // across the white of the one before it and the roads would look chopped.
  roadLines.forEach(function (line) {
    L.polyline(line, {
      color: "#d6d2c6",
      weight: 11,
      lineCap: "round",
      lineJoin: "round"
    }).addTo(map);
  });

  roadLines.forEach(function (line) {
    L.polyline(line, {
      color: "#ffffff",
      weight: 8,
      lineCap: "round",
      lineJoin: "round"
    }).addTo(map);
  });

  // Little arrows along the one-way streets so you can see which way
  // traffic is allowed to go.
  var arrowSvg = '<svg width="14" height="14" viewBox="0 0 14 14">' +
    '<path d="M2.5 7 H11 M7.5 3.5 L11 7 L7.5 10.5" fill="none" ' +
    'stroke="#6d7369" stroke-width="2" stroke-linecap="round" ' +
    'stroke-linejoin="round"/></svg>';

  (data.oneway || []).forEach(function (road) {
    var pts = road.map(function (point) {
      return [point[1], point[0]];
    });
    var spacing = 55;              // meters between arrows
    var carried = spacing * 0.55;  // so the first arrow is not on the corner

    for (var i = 0; i < pts.length - 1; i++) {
      var a = pts[i];
      var b = pts[i + 1];
      // a and b are [y, x], so index 0 is the north-south step.
      var dy = b[0] - a[0];
      var dx = b[1] - a[1];
      var len = Math.sqrt(dx * dx + dy * dy);
      if (len < 0.001) {
        continue;
      }

      while (carried <= len) {
        var t = carried / len;
        // Screen y runs the other way, so the angle is negated.
        var angle = Math.atan2(-dy, dx) * 180 / Math.PI;

        L.marker([a[0] + dy * t, a[1] + dx * t], {
          interactive: false,
          icon: L.divIcon({
            className: "",
            html: '<div style="transform: rotate(' + angle.toFixed(1) + 'deg)">' +
                  arrowSvg + "</div>",
            iconSize: [14, 14],
            iconAnchor: [7, 7]
          })
        }).addTo(map);

        carried += spacing;
      }

      carried -= len;
    }
  });

  // A rectangle around a point, given its size in meters.
  function rect(x, y, width, height) {
    return [[y - height / 2, x - width / 2], [y + height / 2, x + width / 2]];
  }

  function lotColor(free, capacity) {
    if (free === 0) {
      return "#c94f4f";
    }
    if (free / capacity < 0.3) {
      return "#d99a2b";
    }
    return "#2f6b4a";
  }

  // A polygon from the outline campus.py gives us (x, y in meters).
  function outline(points) {
    var ring = [];
    points.forEach(function (point) {
      ring.push([point[1], point[0]]);
    });
    return ring;
  }

  // ---------- the lot side panel ----------
  // Clicking a lot fills this panel instead of popping a small bubble on the
  // map, so the whole lot fits in one place: how full it is, every slot, the
  // rates, and the link to the lot page.
  var panel = document.getElementById("lot-panel");
  var panelBody = document.getElementById("lot-panel-body");
  var panelClose = document.getElementById("lot-panel-close");
  var openLot = null;

  // These three are kept so the 15 second refresh can update the panel in
  // place without rebuilding it and throwing away the scroll position.
  var panelCount = null;
  var panelFill = null;
  var panelChips = null;

  function closePanel() {
    if (panel === null) {
      return;
    }
    panel.classList.remove("open");
    panel.setAttribute("aria-hidden", "true");
    openLot = null;
  }

  function slotChip(number, taken) {
    var chip = document.createElement("span");
    chip.className = "slot-chip " + (taken ? "taken" : "free");
    chip.textContent = number;
    return chip;
  }

  function smallHeading(text) {
    var heading = document.createElement("h3");
    heading.className = "lot-panel-heading";
    heading.textContent = text;
    return heading;
  }

  function showPanel(lot) {
    if (panel === null || panelBody === null) {
      return;
    }

    openLot = lot;
    panelBody.innerHTML = "";

    var title = document.createElement("h2");
    title.className = "lot-panel-title";
    title.textContent = lot.name;
    panelBody.appendChild(title);

    var kind = document.createElement("p");
    kind.className = "lot-panel-kind";
    kind.textContent = (lot.paid ? "Paid parking" : "Free parking") + " \u00b7 " + lot.allows;
    panelBody.appendChild(kind);

    panelCount = document.createElement("p");
    panelCount.className = "lot-panel-count";
    panelBody.appendChild(panelCount);

    var bar = document.createElement("div");
    bar.className = "lot-bar";
    panelFill = document.createElement("div");
    panelFill.className = "lot-bar-fill";
    bar.appendChild(panelFill);
    panelBody.appendChild(bar);

    panelBody.appendChild(smallHeading("Slots"));

    panelChips = document.createElement("div");
    panelChips.className = "slot-grid";
    panelBody.appendChild(panelChips);

    panelBody.appendChild(smallHeading("Rates"));

    var table = document.createElement("table");
    table.className = "table";
    var head = document.createElement("tr");
    ["Vehicle", "Per hour"].forEach(function (text) {
      var cell = document.createElement("th");
      cell.textContent = text;
      head.appendChild(cell);
    });
    table.appendChild(head);

    Object.keys(lot.rates || {}).forEach(function (type) {
      var row = document.createElement("tr");
      var name = document.createElement("td");
      name.textContent = type;
      var price = document.createElement("td");
      price.textContent = lot.rates[type] > 0 ? "PHP " + lot.rates[type] : "Free";
      row.appendChild(name);
      row.appendChild(price);
      table.appendChild(row);
    });
    panelBody.appendChild(table);

    var link = document.createElement("a");
    link.className = "btn lot-panel-link";
    link.href = lot.url;
    link.textContent = "Open full details";
    panelBody.appendChild(link);

    drawPanel();
    panel.classList.add("open");
    panel.setAttribute("aria-hidden", "false");
  }

  // The parts that change while the page is open.
  function drawPanel() {
    if (openLot === null || panelCount === null) {
      return;
    }

    panelCount.innerHTML = "";
    var big = document.createElement("strong");
    big.textContent = openLot.free;
    panelCount.appendChild(big);
    panelCount.appendChild(
      document.createTextNode(" of " + openLot.capacity + " slots free")
    );

    panelFill.style.width =
      (openLot.capacity ? Math.round(openLot.free * 100 / openLot.capacity) : 0) + "%";
    panelFill.style.background = lotColor(openLot.free, openLot.capacity);

    panelChips.innerHTML = "";
    (openLot.status || []).forEach(function (value, index) {
      panelChips.appendChild(slotChip(index + 1, value === 1));
    });
  }

  if (panelClose !== null) {
    panelClose.addEventListener("click", closePanel);
  }

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      closePanel();
    }
  });

  // Clicking the empty map puts the panel away again.
  map.on("click", closePanel);

  // Buildings. The picture already shows them, so the shape is only a light
  // wash on top, which makes them easy to pick out. The main ones also get
  // their name printed in the middle.
  data.buildings.forEach(function (building) {
    var big = building.major === 1;

    var shape = L.polygon(outline(building.points), {
      color: big ? "#7d7360" : "#a79d8a",
      weight: big ? 1.2 : 0.9,
      fillColor: big ? "#d5cdb9" : "#e6e0d0",
      fillOpacity: 1
    }).addTo(map);

    shape.bindTooltip(big ? building.label : building.name, {
      permanent: big,
      direction: "center",
      className: "building-tip"
    });
  });

  // Main gate
  L.circleMarker([data.gate.y, data.gate.x], {
    radius: 6,
    color: "#333333",
    fillColor: "#333333",
    fillOpacity: 1
  }).addTo(map).bindTooltip(data.gate.name, {
    permanent: true,
    direction: "top",
    offset: [0, -8],
    className: "building-tip"
  });

  // The only way out for vehicles, at the corner by the chapel.
  if (data.gate_out) {
    L.circleMarker([data.gate_out.y, data.gate_out.x], {
      radius: 6,
      color: "#8a4b1f",
      fillColor: "#b4671f",
      fillOpacity: 1
    }).addTo(map).bindTooltip(data.gate_out.name, {
      permanent: true,
      direction: "top",
      offset: [0, -8],
      className: "building-tip"
    });
  }

  // Shops used as landmarks (the mall lot is the one beside the 7-Eleven)
  data.shops.forEach(function (shop) {
    L.circleMarker([shop.y, shop.x], {
      radius: 6,
      color: "#0b5d3b",
      fillColor: "#128a4f",
      fillOpacity: 1
    }).addTo(map).bindTooltip(shop.name, {
      permanent: true,
      direction: "right",
      className: "shop-tip"
    });
  });

  // Parking lots. The painted area is a light shape, and on top of it sits a
  // small colored tag with the free count, so it stays readable at any zoom
  // instead of shrinking with the map.
  var lotShapes = {};
  var lotAreas = {};

  data.lots.forEach(function (lot) {
    var color = lotColor(lot.free, lot.capacity);

    var area = L.polygon(outline(lot.points), {
      color: color,
      weight: 2,
      fillColor: color,
      fillOpacity: 0.45
    }).addTo(map);

    var shape = L.marker([lot.y, lot.x], {
      icon: L.divIcon({
        className: "",
        html: '<div class="lot-pin' + (lot.selected ? " lot-pin-selected" : "") +
              '" style="background:' + color + '">' +
              lot.free + "/" + lot.capacity + "</div>",
        iconSize: [0, 0],
        iconAnchor: [0, 0]
      })
    }).addTo(map);

    // The tag and the painted area both open the side panel.
    area.on("click", function (event) {
      L.DomEvent.stopPropagation(event);
      showPanel(lot);
    });

    shape.on("click", function (event) {
      L.DomEvent.stopPropagation(event);
      showPanel(lot);
    });

    lotShapes[lot.id] = shape;
    lotAreas[lot.id] = area;

    // A page opened with ?lot= already chosen shows that lot straight away.
    if (lot.selected && data.open_panel) {
      showPanel(lot);
    }
  });

  // The route Dijkstra returned, drawn along the roads
  if (data.path_points && data.path_points.length > 1) {
    var route = [];
    data.path_points.forEach(function (point) {
      route.push([point[1], point[0]]);
    });

    L.polyline(route, {
      color: "#1d5c36",
      weight: 7,
      opacity: 0.9,
      lineCap: "round",
      lineJoin: "round"
    }).addTo(map);

    var startLot = null;
    var endLot = null;
    data.lots.forEach(function (lot) {
      if (lot.id === data.path[0]) {
        startLot = lot;
      }
      if (lot.id === data.path[data.path.length - 1]) {
        endLot = lot;
      }
    });

    if (startLot !== null) {
      L.circleMarker([startLot.y, startLot.x], {
        radius: 5,
        color: "#ffffff",
        weight: 2,
        fillColor: "#1e6fd9",
        fillOpacity: 1
      }).addTo(map).bindTooltip("From", { direction: "top" });
    }

    if (endLot !== null) {
      L.circleMarker([endLot.y, endLot.x], {
        radius: 5,
        color: "#ffffff",
        weight: 2,
        fillColor: "#b03a2e",
        fillOpacity: 1
      }).addTo(map).bindTooltip("To", { direction: "top" });
    }
  }

  // Keep the lot colors fresh without reloading the page.
  setInterval(function () {
    if (document.hidden) {
      return;
    }

    fetch("/api/state")
      .then(function (response) { return response.json(); })
      .then(function (state) {
        state.lots.forEach(function (lot) {
          var shape = lotShapes[lot.id];
          if (shape === undefined) {
            return;
          }
          var color = lotColor(lot.free, lot.status.length);
          var pin = shape.getElement().firstChild;
          if (pin !== null) {
            pin.style.background = color;
            pin.innerHTML = lot.free + "/" + lot.status.length;
          }
          var area = lotAreas[lot.id];
          if (area !== undefined) {
            area.setStyle({ color: color, fillColor: color });
          }

          // Keep the open panel in step with the lot it is showing.
          if (openLot !== null && openLot.id === lot.id) {
            openLot.free = lot.free;
            openLot.status = lot.status;
            drawPanel();
          }
        });
      })
      .catch(function () {
        // the page still works without this
      });
  }, 15000);
})();
