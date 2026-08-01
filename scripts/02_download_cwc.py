"""
02_download_cwc.py — download a targeted subset of CWC weekly bulletins.

Selection rule (keeps the download ~100 files instead of ~290):
  * every bulletin in Jun-Oct  -> monsoon fill trajectory, the analytical core
  * every bulletin within +/-4 weeks of a known BMC water-cut announcement
  * the bulletin nearest 1 October each year -> the "did the monsoon deliver" mark

Files are cached to data/raw/cwc/pdf/ and NEVER re-downloaded. Raw bytes are
immutable; all parsing happens downstream in 03_parse_cwc.py.
"""
import csv, time, sys
from datetime import date, timedelta
from pathlib import Path
import requests, urllib3

urllib3.disable_warnings()
ROOT = Path(__file__).resolve().parents[1]
CWC = ROOT / "data" / "raw" / "cwc"
PDFDIR = CWC / "pdf"
PDFDIR.mkdir(parents=True, exist_ok=True)

S = requests.Session()
S.headers["User-Agent"] = "mumbai-water-risk/1.0 (portfolio research; contact via github)"
S.verify = False

# Known / suspected BMC water-cut announcement dates. Used only to widen PDF
# selection around interesting periods -- the authoritative event table is
# built separately in 04_build_events.py.
CUT_DATES = [
    date(2019, 11, 15),
    date(2021, 7, 12),
    date(2022, 8, 1),
    date(2024, 5, 30),
    date(2024, 6, 5),
    date(2025, 6, 15),
]

DELAY = 2.5  # seconds between requests - be a good citizen


def select(rows):
    keep = {}
    oct_target = {}
    for d, url in rows:
        take = False
        if 6 <= d.month <= 10:
            take = True
        for c in CUT_DATES:
            if abs((d - c).days) <= 28:
                take = True
        if take:
            keep[d] = url
        # nearest-to-1-Oct tracker
        tgt = date(d.year, 10, 1)
        cur = oct_target.get(d.year)
        if cur is None or abs((d - tgt).days) < abs((cur[0] - tgt).days):
            oct_target[d.year] = (d, url)
    for y, (d, url) in oct_target.items():
        keep[d] = url
    return sorted(keep.items())


def fetch(url, dest: Path):
    """Try the live URL, then fall back to a Wayback raw-content replay."""
    attempts = [url]
    if "web.archive.org" not in url:
        # id_ suffix asks Wayback for the original bytes, not the wrapped page
        attempts.append("https://web.archive.org/web/2id_/" + url)
    for u in attempts:
        for retry in range(3):
            try:
                r = S.get(u, timeout=180, allow_redirects=True)
                if r.status_code == 429:
                    time.sleep(12 * (retry + 1)); continue
                if r.status_code == 200 and r.content[:4] == b"%PDF":
                    dest.write_bytes(r.content)
                    return True, len(r.content), u
                break
            except Exception:
                time.sleep(6)
    return False, 0, url


def main():
    src = CWC / "bulletin_urls.csv"
    rows = []
    with open(src, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append((date.fromisoformat(r["bulletin_date"]), r["url"]))

    chosen = select(rows)
    print(f"available: {len(rows)} bulletins -> selected: {len(chosen)}")
    yrs = {}
    for d, _ in chosen:
        yrs[d.year] = yrs.get(d.year, 0) + 1
    print("  by year: " + ", ".join(f"{y}:{c}" for y, c in sorted(yrs.items())))

    log = CWC / "download_log.csv"
    have = set(p.stem for p in PDFDIR.glob("*.pdf"))
    ok = skip = fail = 0
    with open(log, "w", newline="", encoding="utf-8") as lf:
        w = csv.writer(lf)
        w.writerow(["bulletin_date", "status", "bytes", "resolved_url"])
        for i, (d, url) in enumerate(chosen, 1):
            stem = d.isoformat()
            dest = PDFDIR / f"{stem}.pdf"
            if stem in have:
                skip += 1
                w.writerow([stem, "cached", dest.stat().st_size, url]); continue
            good, n, ru = fetch(url, dest)
            if good:
                ok += 1
                w.writerow([stem, "ok", n, ru])
            else:
                fail += 1
                w.writerow([stem, "FAILED", 0, url])
            if i % 10 == 0 or i == len(chosen):
                print(f"  [{i}/{len(chosen)}] ok={ok} cached={skip} failed={fail}")
            sys.stdout.flush()
            time.sleep(DELAY)

    print(f"\ndone: ok={ok} cached={skip} failed={fail}")
    print(f"  pdfs in {PDFDIR}: {len(list(PDFDIR.glob('*.pdf')))}")
    print(f"  log: {log}")


if __name__ == "__main__":
    main()
