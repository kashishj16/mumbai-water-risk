"""
05b_parse_bhatsa.py — structured extraction of Bhatsa from CWC bulletins.

Decoded column layout (CWC Reservoir Storage Bulletin, western-region table):

  56 BHATSA 142.07 125.35 0.942 0.548 06-08-2020 58 89 80 29.378 15
  |  |      |      |      |     |     |          |  |  |
  |  |      FRL    level  live  live  reading    %  %  % 10-yr avg
  |  name          (m)    cap   stock date       cur last
  S.No                    BCM   BCM                  yr

Anchor on the embedded DD-MM-YYYY reading date: the four numbers immediately
before it are FRL / level / live capacity / live storage, and the three
immediately after are current % / last-year % / 10-year-average %.

Units: CWC reports BCM. 1 BCM = 1,000,000 ML.
CWC's live capacity for Bhatsa (0.942 BCM = 942,000 ML) is the DAM's live
capacity. BMC's useful share is 717,037 ML, because Bhatsa also serves
irrigation and Thane municipal draw. We keep CWC's own denominator and never
mix the two -- see README "Units and denominators".
"""
import csv, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDFDIR = ROOT / "data" / "raw" / "cwc" / "pdf"
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)

DATE_RE = re.compile(r"\b(\d{2})-(\d{2})-(\d{4})\b")
NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")
BCM_TO_ML = 1_000_000


def parse_line(line):
    m = DATE_RE.search(line)
    if not m:
        return None
    d, mo, y = m.groups()
    reading_date = f"{y}-{mo}-{d}"
    before = NUM_RE.findall(line[:m.start()])
    after = NUM_RE.findall(line[m.end():])
    # drop the fragments of the date itself if the regex caught them
    before = [b for b in before if b not in (d, mo, y)]
    if len(before) < 4 or len(after) < 1:
        return None
    frl, level, cap_bcm, stock_bcm = (float(x) for x in before[-4:])
    # sanity: capacities are sub-10 BCM, levels are tens-to-hundreds of metres
    if not (0 < cap_bcm < 10 and 0 <= stock_bcm <= cap_bcm * 1.05):
        return None
    pct_cur = float(after[0]) if after else None
    pct_last = float(after[1]) if len(after) > 1 else None
    pct_avg10 = float(after[2]) if len(after) > 2 else None
    if pct_cur is not None and not (0 <= pct_cur <= 100):
        return None
    return dict(reading_date=reading_date, frl_m=frl, level_m=level,
                live_cap_bcm=cap_bcm, live_stock_bcm=stock_bcm,
                live_stock_ml=round(stock_bcm * BCM_TO_ML),
                live_cap_ml=round(cap_bcm * BCM_TO_ML),
                pct_of_live_cap=pct_cur, pct_last_year=pct_last,
                pct_10yr_avg=pct_avg10)


def main():
    from pypdf import PdfReader
    pdfs = sorted(p for p in PDFDIR.glob("*.pdf") if p.stat().st_size >= 400_000)
    print(f"scanning {len(pdfs)} reservoir-sized bulletins")

    best = {}   # reading_date -> row (prefer the row with the most fields filled)
    for i, p in enumerate(pdfs, 1):
        try:
            rd = PdfReader(str(p))
            txt = "\n".join((pg.extract_text() or "") for pg in rd.pages)
        except Exception:
            continue
        for line in txt.splitlines():
            if not re.search(r"bhatsa", line, re.I):
                continue
            row = parse_line(line)
            if not row:
                continue
            row["bulletin_file"] = p.stem
            k = row["reading_date"]
            cur = best.get(k)
            score = sum(v is not None for v in row.values())
            if cur is None or score > cur["_score"]:
                row["_score"] = score
                best[k] = row
        if i % 60 == 0:
            print(f"  {i}/{len(pdfs)} unique reading dates: {len(best)}")

    rows = [ {k: v for k, v in r.items() if k != "_score"}
             for _, r in sorted(best.items()) ]
    cols = ["reading_date", "frl_m", "level_m", "live_cap_bcm", "live_stock_bcm",
            "live_cap_ml", "live_stock_ml", "pct_of_live_cap", "pct_last_year",
            "pct_10yr_avg", "bulletin_file"]
    out = PROC / "cwc_bhatsa_series.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c) for c in cols})

    print(f"\nextracted {len(rows)} weekly Bhatsa observations -> {out}")
    if rows:
        import collections
        yrs = collections.Counter(r["reading_date"][:4] for r in rows)
        print("  by year:", dict(sorted(yrs.items())))
        print(f"  range: {rows[0]['reading_date']} -> {rows[-1]['reading_date']}")
        print("\n  sample:")
        for r in rows[:3] + rows[-2:]:
            print(f"    {r['reading_date']}  level={r['level_m']}m  "
                  f"stock={r['live_stock_bcm']} BCM  {r['pct_of_live_cap']}% "
                  f"(last yr {r['pct_last_year']}%, 10yr avg {r['pct_10yr_avg']}%)")


if __name__ == "__main__":
    main()
