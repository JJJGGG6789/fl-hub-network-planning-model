# -*- coding: utf-8 -*-
"""Core calculation logic - mirrors the Excel model formulas exactly.
No external dependencies.
"""
import math
from db import get_conn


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


def forecast(base, growth, n):
    return base * ((1 + growth) ** (n - 1))


def volume_table(conn, period, idx):
    """Return [{dest_id, city, ticket}] for period='weekly'|'monthly' at index idx (1-based)."""
    table = "volume_weekly" if period == "weekly" else "volume_monthly"
    rows = conn.execute(
        f"SELECT v.dest_id, d.city, v.base_ticket, v.growth_rate FROM {table} v "
        f"JOIN destinations d ON d.id = v.dest_id ORDER BY d.id"
    ).fetchall()
    out = []
    for r in rows:
        ticket = forecast(r["base_ticket"], r["growth_rate"], idx)
        out.append({"dest_id": r["dest_id"], "city": r["city"], "ticket": ticket})
    return out


def frequency_table(conn, period, idx):
    params = _params(conn)
    cap = params["capacity"]
    max_trips = params["max_trips_per_week"]
    vol = volume_table(conn, period, idx)
    rows = []
    total_ticket = 0.0
    for v in vol:
        freq = math.ceil(v["ticket"] / cap) if v["ticket"] > 0 else 0
        warn = freq > max_trips if period == "weekly" else False
        rows.append({**v, "freq": freq, "warning": warn})
        total_ticket += v["ticket"]
    linehaul_freq = math.ceil(total_ticket / cap) if total_ticket > 0 else 0
    linehaul_warning = linehaul_freq > max_trips if period == "weekly" else False
    return {
        "rows": rows,
        "total_ticket": total_ticket,
        "linehaul_freq": linehaul_freq,
        "linehaul_warning": linehaul_warning,
        "max_trips": max_trips,
    }


def cost_summary(conn, period, idx):
    """Per-hub cost summary for the given period/index across 3 linehaul scenarios."""
    params = _params(conn)
    hubs = _hubs(conn)
    mileage = _mileage_map(conn)
    linehaul = _linehaul_map(conn)
    freq = frequency_table(conn, period, idx)
    spoke_rate = params["spoke_rate"]
    scenarios = {"low": params["scenario_low"], "mid": params["scenario_mid"], "high": params["scenario_high"]}
    weeks_per_month = params["weeks_per_month"]

    # also need weekly frequency (for feasibility check) regardless of requested period
    weekly_freq = frequency_table(conn, "weekly", 1) if period != "weekly" else freq

    results = []
    for hub in hubs:
        hid = hub["id"]
        hub_mileage = mileage.get(hid, {})
        spoke_total = sum(hub_mileage.get(r["dest_id"], 0) * spoke_rate * r["freq"] for r in freq["rows"])
        lh = linehaul.get(hid, {"miles": 0, "terminus": ""})
        lh_miles = lh["miles"]

        if period == "weekly":
            rent = hub["warehouse_sqft"] * hub["rent_per_sqft"] / weeks_per_month
            labor = hub["headcount"] * hub["hourly_wage"] * hub["weekly_hours"]
        else:
            rent = hub["warehouse_sqft"] * hub["rent_per_sqft"]
            labor = hub["headcount"] * hub["hourly_wage"] * hub["weekly_hours"] * weeks_per_month

        linehaul_cost = {k: lh_miles * rate * freq["linehaul_freq"] for k, rate in scenarios.items()}
        total_cost = {k: spoke_total + rent + labor + linehaul_cost[k] for k in scenarios}

        avg_mileage = (sum(hub_mileage.values()) / len(hub_mileage)) if hub_mileage else 0
        total_ticket = freq["total_ticket"]
        per_ticket_cost = {k: (total_cost[k] / total_ticket if total_ticket else 0) for k in scenarios}

        feasible = (not weekly_freq["linehaul_warning"]) and (not any(r["warning"] for r in weekly_freq["rows"]))

        results.append({
            "hub_id": hid, "city": hub["city"],
            "spoke_total": spoke_total, "rent": rent, "labor": labor,
            "linehaul_miles": lh_miles, "linehaul_terminus": lh["terminus"],
            "linehaul_freq": freq["linehaul_freq"],
            "linehaul_cost": linehaul_cost, "total_cost": total_cost,
            "per_ticket_cost": per_ticket_cost,
            "avg_mileage": avg_mileage, "total_ticket": total_ticket,
            "feasible": feasible,
        })
    return results


def ranking(conn, period="monthly", idx=1):
    params = _params(conn)
    w_cost = params["weight_cost"]; w_pt = params["weight_perticket"]
    w_mile = params["weight_mileage"]; w_feas = params["weight_feasibility"]
    rows = cost_summary(conn, period, idx)

    costs = [r["total_cost"]["mid"] for r in rows]
    pts = [r["per_ticket_cost"]["mid"] for r in rows]
    miles = [r["avg_mileage"] for r in rows]

    def norm_score(val, arr):
        lo, hi = min(arr), max(arr)
        if hi - lo < 1e-9:
            return 1.0
        return 1 - (val - lo) / (hi - lo)

    out = []
    for r in rows:
        score = (
            w_cost * norm_score(r["total_cost"]["mid"], costs)
            + w_pt * norm_score(r["per_ticket_cost"]["mid"], pts)
            + w_mile * norm_score(r["avg_mileage"], miles)
            + w_feas * (1.0 if r["feasible"] else 0.0)
        )
        out.append({**r, "score": score})
    out.sort(key=lambda x: -x["score"])
    for i, r in enumerate(out):
        r["rank"] = i + 1
    return out


if __name__ == "__main__":
    conn = get_conn()
    import json
    print(json.dumps(ranking(conn), indent=2, default=str)[:2000])
