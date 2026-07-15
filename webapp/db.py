# -*- coding: utf-8 -*-
"""SQLite schema + seed data for the FL Hub Network Planning system.
Pure Python standard library (sqlite3) - no external dependencies.
"""
import os
import sqlite3

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hub_model.db")
DB_PATH = os.environ.get("FL_HUB_DB_PATH", DEFAULT_DB_PATH)

# rent_per_sqft ($/sqft/月) 和 hourly_wage ($/hr) 已替换为市场调研估算值（2025-2026年数据，非合同报价）：
#   Miami:  仓租年化约$14.5-17.3/sqft NNN（Doral/Airport West等主流物流区间）-> 月$1.20；人工 Indeed地区均值 ~$18.6/hr
#   Orlando: 仓租年化约$9.25/sqft NNN -> 月$0.75；人工 ~$18.9/hr
#   Tampa:  仓租Class B/一般水平约$7-9/sqft NNN（Class A可达$11-13）-> 月$0.75；人工 ~$18.5/hr
#   Jacksonville: 仓租约$4.5-8.5/sqft基础+$1.5-3 NNN，中位约$0.65/sqft/月；人工缺乏城市级样本，按全州及周边城市推算 ~$17.5/hr
# 员工人数、仓库面积仍为运营假设占位值，需业务方结合实际编制确定；仓租/人工来源见 00_说明ReadMe / 系统设置页。
HUBS = [
    ("Miami", "Miami-Dade", 60000, 1.20, 25, 18.50, 40, 25.7617, -80.1918),
    ("Orlando", "Orange", 55000, 0.75, 22, 19.00, 40, 28.5383, -81.3792),
    ("Tampa", "Hillsborough", 55000, 0.75, 22, 18.50, 40, 27.9506, -82.4572),
    ("Jacksonville", "Duval", 50000, 0.65, 20, 17.50, 40, 30.3322, -81.6557),
]

DESTS = [
    ("Miami", "Miami-Dade"), ("Fort Lauderdale", "Broward"), ("West Palm Beach", "Palm Beach"),
    ("Boca Raton", "Palm Beach"), ("Naples", "Collier"), ("Fort Myers", "Lee"),
    ("Sarasota", "Sarasota"), ("Tampa", "Hillsborough"), ("St. Petersburg", "Pinellas"),
    ("Clearwater", "Pinellas"), ("Lakeland", "Polk"), ("Orlando", "Orange"),
    ("Kissimmee", "Osceola"), ("Daytona Beach", "Volusia"), ("Melbourne", "Brevard"),
    ("Ocala", "Marion"), ("Gainesville", "Alachua"), ("Jacksonville", "Duval"),
    ("Tallahassee", "Leon"), ("Pensacola", "Escambia"), ("Panama City", "Bay"),
    ("Port St. Lucie", "St. Lucie"), ("Key West", "Monroe"), ("Sebring", "Highlands"),
]

MILES = {
    "Miami": [15, 30, 70, 45, 110, 140, 220, 280, 265, 290, 230, 235, 220, 260, 170, 280, 335, 345, 480, 660, 560, 120, 160, 150],
    "Orlando": [235, 210, 170, 190, 200, 155, 130, 85, 100, 95, 55, 15, 20, 55, 70, 85, 115, 145, 255, 435, 335, 115, 375, 85],
    "Tampa": [280, 255, 215, 235, 155, 130, 60, 15, 25, 25, 35, 85, 100, 135, 150, 100, 130, 200, 245, 420, 320, 200, 420, 100],
    "Jacksonville": [345, 320, 280, 300, 350, 320, 260, 200, 220, 220, 170, 145, 160, 90, 195, 100, 70, 15, 165, 345, 250, 250, 490, 225],
}

LINEHAUL_MILES = {"Miami": 660, "Orlando": 440, "Tampa": 465, "Jacksonville": 345}

BASE_WEEKLY = [900, 650, 500, 350, 250, 400, 300, 850, 500, 350, 300, 800, 350, 300, 300, 250, 250, 750, 300, 250, 200, 300, 100, 120]

CITY_COORDS = {
    "Miami": (25.7617, -80.1918),
    "Fort Lauderdale": (26.1224, -80.1373),
    "West Palm Beach": (26.7153, -80.0534),
    "Boca Raton": (26.3683, -80.1289),
    "Naples": (26.1420, -81.7948),
    "Fort Myers": (26.6406, -81.8723),
    "Sarasota": (27.3364, -82.5307),
    "Tampa": (27.9506, -82.4572),
    "St. Petersburg": (27.7676, -82.6403),
    "Clearwater": (27.9659, -82.8001),
    "Lakeland": (28.0395, -81.9498),
    "Orlando": (28.5383, -81.3792),
    "Kissimmee": (28.2919, -81.4076),
    "Daytona Beach": (29.2108, -81.0228),
    "Melbourne": (28.0836, -80.6081),
    "Ocala": (29.1872, -82.1401),
    "Gainesville": (29.6516, -82.3248),
    "Jacksonville": (30.3322, -81.6557),
    "Tallahassee": (30.4383, -84.2807),
    "Pensacola": (30.4213, -87.2169),
    "Panama City": (30.1588, -85.6602),
    "Port St. Lucie": (27.2730, -80.3582),
    "Key West": (24.5551, -81.7800),
    "Sebring": (27.4956, -81.4409),
    "Atlanta": (33.7490, -84.3880),
}

WEEKS_PER_HORIZON = 12  # W1-W12
WEEKS_PER_SETTLEMENT_MONTH = 4  # "月" = 4周（结算月，非日历月），月度数据始终由周度数据加总得出，不再单独预测

PARAMS = [
    ("capacity", 700, "53尺挂车容量(票/车)"),
    ("spoke_rate", 3.5, "支线单价($/mile)"),
    ("scenario_low", 2.5, "干线场景1-低价($/mile)"),
    ("scenario_mid", 3.5, "干线场景2-中价($/mile)"),
    ("scenario_high", 4.0, "干线场景3-高价($/mile)"),
    ("weight_price", 0.34, "综合得分权重-价格(总成本)"),
    ("weight_mileage", 0.33, "综合得分权重-里程"),
    ("weight_route", 0.33, "综合得分权重-发车路线(线路效率)"),
    ("max_trips_per_week", 7, "每条线路每周最多班次"),
    ("weeks_per_month", 4.33, "仓租/人工月↔周换算周数（与货量周期无关）"),
]


def get_conn():
    db_dir = os.path.dirname(os.path.abspath(DB_PATH))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(reset=False):
    fresh = reset or not os.path.exists(DB_PATH)
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS hubs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT UNIQUE NOT NULL,
            county TEXT,
            warehouse_sqft REAL,
            rent_per_sqft REAL,
            headcount REAL,
            hourly_wage REAL,
            weekly_hours REAL,
            lat REAL,
            lng REAL
        );
        CREATE TABLE IF NOT EXISTS destinations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT UNIQUE NOT NULL,
            county TEXT,
            lat REAL,
            lng REAL
        );
        CREATE TABLE IF NOT EXISTS mileage (
            hub_id INTEGER NOT NULL,
            dest_id INTEGER NOT NULL,
            miles REAL,
            PRIMARY KEY (hub_id, dest_id),
            FOREIGN KEY (hub_id) REFERENCES hubs(id),
            FOREIGN KEY (dest_id) REFERENCES destinations(id)
        );
        CREATE TABLE IF NOT EXISTS linehaul (
            hub_id INTEGER PRIMARY KEY,
            terminus TEXT,
            miles REAL,
            FOREIGN KEY (hub_id) REFERENCES hubs(id)
        );
        CREATE TABLE IF NOT EXISTS params (
            key TEXT PRIMARY KEY,
            value REAL,
            label TEXT
        );
        CREATE TABLE IF NOT EXISTS volume_weekly (
            dest_id INTEGER PRIMARY KEY,
            base_ticket REAL,
            growth_rate REAL,
            FOREIGN KEY (dest_id) REFERENCES destinations(id)
        );
        CREATE TABLE IF NOT EXISTS volume_manual (
            dest_id INTEGER NOT NULL,
            week_idx INTEGER NOT NULL,
            ticket REAL,
            PRIMARY KEY (dest_id, week_idx),
            FOREIGN KEY (dest_id) REFERENCES destinations(id)
        );
        """
    )
    conn.commit()

    def ensure_column(table, column, coltype):
        cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {coltype}")

    ensure_column("hubs", "lat", "REAL")
    ensure_column("hubs", "lng", "REAL")
    ensure_column("destinations", "lat", "REAL")
    ensure_column("destinations", "lng", "REAL")
    for city, (lat, lng) in CITY_COORDS.items():
        conn.execute("UPDATE hubs SET lat=COALESCE(lat, ?), lng=COALESCE(lng, ?) WHERE city=?", (lat, lng, city))
        conn.execute("UPDATE destinations SET lat=COALESCE(lat, ?), lng=COALESCE(lng, ?) WHERE city=?", (lat, lng, city))
    conn.commit()

    if fresh:
        # delete children before parents to satisfy FK constraints
        cur.execute("DELETE FROM mileage"); cur.execute("DELETE FROM linehaul")
        cur.execute("DELETE FROM volume_weekly"); cur.execute("DELETE FROM volume_manual")
        cur.execute("DELETE FROM hubs"); cur.execute("DELETE FROM destinations")
        cur.execute("DELETE FROM params")

        hub_ids = {}
        for city, county, sqft, rent, hc, wage, hrs, lat, lng in HUBS:
            cur.execute(
                "INSERT INTO hubs(city,county,warehouse_sqft,rent_per_sqft,headcount,hourly_wage,weekly_hours,lat,lng) VALUES (?,?,?,?,?,?,?,?,?)",
                (city, county, sqft, rent, hc, wage, hrs, lat, lng),
            )
            hub_ids[city] = cur.lastrowid

        dest_ids = {}
        for i, (city, county) in enumerate(DESTS):
            lat, lng = CITY_COORDS.get(city, (None, None))
            cur.execute("INSERT INTO destinations(city,county,lat,lng) VALUES (?,?,?,?)", (city, county, lat, lng))
            dest_ids[city] = cur.lastrowid

        for hub_city, miles_list in MILES.items():
            hid = hub_ids[hub_city]
            for i, (city, _county) in enumerate(DESTS):
                cur.execute(
                    "INSERT INTO mileage(hub_id,dest_id,miles) VALUES (?,?,?)",
                    (hid, dest_ids[city], miles_list[i]),
                )

        for hub_city, miles in LINEHAUL_MILES.items():
            cur.execute(
                "INSERT INTO linehaul(hub_id,terminus,miles) VALUES (?,?,?)",
                (hub_ids[hub_city], "Atlanta, GA (代表跨州转运中心)", miles),
            )

        for key, value, label in PARAMS:
            cur.execute("INSERT INTO params(key,value,label) VALUES (?,?,?)", (key, value, label))

        for i, (city, _county) in enumerate(DESTS):
            base = BASE_WEEKLY[i]
            cur.execute(
                "INSERT INTO volume_weekly(dest_id,base_ticket,growth_rate) VALUES (?,?,?)",
                (dest_ids[city], base, 0.01),
            )
        conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db(reset=True)
    print("DB initialized at", DB_PATH)
