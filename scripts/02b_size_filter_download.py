"""
02b_size_filter_download.py — separate reservoir bulletins from flood bulletins
by SIZE, then download only the real ones.

Why: CWC filenames are unreliable. The weekly Reservoir Storage Bulletin is a
18-26 page document (~0.7-4.7 MB). The weekly Flood Bulletin shares the same
directory and an overlapping naming scheme but is 1-2 pages (~90 KB). Filename
matching pulled in 84 flood bulletins on the first pass; a HEAD request on
Content-Length separates them for almost no bandwidth.

Pipeline: candidates -> HEAD (size) -> download survivors -> content verify.
"""
import csv, time, sys
from datetime import date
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

MIN_BYTES = 400_000       # reservoir bulletins are far above this; flood ones far below
DELAY = 1.2


def candidates():
    """All date-parseable PDF URLs from CDX, no keyword filter (names lie)."""
    sys.path.insert(0, str(Path(__file__).parent))
    from importlib import import_module
    m = import_module("01_discover_cwc") if False else None
    # re-query CDX directly, keeping every dated PDF
    import re
    from datetime import date as D

    def pd_(name):
        n = name.lower()
        for pat, order in [(r"(\d{2})-(\d{2})-(\d{4})", "dmy"),
                           (r"(\d{2})(\d{2})(\d{4})", "dmy"),
                           (r"(\d{4})-(\d{2})-(\d{2})", "ymd")]:
            for mm in re.finditer(pat, n):
                g = mm.groups()
                try:
                    if order == "dmy":
                        d, mo, y = int(g[0]), int(g[1]), int(g[2])
                    else:
                        y, mo, d = int(g[0]), int(g[1]), int(g[2])
                    if 2015 <= y <= 2026 and 1 <= mo <= 12 and 1 <= d <= 31:
                        return D(y, mo, d)
                except ValueError:
                    continue
        return None

    base = "https://web.archive.org/cdx/search/cdx"
    params = {"url": "cwc.gov.in/sites/default/files/*", "output": "json",
              "fl": "original", "collapse": "urlkey",
              "filter": "original:.*\\.pdf$", "limit": 60000}
    rows = []
    for a in range(5):
        try:
            r = S.get(base, params=params, timeout=240)
            if r.status_code == 429:
                time.sleep(15 * (a + 1)); continue
            r.raise_for_status(); rows = r.json(); break
        except Exception as e:
            print(f"  cdx retry {a+1}: {type(e).__name__}"); time.sleep(10)
    if rows and rows[0] and rows[0][0] == "original":
        rows = rows[1:]
    print(f"  CDX archived PDFs: {len(rows)}")

    out = {}
    for row in rows:
        u = row[0]
        nm = u.rsplit("/", 1)[-1].lower()
        if "rlmaddress" in nm:
            continue
        d = pd_(nm)
        if not d:
            continue
        # analytical window: monsoon + shoulder months only
        if not (5 <= d.month <= 11):
            continue
        out.setdefault(d, u)
    print(f"  dated, May-Nov, unique dates: {len(out)}")
    return out


def head_size(url):
    for u in (url, "https://web.archive.org/web/2id_/" + url):
        try:
            r = S.head(u, timeout=60, allow_redirects=True)
            n = int(r.headers.get("Content-Length", 0))
            if r.status_code == 200 and n > 0:
                return n, u
        except Exception:
            pass
    return 0, url


def main():
    have = {p.stem for p in PDFDIR.glob("*.pdf") if p.stat().st_size >= MIN_BYTES}
    print(f"already have {len(have)} large (reservoir-sized) PDFs")

    cands = candidates()
    todo = {d: u for d, u in cands.items() if d.isoformat() not in have}
    print(f"probing {len(todo)} candidates with HEAD...\n")

    keep = []
    for i, (d, u) in enumerate(sorted(todo.items()), 1):
        n, ru = head_size(u)
        if n >= MIN_BYTES:
            keep.append((d, ru, n))
        if i % 25 == 0 or i == len(todo):
            print(f"  probed {i}/{len(todo)}  reservoir-sized so far: {len(keep)}")
        time.sleep(0.4)

    print(f"\n{len(keep)} candidates pass the size gate. Downloading...\n")
    log = CWC / "download_log.csv"
    ok = fail = 0
    with open(log, "a", newline="", encoding="utf-8") as lf:
        w = csv.writer(lf)
        for i, (d, u, n) in enumerate(keep, 1):
            dest = PDFDIR / f"{d.isoformat()}.pdf"
            try:
                r = S.get(u, timeout=240)
                if r.status_code == 200 and r.content[:4] == b"%PDF":
                    dest.write_bytes(r.content); ok += 1
                    w.writerow([d.isoformat(), "ok", len(r.content), u])
                else:
                    fail += 1; w.writerow([d.isoformat(), "FAILED", 0, u])
            except Exception:
                fail += 1; w.writerow([d.isoformat(), "FAILED", 0, u])
            if i % 10 == 0 or i == len(keep):
                print(f"  [{i}/{len(keep)}] ok={ok} failed={fail}")
                lf.flush()
            time.sleep(DELAY)

    big = [p for p in PDFDIR.glob("*.pdf") if p.stat().st_size >= MIN_BYTES]
    print(f"\ndone. reservoir-sized PDFs on disk: {len(big)}")


if __name__ == "__main__":
    main()
