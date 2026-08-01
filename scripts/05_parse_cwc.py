"""
05_parse_cwc.py — extract Bhatsa (and Vaitarna) live storage from CWC bulletins.

CWC reports live storage in BCM (billion cubic metres). 1 BCM = 1,000,000 ML.

IMPORTANT UNITS NOTE, carried into the README:
CWC's "live capacity at FRL" for Bhatsa (~0.94 BCM = 940,000 ML) is the DAM's
live capacity. BMC's useful storage for Bhatsa is 717,037 ML -- BMC's share is
smaller than the dam's total because Bhatsa also serves irrigation and Thane
municipal draw. We therefore compute pct_of_cwc_capacity from CWC's own
denominator and never mix the two bases.

Run with --dump to print raw matched lines for column inspection.
"""
import re, csv, sys, io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDFDIR = ROOT / "data" / "raw" / "cwc" / "pdf"
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)

TARGETS = {"bhatsa": "Bhatsa", "vaitarna": "Vaitarna"}
NUM = re.compile(r"-?\d+(?:\.\d+)?")


def pdf_text(path: Path) -> str:
    from pypdf import PdfReader
    try:
        rd = PdfReader(str(path))
    except Exception:
        return ""
    parts = []
    for pg in rd.pages:
        try:
            t = pg.extract_text() or ""
        except Exception:
            t = ""
        # only keep pages that could hold the western-region table
        if any(k in t for k in ("Bhatsa", "Vaitarna", "Maharashtra", "MAHARASHTRA")):
            parts.append(t)
    return "\n".join(parts)


def parse_one(path: Path, dump=False):
    txt = pdf_text(path)
    if not txt:
        return []
    rows = []
    for line in txt.splitlines():
        low = line.lower()
        for key, name in TARGETS.items():
            if key not in low:
                continue
            nums = [float(x) for x in NUM.findall(line)]
            if dump:
                print(f"    [{path.stem}] {name}: {line.strip()[:120]}")
                print(f"        nums={nums}")
            if len(nums) >= 2:
                rows.append({
                    "bulletin_date": path.stem,
                    "reservoir": name,
                    "raw_line": line.strip()[:200],
                    "n_numbers": len(nums),
                    "numbers": "|".join(str(n) for n in nums),
                })
    return rows


def main():
    dump = "--dump" in sys.argv
    pdfs = sorted(PDFDIR.glob("*.pdf"))
    print(f"parsing {len(pdfs)} bulletins from {PDFDIR}")
    allrows, empty = [], 0
    for i, p in enumerate(pdfs, 1):
        r = parse_one(p, dump=dump and i <= 3)
        if not r:
            empty += 1
        allrows.extend(r)
        if i % 20 == 0 or i == len(pdfs):
            print(f"  [{i}/{len(pdfs)}] rows={len(allrows)} no-match={empty}")

    out = PROC / "cwc_raw_lines.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["bulletin_date", "reservoir", "raw_line",
                                          "n_numbers", "numbers"])
        w.writeheader(); w.writerows(allrows)
    print(f"\nwrote {len(allrows)} raw matched lines -> {out}")

    from collections import Counter
    print("\ncolumn-count distribution (tells us the table shape):")
    for res in ("Bhatsa", "Vaitarna"):
        c = Counter(r["n_numbers"] for r in allrows if r["reservoir"] == res)
        print(f"  {res:<10} {dict(sorted(c.items()))}")
    print("\nsample lines:")
    seen = set()
    for r in allrows:
        k = (r["reservoir"], r["n_numbers"])
        if k in seen:
            continue
        seen.add(k)
        print(f"  {r['bulletin_date']} {r['reservoir']} n={r['n_numbers']}")
        print(f"    {r['raw_line'][:130]}")
        if len(seen) > 7:
            break


if __name__ == "__main__":
    main()
