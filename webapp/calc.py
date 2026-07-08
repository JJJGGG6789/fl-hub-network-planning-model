# -*- coding: utf-8 -*-
"""Core calculation logic - mirrors the Excel model formulas.

v1.1 统一口径说明：
- 货量只有一套"周"序列（W1-W12），可选手动覆盖（volume_manual），否则用 基准值×(1+增长率)^(week-1) 预测。
- "月"（结算月，非日历月）= 连续4周之和：M1=W1-W4，M2=W5-W8，M3=W9-W12。
  班次/成本的月度数字，一律由周度数字加总/取峰值得到，不再有独立的月度预测曲线，
  避免 Excel 与 WebApp 各用一套月度口径导致结论打架。
- 任何一条线路（支线或干线）如果所需车次超过 每周7班 上限，自动拆分为
  CEILING(车次/7) 条并行线路，不再是硬性"超限预警"。
"""
import math
from db import get_conn, WEEKS_PER_SETTLEMENT_MONTH, WEEKS_PER_HORIZON


def _params(conn):
    rows = conn.execute("SELECT key, value FROM params").fetchall()
    return {r["key"]: r["value"] for r in rows}


def _hubs(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM hubs ORDER BY id").fetchall()]


def _destinations(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM destinations ORDER BY id").fetchall()]


def _mileage_map(conn):
    rows = conn.execute("SELECT hub_id, dest_id, miles FROM mileage").fetchall()
    m = {}
    for r in rows:
        m.setdefault(r["hub_id"], {})[r["dest_id"]] = r["miles"]
    return m


def _linehaul_map(conn):
    rows = conn.execute("SELECT hub_id, terminus, miles FROM linehaul").fetchall()
    return {r["hub_id"]: {"terminus": r["terminus"], "miles": r["miles"]} for r in rows}


def _manual_map(conn):
    rows = conn.execute("SELECT dest_id, week_idx, ticket FROM volume_manual").fetchall()
    m = {}
    for r in rows:
        m.setdefault(r["dest_id"], {})[r["week_idx"]] = r["ticket"]
    return m


def forecast(base, growth, week_idx):
    return base * ((1 + growth) ** (week_idx - 1))


def weekly_series(conn):
    """Return {dest_id: {'city':.., 'base':, 'growth':, 'series':[w1..w12], 'manual':[None/val x12]}}"""
    dests = _destinations(conn)
    base_rows = {r["dest_id"]: dict(r) for r in conn.execute("SELECT * FROM volume_weekly").fetchall()}
    manual = _manual_map(conn)
    out = {}
    for d in dests:
        b = base_rows.get(d["id"], {"base_ticket": 0, "growth_rate": 0})
        man = manual.get(d["id"], {})
        series, man_arr = [], []
        for w in range(1, WEEKS_PER_HORIZON + 1):
            mv = man.get(w)
            fv = forecast(b["base_ticket"], b["growth_rate"], w)
            series.append(mv if mv is not None else fv)
            man_arr.append(mv)
        out[d["id"]] = {"city": d["city"], "base": b["base_ticket"], "growth": b["growth_rate"],
                         "series": series, "manual": man_arr}
    return out


def _month_weeks(idx):
    """1-based settlement-month index -> list of 1-based week indices it covers."""
    start = (idx - 1) * WEEKS_PER_SETTLEMENT_MONTH + 1
    return list(range(start, start + WEEKS_PER_SETTLEMENT_MONTH))


def volume_table(conn, period, idx):
    """[{dest_id, city, ticket}] for period='weekly'|'monthly' at 1-based idx.
    monthly ticket = sum of the 4 weekly values in that settlement month."""
    ws = weekly_series(conn)
    out = []
    if period == "weekly":
        for did, row in ws.items():
            out.append({"dest_id": did, "city": row["city"], "ticket": row["series"][idx - 1]})
    else:
        weeks = _month_weeks(idx)
        for did, row in ws.items():
            total = sum(row["series"][w - 1] for w in weeks)
            out.append({"dest_id": did, "city": row["city"], "ticket": total})
    out.sort(key=lambda r: r["dest_id"])
    return out


def _lines_needed(trucks, max_trips):
    return max(1, math.ceil(trucks / max_trips)) if trucks > 0 else 0


def frequency_table(conn, period, idx):
    """Per-destination truck/line requirement, plus hub-level linehaul requirement.
    monthly figures = sum (trucks) / max (lines) across the 4 constituent weeks, so a
    month's numbers are always traceable back to real weekly dispatch counts."""
    params = _params(conn)
    cap = params["capacity"]
    max_trips = params["max_trips_per_week"]
    ws = weekly_series(conn)

    weeks = [idx] if period == "weekly" else _month_weeks(idx)

    rows = []
    total_ticket = 0.0
    total_lines = 0
    for did, row in sorted(ws.items()):
        weekly_trucks = [math.ceil(row["series"][w - 1] / cap) if row["series"][w - 1] > 0 else 0 for w in weeks]
        weekly_lines = [_lines_needed(t, max_trips) for t in weekly_trucks]
        trucks = sum(weekly_trucks) if period == "monthly" else weekly_trucks[0]
        lines = max(weekly_lines) if period == "monthly" else weekly_lines[0]
        ticket = sum(row["series"][w - 1] for w in weeks)
        rows.append({"dest_id": did, "city": row["city"], "ticket": ticket, "freq": trucks, "lines": lines,
                      "warning": lines > 1})
        total_ticket += ticket
        total_lines += lines

    # hub linehaul: based on total network volume per week, then aggregated the same way
    weekly_total_ticket = [sum(row["series"][w - 1] for row in ws.values()) for w in weeks]
    weekly_lh_trucks = [math.ceil(t / cap) if t > 0 else 0 for t in weekly_total_ticket]
    weekly_lh_lines = [_lines_needed(t, max_trips) for t in weekly_lh_trucks]
    linehaul_freq = sum(weekly_lh_trucks) if period == "monthly" else weekly_lh_trucks[0]
    linehaul_lines = max(weekly_lh_lines) if period == "monthly" else weekly_lh_lines[0]

    return {
        "rows": rows,
        "total_ticket": total_ticket,
        "linehaul_freq": linehaul_freq,
        "linehaul_lines": linehaul_lines,
        "linehaul_warning": linehaul_lines > 1,
        "total_lines": total_lines + linehaul_lines,
        "max_trips": max_trips,
    }


def cost_summary(conn, period, idx):
    """Per-hub cost summary for the given period/index across 3 linehaul scenarios.
    Weekly = single week's dispatch. Monthly = sum of the 4 constituent weeks' actual
    weekly dispatch cost (not an independent monthly estimate), so weekly x4 (roughly)
    reconciles with monthly by construction."""
    params = _params(conn)
    hubs = _hubs(conn)
    mileage = _mileage_map(conn)
    linehaul = _linehaul_map(conn)
    spoke_rate = params["spoke_rate"]
    scenarios = {"low": params["scenario_low"], "mid": params["scenario_mid"], "high": params["scenario_high"]}
    weeks_per_month = params["weeks_per_month"]
    max_trips = params["max_trips_per_week"]

    weeks = [idx] if period == "weekly" else _month_weeks(idx)
    ws = weekly_series(conn)
    cap = params["capacity"]

    # per-week truck counts per destination (needed to sum spoke cost across weeks)
    dest_weekly_trucks = {}
    for did, row in ws.items():
        dest_weekly_trucks[did] = [math.ceil(row["series"][w - 1] / cap) if row["series"][w - 1] > 0 else 0 for w in weeks]
    weekly_total_ticket = [sum(row["series"][w - 1] for row in ws.values()) for w in weeks]
    weekly_lh_trucks = [math.ceil(t / cap) if t > 0 else 0 for t in weekly_total_ticket]
    linehaul_freq = sum(weekly_lh_trucks) if period == "monthly" else weekly_lh_trucks[0]
    linehaul_lines = max(_lines_needed(t, max_trips) for t in weekly_lh_trucks)

    total_ticket = sum(sum(row["series"][w - 1] for w in weeks) for row in ws.values())

    results = []
    for hub in hubs:
        hid = hub["id"]
        hub_mileage = mileage.get(hid, {})
        spoke_total = 0.0
        spoke_miles_driven = 0.0
        total_lines = linehaul_lines
        for did, trucks_list in dest_weekly_trucks.items():
            dist = hub_mileage.get(did, 0)
            spoke_total += dist * spoke_rate * sum(trucks_list)
            spoke_miles_driven += dist * sum(trucks_list)
            total_lines += max(_lines_needed(t, max_trips) for t in trucks_list)
        lh = linehaul.get(hid, {"miles": 0, "terminus": ""})
        lh_miles = lh["miles"]
        total_miles_driven = spoke_miles_driven + lh_miles * linehaul_freq

        if period == "weekly":
            rent = hub["warehouse_sqft"] * hub["rent_per_sqft"] / weeks_per_month
            labor = hub["headcount"] * hub["hourly_wage"] * hub["weekly_hours"]
        else:
            rent = hub["warehouse_sqft"] * hub["rent_per_sqft"]
            labor = hub["headcount"] * hub["hourly_wage"] * hub["weekly_hours"] * weeks_per_month

        linehaul_cost = {k: lh_miles * rate * linehaul_freq for k, rate in scenarios.items()}
        total_cost = {k: spoke_total + rent + labor + linehaul_cost[k] for k in scenarios}

        avg_mileage = (sum(hub_mileage.values()) / len(hub_mileage)) if hub_mileage else 0
        per_ticket_cost = {k: (total_cost[k] / total_ticket if total_ticket else 0) for k in scenarios}

        results.append({
            "hub_id": hid, "city": hub["city"],
            "spoke_total": spoke_total, "rent": rent, "labor": labor,
            "linehaul_miles": lh_miles, "linehaul_terminus": lh["terminus"],
            "linehaul_freq": linehaul_freq, "linehaul_lines": linehaul_lines,
            "linehaul_cost": linehaul_cost, "total_cost": total_cost,
            "per_ticket_cost": per_ticket_cost,
            "avg_mileage": avg_mileage, "total_ticket": total_ticket,
            "total_lines": total_lines, "total_miles_driven": total_miles_driven,
            "feasible": True,  # 自动拆线后恒可行；lines>1 仅表示需要多开线路，不是不可行
        })
    return results


def ranking(conn, period="monthly", idx=1, scenario="mid", mode="score"):
    """三维评估：
    - 价格：总成本（中价场景），越低越优
    - 里程：平均支线里程（该Hub到24个目的地的未加权平均距离，反映地理居中程度），越低越优
    - 发车路线：全网实际行驶总里程（支线里程×车次 + 干线里程×车次之和，反映真实运营路网负担），越低越优
    注：在"单Hub服务全佛州"的假设下，各Hub需要的车次/线路数本身与Hub选址无关（同样的货量、同样要发这么多车），
    所以线路数不是有效的选址判别指标；真正随选址变化的是"这些车要跑多远"——用总行驶里程衡量路线效率更准确。
    """
    params = _params(conn)
    w_price = params["weight_price"]; w_mile = params["weight_mileage"]; w_route = params["weight_route"]
    rows = cost_summary(conn, period, idx)

    if scenario not in ("low", "mid", "high"):
        scenario = "mid"
    if mode not in ("score", "cost", "mileage", "route"):
        mode = "score"

    costs = [r["total_cost"][scenario] for r in rows]
    miles = [r["avg_mileage"] for r in rows]
    route_miles = [r["total_miles_driven"] for r in rows]

    def norm_score(val, arr):
        lo, hi = min(arr), max(arr)
        if hi - lo < 1e-9:
            return 1.0
        return 1 - (val - lo) / (hi - lo)

    out = []
    for r in rows:
        score = (
            w_price * norm_score(r["total_cost"][scenario], costs)
            + w_mile * norm_score(r["avg_mileage"], miles)
            + w_route * norm_score(r["total_miles_driven"], route_miles)
        )
        out.append({**r, "score": score, "ranking_scenario": scenario, "ranking_mode": mode})
    if mode == "cost":
        out.sort(key=lambda x: x["total_cost"][scenario])
    elif mode == "mileage":
        out.sort(key=lambda x: x["avg_mileage"])
    elif mode == "route":
        out.sort(key=lambda x: x["total_miles_driven"])
    else:
        out.sort(key=lambda x: -x["score"])
    for i, r in enumerate(out):
        r["rank"] = i + 1
    return out


if __name__ == "__main__":
    conn = get_conn()
    import json
    print(json.dumps(ranking(conn), indent=2, default=str)[:2000])
