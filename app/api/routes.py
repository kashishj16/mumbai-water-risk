"""
routes.py — REST API for the Mumbai Water Supply Risk dashboard.

Every endpoint reads from mumbai_water.db, which is built from the project's
own data/processed/*.csv by scripts/06_build_db.py. Six of these endpoints
execute the project's existing sql/*.sql files verbatim — the same queries
documented in the README — rather than reimplementing that logic in Python.
Nothing here recomputes, adjusts, or reinterprets a research finding.
"""
from flask import Blueprint, jsonify, request

from .db import query, query_sql_file

api = Blueprint("api", __name__, url_prefix="/api")

SYSTEM_CAPACITY_ML = 1_447_363
DAILY_DRAW_MLD = 3850.0          # BMC's stated supply to the city (sql/04_days_of_supply.sql)
LOW_STOCK_THRESHOLD = 30          # matches the CASE thresholds in sql/01_cut_audit.sql
MODERATE_STOCK_THRESHOLD = 60


@api.get("/lakes")
def lakes():
    """Per-lake latest snapshot, capacity share and days-of-supply — sql/04."""
    return jsonify(query_sql_file("04_days_of_supply.sql"))


@api.get("/cut_events")
def cut_events():
    """Every documented cut event audited against stock at the time — sql/01."""
    return jsonify(query_sql_file("01_cut_audit.sql"))


@api.get("/cause_breakdown")
def cause_breakdown():
    """Cut events grouped by stated cause — sql/02."""
    return jsonify(query_sql_file("02_cause_breakdown.sql"))


@api.get("/case_2026")
def case_2026():
    """2026 reservoir trajectory annotated with BMC actions on each date — sql/03."""
    return jsonify(query_sql_file("03_case_2026.sql"))


@api.get("/year_on_year")
def year_on_year():
    """Same-calendar-date comparison across 2024/2025/2026 — sql/05."""
    return jsonify(query_sql_file("05_year_on_year.sql"))


@api.get("/bhatsa")
def bhatsa():
    """Full weekly Bhatsa series from CWC bulletins, 2020-08 to 2024-09."""
    return jsonify(query("SELECT * FROM cwc_bhatsa ORDER BY reading_date"))


@api.get("/bhatsa/yearly")
def bhatsa_yearly():
    """Bhatsa vs its own 10-year norm, by year — sql/06."""
    return jsonify(query_sql_file("06_bhatsa_official.sql"))


@api.get("/system_stock")
def system_stock():
    """Every 7-lake system-total reading on record, sparse and event-driven."""
    return jsonify(query("SELECT * FROM system_stock ORDER BY obs_date"))


@api.get("/validation")
def validation():
    """The project's own 8-check data-integrity report, read live off disk."""
    import json
    from .db import ROOT
    path = ROOT / "docs" / "validation_report.json"
    return jsonify(json.loads(path.read_text(encoding="utf-8")))


@api.get("/summary")
def summary():
    """
    One aggregated payload for the KPI row and risk-analytics panel.
    Every field below is either a direct row from the DB or a plain
    arithmetic combination of two existing verified fields (labelled as
    such) — nothing here is a new measurement.
    """
    stock_history = query("SELECT * FROM system_stock ORDER BY obs_date")
    latest_stock = stock_history[-1] if stock_history else None
    prior_stock = stock_history[-2] if len(stock_history) > 1 else None

    lake_rows = query_sql_file("04_days_of_supply.sql")
    bhatsa_row = next((r for r in lake_rows if r["lake"] == "Bhatsa"), None)
    total_stock_ml = sum(r["stock_ml"] for r in lake_rows)
    total_days_of_supply = round(total_stock_ml / DAILY_DRAW_MLD, 1)

    causes = query_sql_file("02_cause_breakdown.sql")
    events = query_sql_file("01_cut_audit.sql")
    total_events = len(events)
    low_stock_events = sum(1 for e in events if e["stock_band"] == "low (<30%)")

    confidence_counts = query(
        "SELECT confidence, COUNT(*) AS n FROM water_cut_events GROUP BY confidence"
    )

    yoy = query_sql_file("05_year_on_year.sql")
    latest_yoy = yoy[-1] if yoy else None

    # Qualitative risk read: current stock band + whether the most recent
    # event was scarcity-driven. Deliberately not a synthetic numeric score —
    # see docs/findings.md on why this project doesn't fit predictive models.
    current_pct = latest_stock["system_stock_pct"] if latest_stock else None
    if current_pct is None:
        risk_label, risk_basis = "unknown", "no current reading"
    elif current_pct < LOW_STOCK_THRESHOLD:
        risk_label, risk_basis = "elevated", "system stock below 30% of useful capacity"
    elif current_pct < MODERATE_STOCK_THRESHOLD:
        risk_label, risk_basis = "moderate", "system stock in the 30–60% band"
    else:
        risk_label, risk_basis = "low", "system stock above 60% of useful capacity"

    return jsonify({
        "system_capacity_ml": SYSTEM_CAPACITY_ML,
        "daily_draw_mld": DAILY_DRAW_MLD,
        "thresholds": {"low": LOW_STOCK_THRESHOLD, "moderate": MODERATE_STOCK_THRESHOLD},
        "latest_stock": latest_stock,
        "prior_stock": prior_stock,
        "bhatsa": bhatsa_row,
        "total_days_of_supply": total_days_of_supply,
        "cause_breakdown": causes,
        "total_events": total_events,
        "low_stock_events": low_stock_events,
        "confidence_counts": confidence_counts,
        "latest_year_on_year": latest_yoy,
        "risk": {"label": risk_label, "basis": risk_basis},
    })


@api.get("/filters")
def filters():
    """Distinct filter values actually present in the data — no hardcoded lists."""
    lakes_ = [r["lake"] for r in query("SELECT DISTINCT lake FROM lake_reference ORDER BY lake")]
    causes_ = [r["cause_category"] for r in
               query("SELECT DISTINCT cause_category FROM water_cut_events ORDER BY cause_category")]
    years_ = [r["y"] for r in
              query("SELECT DISTINCT substr(event_date,1,4) AS y FROM water_cut_events ORDER BY y")]
    events = query_sql_file("01_cut_audit.sql")
    band_order = ["low (<30%)", "moderate (30-60%)", "high (>60%)", "unusable", "unknown"]
    bands_present = {e["stock_band"] for e in events}
    bands_ = [b for b in band_order if b in bands_present]
    return jsonify({"lakes": lakes_, "causes": causes_, "years": years_, "stock_bands": bands_})
