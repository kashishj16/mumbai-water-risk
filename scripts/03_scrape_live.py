"""
03_scrape_live.py — capture today's 7-lake snapshot from public trackers.

Both sources republish the BMC Hydraulic Engineer's Department 6 a.m. reading.
mumbailakewaterlevel.in/robots.txt is "User-agent: * / Allow: /" (checked
2026-07-27), so crawling is permitted; we take one page, cache the raw HTML,
and never re-request it.

Bonus: the tracker prints the SAME-DATE figure for the two prior years, so a
single fetch yields three observations, not one.

Output: data/raw/live/<date>_<host>.html   (immutable raw)
        data/processed/live_snapshot.csv
"""
import re, csv, json, sys
from datetime import date
from pathlib import Path
import requests, urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings()
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "live"
PROC = ROOT / "data" / "processed"
RAW.mkdir(parents=True, exist_ok=True)
PROC.mkdir(parents=True, exist_ok=True)

S = requests.Session()
S.headers["User-Agent"] = "mumbai-water-risk/1.0 (portfolio research; contact via github)"
S.verify = False

LAKES = ["Bhatsa", "Upper Vaitarna", "Middle Vaitarna", "Modak Sagar",
         "Tansa", "Vihar", "Tulsi"]
ALIASES = {"Vehar": "Vihar", "Modaksagar": "Modak Sagar",
           "Upper Vaitrana": "Upper Vaitarna"}

# --- REPLAY MODE -------------------------------------------------------------
# By default this script fetches TODAY's reading, which means running it on a
# later date produces different numbers and silently desynchronises the README,
# the dashboard and the database from each other.
#
# Run with --replay to rebuild the snapshot from the cached raw HTML already in
# data/raw/live/ instead. No network, byte-identical output every time. This is
# the mode that makes the published figures reproducible, and the mode the
# verification script uses.
#
#     python scripts/03_scrape_live.py --replay
# -----------------------------------------------------------------------------
REPLAY = "--replay" in sys.argv

# The canonical snapshot date. In replay mode we pin to the newest cached
# capture rather than to the wall clock, so results never drift.
def _canonical_date():
    caps = sorted(RAW.glob("*_mumbailakewaterlevel.html"))
    if REPLAY:
        if not caps:
            sys.exit("--replay needs a cached capture in data/raw/live/ and none was found")
        return caps[-1].name.split("_")[0]
    return date.today().isoformat()

TODAY = _canonical_date()


def cache(url, tag):
    dest = RAW / f"{TODAY}_{tag}.html"
    if dest.exists():
        print(f"  replaying cached capture: {dest.name}")
        return dest.read_text(encoding="utf-8", errors="replace")
    if REPLAY:
        sys.exit(f"--replay: no cached capture for {TODAY} ({dest.name})")
    r = S.get(url, timeout=90)
    r.raise_for_status()
    dest.write_text(r.text, encoding="utf-8")
    print(f"  fetched {url} -> {dest.name} ({len(r.text)} chars)")
    return r.text


def num(s):
    s = s.replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def parse_tracker(html):
    """Extract per-lake pct/volume plus system total and prior-year same-date."""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    out = []

    for lake in LAKES:
        variants = [lake] + [k for k, v in ALIASES.items() if v == lake]
        for v in variants:
            # e.g. "Bhatsa (BMC) is 73.51% full (5,27,087 ML)"
            m = re.search(
                rf"{re.escape(v)}[^.]{{0,60}}?([\d.]+)\s*%[^.]{{0,40}}?\(?([\d,]+)\s*ML",
                text, re.I)
            if not m:
                m = re.search(rf"{re.escape(v)}\D{{0,40}}?([\d.]+)\s*%", text, re.I)
            if m:
                pct = num(m.group(1))
                vol = num(m.group(2)) if m.lastindex and m.lastindex >= 2 else None
                if pct is not None and 0 <= pct <= 100:
                    out.append({"lake": lake, "stock_pct": pct, "stock_ml": vol})
                break

    total = None
    mt = re.search(r"([\d.]+)\s*%\s*(?:full)?[^.]{0,60}?([\d,]{7,})\s*ML", text, re.I)
    if mt:
        total = {"stock_pct": num(mt.group(1)), "stock_ml": num(mt.group(2))}

    # same-date prior years, e.g. "89.7% in 2025, 71.95% in 2024"
    priors = [{"year": int(y), "stock_pct": num(p)}
              for p, y in re.findall(r"([\d.]+)\s*%\s*(?:full\s*)?in\s*(20\d\d)", text, re.I)]

    return out, total, priors


def main():
    print("Scraping live 7-lake snapshot")
    rows = []

    html = cache("https://mumbailakewaterlevel.in/", "mumbailakewaterlevel")
    lakes, total, priors = parse_tracker(html)
    print(f"  parsed lakes: {len(lakes)} | total: {total} | prior-years: {priors}")
    for r in lakes:
        rows.append({"obs_date": TODAY, "lake": r["lake"],
                     "stock_pct": r["stock_pct"], "stock_ml": r["stock_ml"],
                     "source": "mumbailakewaterlevel.in", "note": "live snapshot"})
    if total:
        rows.append({"obs_date": TODAY, "lake": "SYSTEM_TOTAL",
                     "stock_pct": total["stock_pct"], "stock_ml": total["stock_ml"],
                     "source": "mumbailakewaterlevel.in", "note": "live snapshot"})
    for p in priors:
        rows.append({"obs_date": f"{p['year']}-{TODAY[5:]}", "lake": "SYSTEM_TOTAL",
                     "stock_pct": p["stock_pct"], "stock_ml": None,
                     "source": "mumbailakewaterlevel.in",
                     "note": "same-date prior-year figure printed on tracker"})

    out = PROC / "live_snapshot.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["obs_date", "lake", "stock_pct",
                                          "stock_ml", "source", "note"])
        w.writeheader()
        w.writerows(rows)
    print(f"\n  wrote {len(rows)} rows -> {out}")
    for r in rows:
        print(f"    {r['obs_date']}  {r['lake']:<16} {r['stock_pct']}%  {r['stock_ml']}")


if __name__ == "__main__":
    main()
