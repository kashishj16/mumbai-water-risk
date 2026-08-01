"""
06_build_db.py — assemble the SQLite database and run data-integrity checks.

Produces mumbai_water.db plus a validation report. Every check that FAILS is
kept and reported rather than silently dropped -- the failures are part of the
deliverable (see docs/risk_brief.md and the README's Data Quality section).
"""
import csv, sqlite3, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
DB = ROOT / "mumbai_water.db"
SYSTEM_CAPACITY_ML = 1_447_363

# BMC useful (live) storage capacity per lake, in ML.
# Cross-checked: each figure below is implied by the live scrape
# (stock_ml / stock_pct * 100) and agrees with BMC's published per-lake
# capacity. See validation check V5.
LAKE_REFERENCE = [
    # lake,             useful_capacity_ml, treatment_plant,   in_city, notes
    ("Bhatsa",           717037, "Bhandup",        0, "Largest source; fed via Pise weir -> Bhandup WTP"),
    ("Upper Vaitarna",   227076, "Bhandup/Panjrapur", 0, "Also carries hydropower/irrigation obligations"),
    ("Middle Vaitarna",  193530, "Bhandup",        0, "Commissioned 2014"),
    ("Modak Sagar",      128925, "Panjrapur",      0, "Vaitarna river system"),
    ("Tansa",            145080, "Panjrapur",      0, "Oldest of the major sources"),
    ("Vihar",             27698, "Bhandup",        1, "Inside city limits (SGNP)"),
    ("Tulsi",              8046, "Bhandup",        1, "Smallest; inside city limits (SGNP)"),
]

DDL = """
DROP TABLE IF EXISTS lake_reference;
CREATE TABLE lake_reference (
    lake                TEXT PRIMARY KEY,
    useful_capacity_ml  INTEGER NOT NULL,
    treatment_plant     TEXT,
    inside_city_limits  INTEGER,
    notes               TEXT
);

DROP TABLE IF EXISTS lake_snapshot;
CREATE TABLE lake_snapshot (
    obs_date    TEXT NOT NULL,
    lake        TEXT NOT NULL,
    stock_pct   REAL,
    stock_ml    REAL,
    source      TEXT,
    note        TEXT
);

DROP TABLE IF EXISTS system_stock;
CREATE TABLE system_stock (
    obs_date          TEXT PRIMARY KEY,
    system_stock_pct  REAL NOT NULL,
    system_stock_ml   REAL,
    source            TEXT
);

DROP TABLE IF EXISTS water_cut_events;
CREATE TABLE water_cut_events (
    event_date        TEXT NOT NULL,
    pct_cut           INTEGER,
    action            TEXT,
    areas             TEXT,
    stated_reason     TEXT,
    cause_category    TEXT,
    system_stock_pct  REAL,
    stock_as_of       TEXT,
    confidence        TEXT,
    source_url        TEXT,
    note              TEXT
);

DROP TABLE IF EXISTS cwc_bhatsa;
CREATE TABLE cwc_bhatsa (
    reading_date     TEXT PRIMARY KEY,
    frl_m            REAL,
    level_m          REAL,
    live_cap_bcm     REAL,
    live_stock_bcm   REAL,
    live_cap_ml      INTEGER,
    live_stock_ml    INTEGER,
    pct_of_live_cap  REAL,
    pct_last_year    REAL,
    pct_10yr_avg     REAL,
    bulletin_file    TEXT
);
"""


def load_csv(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.executescript(DDL)

    cur.executemany("INSERT INTO lake_reference VALUES (?,?,?,?,?)", LAKE_REFERENCE)

    snap = load_csv(PROC / "live_snapshot.csv")
    seen = set()
    for r in snap:
        key = (r["obs_date"], r["lake"], r["stock_pct"])
        if key in seen:            # tracker prints prior-year figures twice
            continue
        seen.add(key)
        cur.execute("INSERT INTO lake_snapshot VALUES (?,?,?,?,?,?)",
                    (r["obs_date"], r["lake"],
                     float(r["stock_pct"]) if r["stock_pct"] else None,
                     float(r["stock_ml"]) if r["stock_ml"] else None,
                     r["source"], r["note"]))

    for r in load_csv(PROC / "system_stock_points.csv"):
        cur.execute("INSERT OR REPLACE INTO system_stock VALUES (?,?,?,?)",
                    (r["obs_date"], float(r["system_stock_pct"]),
                     float(r["system_stock_ml"]) if r["system_stock_ml"] else None,
                     r["source"]))

    for r in load_csv(PROC / "water_cut_events.csv"):
        cur.execute("INSERT INTO water_cut_events VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (r["event_date"],
                     int(r["pct_cut"]) if r["pct_cut"] else None,
                     r["action"], r["areas"], r["stated_reason"], r["cause_category"],
                     float(r["system_stock_pct"]) if r["system_stock_pct"] else None,
                     r["stock_as_of"] or None, r["confidence"], r["source_url"], r["note"]))

    def f_(v):
        return float(v) if v not in (None, "") else None

    for r in load_csv(PROC / "cwc_bhatsa_series.csv"):
        cur.execute("INSERT OR REPLACE INTO cwc_bhatsa VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (r["reading_date"], f_(r["frl_m"]), f_(r["level_m"]),
                     f_(r["live_cap_bcm"]), f_(r["live_stock_bcm"]),
                     f_(r["live_cap_ml"]), f_(r["live_stock_ml"]),
                     f_(r["pct_of_live_cap"]), f_(r["pct_last_year"]),
                     f_(r["pct_10yr_avg"]), r["bulletin_file"]))

    con.commit()

    # ---------------- validation ----------------
    checks = []

    def chk(cid, desc, sql, expect_zero=True):
        rows = cur.execute(sql).fetchall()
        n = len(rows)
        ok = (n == 0) if expect_zero else (n > 0)
        checks.append({"id": cid, "check": desc, "violations": n,
                       "status": "PASS" if ok else "FAIL",
                       "examples": [str(x) for x in rows[:3]]})

    chk("V1", "stock_pct within 0-100 in lake_snapshot",
        "SELECT * FROM lake_snapshot WHERE stock_pct < 0 OR stock_pct > 100")
    chk("V2", "stock_ml never exceeds the lake's useful capacity",
        """SELECT s.obs_date, s.lake, s.stock_ml, r.useful_capacity_ml
           FROM lake_snapshot s JOIN lake_reference r ON r.lake = s.lake
           WHERE s.stock_ml > r.useful_capacity_ml * 1.001""")
    chk("V3", "system_stock_pct within 0-100",
        "SELECT * FROM system_stock WHERE system_stock_pct < 0 OR system_stock_pct > 100")
    chk("V4", "every water-cut event carries a source URL",
        "SELECT * FROM water_cut_events WHERE source_url IS NULL OR source_url = ''")
    chk("V5", "sum of per-lake useful capacity reconciles to BMC system total (1,447,363 ML)",
        f"""SELECT SUM(useful_capacity_ml) FROM lake_reference
            HAVING ABS(SUM(useful_capacity_ml) - {SYSTEM_CAPACITY_ML}) > {SYSTEM_CAPACITY_ML*0.001}""")
    chk("V6", "per-lake stock_ml sums to the reported system total on the snapshot date",
        """SELECT ABS(SUM(stock_ml) - (SELECT stock_ml FROM lake_snapshot
                                       WHERE lake='SYSTEM_TOTAL' AND obs_date=(
                                         SELECT MAX(obs_date) FROM lake_snapshot)))
           FROM lake_snapshot
           WHERE lake <> 'SYSTEM_TOTAL' AND obs_date=(SELECT MAX(obs_date) FROM lake_snapshot)
           HAVING ABS(SUM(stock_ml) - (SELECT stock_ml FROM lake_snapshot
                                       WHERE lake='SYSTEM_TOTAL' AND obs_date=(
                                         SELECT MAX(obs_date) FROM lake_snapshot))) > 2000""")
    chk("V7", "every event has a cause_category assigned",
        "SELECT * FROM water_cut_events WHERE cause_category IS NULL OR cause_category=''")
    chk("V8", "no event dated in the future",
        "SELECT * FROM water_cut_events WHERE event_date > date('now')")

    rep = ROOT / "docs" / "validation_report.json"
    rep.parent.mkdir(exist_ok=True)
    rep.write_text(json.dumps(checks, indent=2), encoding="utf-8")

    print(f"database: {DB}")
    for t in ("lake_reference", "lake_snapshot", "system_stock",
              "water_cut_events", "cwc_bhatsa"):
        n = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t:<20} {n:>4} rows")

    print("\nvalidation:")
    for c in checks:
        mark = "OK  " if c["status"] == "PASS" else "FAIL"
        print(f"  [{mark}] {c['id']} {c['check']}")
        if c["status"] == "FAIL":
            for e in c["examples"]:
                print(f"          -> {e[:110]}")
    npass = sum(1 for c in checks if c["status"] == "PASS")
    print(f"\n  {npass}/{len(checks)} checks passed  (report: {rep})")
    con.close()


if __name__ == "__main__":
    main()
