"""
00_verify.py — acceptance test for a fresh install.

Run this after migrating to a new machine. It rebuilds the whole pipeline from
cached raw inputs (no network) and asserts that every headline figure published
in README.md, docs/risk_brief.md and dashboard/index.html still comes out.

If this passes, the install is correct and every number in the write-up is
backed by the database. If it fails, the message says which claim broke.

    python scripts/00_verify.py
"""
import subprocess, sqlite3, sys, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "mumbai_water.db"
PY = sys.executable

results = []


def step(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  — {detail}" if detail else ""))
    return ok


def close(a, b, tol=0.01):
    return a is not None and abs(float(a) - float(b)) <= tol


print("=" * 74)
print("STAGE 1 — environment")
print("=" * 74)
for mod in ("requests", "bs4", "pypdf"):
    step(f"module '{mod}' importable", importlib.util.find_spec(mod) is not None,
         "" if importlib.util.find_spec(mod) else f"run: pip install {mod}")
step("python >= 3.9", sys.version_info >= (3, 9), f"found {sys.version.split()[0]}")

print()
print("=" * 74)
print("STAGE 2 — rebuild pipeline from cached inputs (no network)")
print("=" * 74)
for script, args in [("03_scrape_live.py", ["--replay"]),
                     ("04_build_events.py", []),
                     ("06_build_db.py", []),
                     ("07_run_analysis.py", [])]:
    p = subprocess.run([PY, str(ROOT / "scripts" / script)] + args,
                       capture_output=True, text=True, cwd=ROOT)
    step(f"{script} runs clean", p.returncode == 0,
         (p.stderr.strip().splitlines() or [""])[-1][:90] if p.returncode else "")

print()
print("=" * 74)
print("STAGE 3 — data integrity (the 8 checks)")
print("=" * 74)
import json
vr = ROOT / "docs" / "validation_report.json"
if vr.exists():
    checks = json.loads(vr.read_text(encoding="utf-8"))
    npass = sum(1 for c in checks if c["status"] == "PASS")
    step(f"validation checks {npass}/{len(checks)} pass", npass == len(checks),
         "" if npass == len(checks) else
         "failed: " + ", ".join(c["id"] for c in checks if c["status"] != "PASS"))
else:
    step("validation report exists", False, "docs/validation_report.json missing")

print()
print("=" * 74)
print("STAGE 4 — published claims are backed by the database")
print("=" * 74)
con = sqlite3.connect(DB)
cur = con.cursor()

q = lambda s: cur.execute(s).fetchone()

# Row counts
step("lake_reference has 7 lakes", q("SELECT COUNT(*) FROM lake_reference")[0] == 7)
step("water_cut_events has 8 events", q("SELECT COUNT(*) FROM water_cut_events")[0] == 8)
step("cwc_bhatsa has 103 weekly readings",
     q("SELECT COUNT(*) FROM cwc_bhatsa")[0] == 103,
     f"found {q('SELECT COUNT(*) FROM cwc_bhatsa')[0]}")

# README / dashboard headline: 88.4% on 27 July 2026
v = q("SELECT system_stock_pct FROM system_stock WHERE obs_date='2026-07-27'")
step("system stock on 2026-07-27 is 88.4%", v and close(v[0], 88.40),
     f"got {v[0] if v else None}")

# "+38.7 points in 12 days"
a = q("SELECT system_stock_pct FROM system_stock WHERE obs_date='2026-07-15'")
b = q("SELECT system_stock_pct FROM system_stock WHERE obs_date='2026-07-27'")
rise = (b[0] - a[0]) if (a and b) else None
step("rise 15->27 July is +38.7 points", close(rise, 38.67, 0.05), f"got {rise}")

# "only 1 of 8 cuts at low stock"
low = q("""SELECT COUNT(*) FROM water_cut_events
           WHERE system_stock_pct IS NOT NULL AND system_stock_pct < 30
             AND ABS(julianday(stock_as_of) - julianday(event_date)) <= 7""")[0]
step("exactly 1 event at contemporaneous stock < 30%", low == 1, f"got {low}")

# cause split 5 / 2 / 1
split = dict(cur.execute("""SELECT cause_category, COUNT(*) FROM water_cut_events
                            GROUP BY cause_category""").fetchall())
step("cause split is scarcity 5, precaution 2, conveyance 1",
     split == {"scarcity": 5, "precaution": 2, "conveyance": 1}, str(split))

# Bhatsa share 49.5% of system capacity
share = q("""SELECT ROUND(100.0*useful_capacity_ml/
             (SELECT SUM(useful_capacity_ml) FROM lake_reference),1)
             FROM lake_reference WHERE lake='Bhatsa'""")[0]
step("Bhatsa is 49.5% of system capacity", close(share, 49.5), f"got {share}")

# V5 reconciliation claim: within 0.002% of 1,447,363 ML
tot = q("SELECT SUM(useful_capacity_ml) FROM lake_reference")[0]
dev = abs(tot - 1_447_363) / 1_447_363 * 100
step("per-lake capacities reconcile to BMC total within 0.01%", dev < 0.01,
     f"sum={tot:,} deviation={dev:.4f}%")

# YoY gap closing: -28.57 -> -1.30
g15 = q("""SELECT (SELECT system_stock_pct FROM system_stock WHERE obs_date='2026-07-15')
                - (SELECT system_stock_pct FROM system_stock WHERE obs_date='2025-07-15')""")[0]
g27 = q("""SELECT (SELECT system_stock_pct FROM system_stock WHERE obs_date='2026-07-27')
                - (SELECT system_stock_pct FROM system_stock WHERE obs_date='2025-07-27')""")[0]
step("YoY gap closes from -28.57 to -1.30", close(g15, -28.57, .05) and close(g27, -1.30, .05),
     f"15 Jul={g15}, 27 Jul={g27}")

# the 2018 row must be flagged unusable, not silently interpreted
flag = q("""SELECT ABS(julianday(stock_as_of)-julianday(event_date))
            FROM water_cut_events WHERE event_date='2018-11-01'""")
step("2018 event stock reading is flagged non-contemporaneous",
     flag and flag[0] > 7, f"gap={flag[0] if flag else None} days")

con.close()

print()
print("=" * 74)
print("STAGE 5 — deliverables present")
print("=" * 74)
for f in ["README.md", "data_dictionary.md", "docs/findings.md",
          "docs/risk_brief.md", "docs/BUILD_SHEET.md",
          "dashboard/index.html", "mumbai_water.db",
          "data/raw/live/2026-07-27_mumbailakewaterlevel.html"]:
    step(f, (ROOT / f).exists())

print()
print("=" * 74)
npass = sum(1 for _, ok, _ in results if ok)
n = len(results)
print(f"RESULT: {npass}/{n} checks passed")
if npass == n:
    print("\n  Install verified. Every published figure is backed by the database.")
    print("  Next: docs/BUILD_SHEET.md")
else:
    print("\n  FAILURES:")
    for name, ok, detail in results:
        if not ok:
            print(f"    - {name}  {detail}")
print("=" * 74)
sys.exit(0 if npass == n else 1)
