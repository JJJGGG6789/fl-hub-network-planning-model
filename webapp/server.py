# -*- coding: utf-8 -*-
"""Florida Hub Network Planning System - backend server.
Pure Python standard library only (http.server + sqlite3). No pip installs required.
Run: python3 server.py [port]
Then open http://localhost:8000 in a browser.
"""
import json
import math
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.request import Request, urlopen

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db import get_conn, init_db, DB_PATH, CITY_COORDS
import calc

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
MIME = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml"}


def read_body(handler):
    length = int(handler.headers.get("Content-Length", 0))
    if length == 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, path):
        if path == "/":
            path = "/index.html"
        fs_path = os.path.normpath(os.path.join(STATIC_DIR, path.lstrip("/")))
        if not fs_path.startswith(STATIC_DIR) or not os.path.isfile(fs_path):
            self._send_json({"error": "not found", "path": path}, 404)
            return
        ext = os.path.splitext(fs_path)[1]
        with open(fs_path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", MIME.get(ext, "application/octet-stream"))
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        if not path.startswith("/api/"):
            return self._send_static(path)
        try:
            self._route_get(path, qs)
        except Exception as e:
            self._send_json({"error": str(e)}, 500)

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = read_body(self)
        try:
            self._route_put(path, body)
        except Exception as e:
            self._send_json({"error": str(e)}, 500)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = read_body(self)
        try:
            self._route_post(path, body)
        except Exception as e:
            self._send_json({"error": str(e)}, 500)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            self._route_delete(path)
        except Exception as e:
            self._send_json({"error": str(e)}, 500)

    # ---------------- routing ----------------
    def _route_get(self, path, qs):
        conn = get_conn()
        try:
            if path == "/api/hubs":
                return self._send_json(calc._hubs(conn))
            if path == "/api/destinations":
                return self._send_json(calc._destinations(conn))
            if path == "/api/mileage":
                rows = conn.execute(
                    "SELECT m.hub_id, h.city AS hub_city, m.dest_id, d.city AS dest_city, m.miles "
                    "FROM mileage m JOIN hubs h ON h.id=m.hub_id JOIN destinations d ON d.id=m.dest_id "
                    "ORDER BY d.id, h.id"
                ).fetchall()
                return self._send_json([dict(r) for r in rows])
            if path == "/api/linehaul":
                rows = conn.execute(
                    "SELECT l.hub_id, h.city AS hub_city, l.terminus, l.miles FROM linehaul l "
                    "JOIN hubs h ON h.id=l.hub_id ORDER BY h.id"
                ).fetchall()
                return self._send_json([dict(r) for r in rows])
            if path == "/api/params":
                rows = conn.execute("SELECT key, value, label FROM params ORDER BY rowid").fetchall()
                return self._send_json([dict(r) for r in rows])
            if path == "/api/volume":
                ws = calc.weekly_series(conn)
                out = [{"dest_id": did, "city": r["city"], "base_ticket": r["base"], "growth_rate": r["growth"],
                        "series": r["series"], "manual": r["manual"]} for did, r in sorted(ws.items())]
                monthly = []
                for did, r in sorted(ws.items()):
                    m = [sum(r["series"][w - 1] for w in calc._month_weeks(mi)) for mi in range(1, 4)]
                    monthly.append({"dest_id": did, "city": r["city"], "series": m})
                return self._send_json({"weekly": {"periods": 12, "rows": out},
                                         "monthly": {"periods": 3, "rows": monthly}})
            if path == "/api/frequency":
                period = qs.get("period", "weekly")
                idx = int(qs.get("idx", 1))
                return self._send_json(calc.frequency_table(conn, period, idx))
            if path == "/api/cost":
                period = qs.get("period", "weekly")
                idx = int(qs.get("idx", 1))
                return self._send_json(calc.cost_summary(conn, period, idx))
            if path == "/api/ranking":
                period = qs.get("period", "monthly")
                idx = int(qs.get("idx", 1))
                scenario = qs.get("scenario", "mid")
                mode = qs.get("mode", "score")
                return self._send_json(calc.ranking(conn, period, idx, scenario, mode))
            if path == "/api/zcta":
                bbox = qs.get("bbox", "")
                if not re.match(r"^-?\d+(\.\d+)?,-?\d+(\.\d+)?,-?\d+(\.\d+)?,-?\d+(\.\d+)?$", bbox):
                    return self._send_json({"error": "bbox required as west,south,east,north"}, 400)
                params = {
                    "f": "geojson",
                    "where": "1=1",
                    "outFields": "ZCTA5,GEOID,POP100,INTPTLAT,INTPTLON",
                    "returnGeometry": "true",
                    "geometry": bbox,
                    "geometryType": "esriGeometryEnvelope",
                    "inSR": "4326",
                    "outSR": "4326",
                    "spatialRel": "esriSpatialRelIntersects",
                    "resultRecordCount": qs.get("limit", "1200"),
                }
                url = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1/query?" + urlencode(params)
                with urlopen(url, timeout=30) as resp:
                    body = resp.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/geo+json; charset=utf-8")
                self.send_header("Cache-Control", "no-store, max-age=0")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/geocode":
                query = (qs.get("q") or "").strip()
                if not query:
                    return self._send_json({"error": "address query is required"}, 400)
                params = {
                    "address": query,
                    "benchmark": "Public_AR_Current",
                    "format": "json",
                }
                url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?" + urlencode(params)
                with urlopen(url, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                matches = data.get("result", {}).get("addressMatches", [])
                if matches:
                    match = matches[0]
                    coords = match.get("coordinates", {})
                    return self._send_json({
                        "ok": True,
                        "source": "census",
                        "query": query,
                        "address": match.get("matchedAddress") or query,
                        "lat": coords.get("y"),
                        "lng": coords.get("x"),
                        "tigerLine": match.get("tigerLine", {}),
                    })
                nominatim_url = "https://nominatim.openstreetmap.org/search?" + urlencode({
                    "format": "json",
                    "limit": "1",
                    "countrycodes": "us",
                    "q": query,
                })
                req = Request(nominatim_url, headers={"User-Agent": "FL-Hub-Network-Planning/1.0"})
                with urlopen(req, timeout=20) as resp:
                    places = json.loads(resp.read().decode("utf-8"))
                if not places:
                    return self._send_json({"error": "未找到该地址，请输入更完整的美国地址"}, 404)
                place = places[0]
                return self._send_json({
                    "ok": True,
                    "source": "nominatim",
                    "query": query,
                    "address": place.get("display_name") or query,
                    "lat": float(place.get("lat")),
                    "lng": float(place.get("lon")),
                })
            return self._send_json({"error": "unknown endpoint", "path": path}, 404)
        finally:
            conn.close()

    def _route_put(self, path, body):
        conn = get_conn()
        try:
            m = re.match(r"^/api/hubs/(\d+)$", path)
            if m:
                hid = int(m.group(1))
                fields = ["county", "warehouse_sqft", "rent_per_sqft", "headcount", "hourly_wage", "weekly_hours", "lat", "lng"]
                sets, vals = [], []
                for f in fields:
                    if f in body:
                        sets.append(f"{f}=?"); vals.append(body[f])
                if sets:
                    vals.append(hid)
                    conn.execute(f"UPDATE hubs SET {','.join(sets)} WHERE id=?", vals)
                    conn.commit()
                return self._send_json({"ok": True})

            m = re.match(r"^/api/mileage$", path)
            if m and "hub_id" in body and "dest_id" in body:
                conn.execute(
                    "INSERT INTO mileage(hub_id,dest_id,miles) VALUES (?,?,?) "
                    "ON CONFLICT(hub_id,dest_id) DO UPDATE SET miles=excluded.miles",
                    (body["hub_id"], body["dest_id"], body["miles"]),
                )
                conn.commit()
                return self._send_json({"ok": True})

            m = re.match(r"^/api/linehaul/(\d+)$", path)
            if m:
                hid = int(m.group(1))
                sets, vals = [], []
                for f in ["terminus", "miles"]:
                    if f in body:
                        sets.append(f"{f}=?"); vals.append(body[f])
                if sets:
                    vals.append(hid)
                    conn.execute(f"UPDATE linehaul SET {','.join(sets)} WHERE hub_id=?", vals)
                    conn.commit()
                return self._send_json({"ok": True})

            if path == "/api/params":
                for key, value in body.items():
                    conn.execute("UPDATE params SET value=? WHERE key=?", (value, key))
                conn.commit()
                return self._send_json({"ok": True})

            m = re.match(r"^/api/volume/weekly/(\d+)$", path)
            if m:
                dest_id = int(m.group(1))
                sets, vals = [], []
                for f in ["base_ticket", "growth_rate"]:
                    if f in body:
                        sets.append(f"{f}=?"); vals.append(body[f])
                if sets:
                    vals.append(dest_id)
                    conn.execute(f"UPDATE volume_weekly SET {','.join(sets)} WHERE dest_id=?", vals)
                    conn.commit()
                return self._send_json({"ok": True})

            m = re.match(r"^/api/volume/manual/(\d+)/(\d+)$", path)
            if m:
                dest_id, week_idx = int(m.group(1)), int(m.group(2))
                ticket = body.get("ticket", None)
                if ticket is None:
                    conn.execute("DELETE FROM volume_manual WHERE dest_id=? AND week_idx=?", (dest_id, week_idx))
                else:
                    conn.execute(
                        "INSERT INTO volume_manual(dest_id,week_idx,ticket) VALUES (?,?,?) "
                        "ON CONFLICT(dest_id,week_idx) DO UPDATE SET ticket=excluded.ticket",
                        (dest_id, week_idx, ticket),
                    )
                conn.commit()
                return self._send_json({"ok": True})

            m = re.match(r"^/api/destinations/(\d+)$", path)
            if m:
                did = int(m.group(1))
                sets, vals = [], []
                for f in ["city", "county", "lat", "lng"]:
                    if f in body:
                        sets.append(f"{f}=?"); vals.append(body[f])
                if sets:
                    vals.append(did)
                    conn.execute(f"UPDATE destinations SET {','.join(sets)} WHERE id=?", vals)
                    conn.commit()
                return self._send_json({"ok": True})

            return self._send_json({"error": "unknown endpoint", "path": path}, 404)
        finally:
            conn.close()

    def _route_post(self, path, body):
        conn = get_conn()
        try:
            if path == "/api/hubs":
                city = (body.get("city") or "").strip()
                if not city:
                    return self._send_json({"error": "city is required"}, 400)
                lat, lng = CITY_COORDS.get(city, (None, None))
                cur = conn.execute(
                    "INSERT INTO hubs(city,county,warehouse_sqft,rent_per_sqft,headcount,hourly_wage,weekly_hours,lat,lng) "
                    "VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        city,
                        body.get("county", ""),
                        body.get("warehouse_sqft", 50000),
                        body.get("rent_per_sqft", 0.75),
                        body.get("headcount", 20),
                        body.get("hourly_wage", 18.0),
                        body.get("weekly_hours", 40),
                        body.get("lat", lat),
                        body.get("lng", lng),
                    ),
                )
                hid = cur.lastrowid
                default_miles = body.get("miles", 100)
                for dest in calc._destinations(conn):
                    conn.execute(
                        "INSERT INTO mileage(hub_id,dest_id,miles) VALUES (?,?,?)",
                        (hid, dest["id"], default_miles),
                    )
                conn.execute(
                    "INSERT INTO linehaul(hub_id,terminus,miles) VALUES (?,?,?)",
                    (hid, body.get("terminus", "Atlanta, GA (代表跨州转运中心)"), body.get("linehaul_miles", 400)),
                )
                conn.commit()
                return self._send_json({"ok": True, "id": hid})

            if path == "/api/destinations":
                city = body.get("city", "")
                lat, lng = CITY_COORDS.get(city, (None, None))
                cur = conn.execute("INSERT INTO destinations(city,county,lat,lng) VALUES (?,?,?,?)",
                                    (city, body.get("county", ""), body.get("lat", lat), body.get("lng", lng)))
                did = cur.lastrowid
                for hub in calc._hubs(conn):
                    conn.execute("INSERT INTO mileage(hub_id,dest_id,miles) VALUES (?,?,?)",
                                 (hub["id"], did, body.get("miles", 100)))
                conn.execute("INSERT INTO volume_weekly(dest_id,base_ticket,growth_rate) VALUES (?,?,?)",
                             (did, body.get("base_ticket", 100), body.get("growth_rate", 0.01)))
                conn.commit()
                return self._send_json({"ok": True, "id": did})
            if path == "/api/reset":
                conn.close()
                init_db(reset=True)
                return self._send_json({"ok": True, "message": "数据库已重置为默认假设数据"})
            return self._send_json({"error": "unknown endpoint", "path": path}, 404)
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _route_delete(self, path):
        conn = get_conn()
        try:
            m = re.match(r"^/api/hubs/(\d+)$", path)
            if m:
                hid = int(m.group(1))
                hub_count = conn.execute("SELECT COUNT(*) AS c FROM hubs").fetchone()["c"]
                if hub_count <= 1:
                    return self._send_json({"error": "至少保留一个候选Hub"}, 400)
                conn.execute("DELETE FROM mileage WHERE hub_id=?", (hid,))
                conn.execute("DELETE FROM linehaul WHERE hub_id=?", (hid,))
                conn.execute("DELETE FROM hubs WHERE id=?", (hid,))
                conn.commit()
                return self._send_json({"ok": True})

            m = re.match(r"^/api/destinations/(\d+)$", path)
            if m:
                did = int(m.group(1))
                conn.execute("DELETE FROM mileage WHERE dest_id=?", (did,))
                conn.execute("DELETE FROM volume_weekly WHERE dest_id=?", (did,))
                conn.execute("DELETE FROM volume_manual WHERE dest_id=?", (did,))
                conn.execute("DELETE FROM destinations WHERE id=?", (did,))
                conn.commit()
                return self._send_json({"ok": True})
            return self._send_json({"error": "unknown endpoint", "path": path}, 404)
        finally:
            conn.close()


def main():
    if not os.path.exists(DB_PATH):
        init_db(reset=True)
        print("Database initialized with placeholder seed data ->", DB_PATH)
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Florida Hub Network Planning System running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
