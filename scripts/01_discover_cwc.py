"""
01_discover_cwc.py — find CWC weekly Reservoir Bulletin PDF URLs.

CWC publishes a weekly reservoir bulletin but the filenames are inconsistent
(bulletin-08-05-2025.pdf, fb-01052025.pdf, 20032025-fb.pdf, ...), and the live
page only lists the most recent ~26. So we discover URLs two ways:

  A. scrape the live bulletin index page
  B. query the Wayback CDX API for every archived PDF under
     cwc.gov.in/sites/default/files/ and keep the ones whose filename parses
     as a date

Output: data/raw/cwc/bulletin_urls.csv  (url, bulletin_date, source)
"""
import re, csv, time, sys
from datetime import date
from pathlib import Path
import requests, urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings()
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "cwc"
OUT.mkdir(parents=True, exist_ok=True)

S = requests.Session()
S.headers["User-Agent"] = "mumbai-water-risk/1.0 (portfolio research; contact via github)"
S.verify = False

INDEX = "https://cwc.gov.in/reservoir-level-storage-bulletin"


def parse_date_from_name(name: str):
    """Pull a bulletin date out of the messy filename. Returns date or None."""
    n = name.lower()
    pats = [
        (r"(\d{2})-(\d{2})-(\d{4})", "dmy"),   # bulletin-08-05-2025
        (r"(\d{2})(\d{2})(\d{4})",   "dmy"),   # fb-01052025 / 20032025-fb
        (r"(\d{4})-(\d{2})-(\d{2})", "ymd"),
    ]
    for pat, order in pats:
        for m in re.finditer(pat, n):
            g = m.groups()
            try:
                if order == "dmy":
                    d, mo, y = int(g[0]), int(g[1]), int(g[2])
                else:
                    y, mo, d = int(g[0]), int(g[1]), int(g[2])
                if 2005 <= y <= 2026 and 1 <= mo <= 12 and 1 <= d <= 31:
                    return date(y, mo, d)
            except ValueError:
                continue
    return None


def from_live_index():
    found = {}
    try:
        r = S.get(INDEX, timeout=90)
        r.raise_for_status()
    except Exception as e:
        print(f"  live index failed: {e}")
        return found
    soup = BeautifulSoup(r.text, "html.parser")
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not href.lower().endswith(".pdf"):
            continue
        if href.startswith("/"):
            href = "https://cwc.gov.in" + href
        d = parse_date_from_name(href.rsplit("/", 1)[-1])
        if d:
            found[href] = d
    print(f"  live index: {len(found)} dated PDFs")
    return found


def from_wayback():
    found = {}
    base = "https://web.archive.org/cdx/search/cdx"
    params = {
        "url": "cwc.gov.in/sites/default/files/*",
        "output": "json",
        "fl": "original",
        "collapse": "urlkey",
        "filter": "original:.*\\.pdf$",
        "limit": 60000,
    }
    for attempt in range(5):
        try:
            r = S.get(base, params=params, timeout=240)
            if r.status_code == 429:
                print(f"  wayback 429, backing off ({attempt+1}/5)")
                time.sleep(15 * (attempt + 1)); continue
            r.raise_for_status()
            rows = r.json()
            break
        except Exception as e:
            print(f"  wayback retry {attempt+1}: {type(e).__name__}")
            time.sleep(10)
    else:
        print("  wayback: FAILED")
        return found

    if rows and rows[0] and rows[0][0] == "original":
        rows = rows[1:]
    print(f"  wayback: {len(rows)} archived PDFs under /sites/default/files/")

    # CWC publishes TWO unrelated weekly PDFs under the same directory:
    #   * the Reservoir Storage Bulletin  -> what we want ("bulletin-...")
    #   * the Flood Bulletin              -> "fb-", "-fb", "fbpdf" (Lower Krishna
    #     Division flood forecasting; contains no reservoir storage table)
    # Matching "fb" pulled in 84 flood bulletins on the first run. Exclude them.
    INCLUDE = ("bulletin", "reservoir", "storage", "wsb")
    EXCLUDE = ("fb", "flood", "rlmaddress")
    for row in rows:
        url = row[0]
        name = url.rsplit("/", 1)[-1].lower()
        if any(k in name for k in EXCLUDE):
            continue
        if not any(k in name for k in INCLUDE):
            continue
        d = parse_date_from_name(name)
        if d:
            found[url] = d
    print(f"  wayback: {len(found)} look like dated bulletins")
    return found


def main():
    print("Discovering CWC bulletin URLs")
    print("A. live index page")
    urls = from_live_index()
    print("B. wayback CDX")
    urls.update(from_wayback())

    # de-duplicate: one URL per bulletin date (prefer live cwc.gov.in over archived)
    by_date = {}
    for u, d in urls.items():
        prev = by_date.get(d)
        if prev is None or ("web.archive.org" in prev and "web.archive.org" not in u):
            by_date[d] = u

    rows = sorted(by_date.items())
    path = OUT / "bulletin_urls.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["bulletin_date", "url"])
        for d, u in rows:
            w.writerow([d.isoformat(), u])

    print(f"\n  unique bulletin dates: {len(rows)}")
    if rows:
        print(f"  range: {rows[0][0]} -> {rows[-1][0]}")
        years = {}
        for d, _ in rows:
            years[d.year] = years.get(d.year, 0) + 1
        print("  by year: " + ", ".join(f"{y}:{c}" for y, c in sorted(years.items())))
    print(f"  wrote {path}")


if __name__ == "__main__":
    main()
