"""
04_build_events.py — the water-cut event table (the project's outcome variable).

Hand-assembled from news archives and BMC statements. There is no machine-
readable source for this anywhere; every row carries its citation and a
confidence flag so the analysis can be restricted to verified rows.

cause_category is the analytical contribution of this project:
  scarcity     - BMC's stated reason is low storage
  conveyance   - infrastructure/pumping/treatment failure; storage not the cause
  precaution   - storage adequate, cut imposed or retained on forecast risk
  unclear      - reason not stated or sources conflict

confidence:
  verified  - date + reason + stock confirmed from a dated primary/news source
  reported  - widely reported but exact date or stock not pinned
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

SYSTEM_CAPACITY_ML = 1_447_363  # BMC useful live storage, all 7 lakes

EVENTS = [
    dict(
        event_date="2016-08-05", pct_cut=20, action="imposed",
        areas="Mumbai city + suburbs",
        stated_reason="Low lake storage after deficient monsoon",
        cause_category="scarcity", system_stock_pct=None, stock_as_of=None,
        confidence="reported",
        source_url="https://www.pressreader.com/india/hindustan-times-st-mumbai/20200814/281659667399915",
        note="Widely referenced in later coverage; exact announcement date needs primary confirmation.",
    ),
    dict(
        event_date="2018-11-01", pct_cut=10, action="imposed",
        areas="Mumbai city + suburbs",
        stated_reason="Low lake storage",
        cause_category="scarcity", system_stock_pct=88.26, stock_as_of="2018-08-14",
        confidence="reported",
        source_url="https://www.pressreader.com/india/hindustan-times-st-mumbai/20200814/281659667399915",
        note="Stock figure is a mid-August reading, NOT the stock on the announcement date. Do not treat as stock-at-announcement.",
    ),
    dict(
        event_date="2024-05-30", pct_cut=5, action="imposed",
        areas="Mumbai city + suburbs",
        stated_reason="Depleted lake stock ahead of monsoon",
        cause_category="scarcity", system_stock_pct=None, stock_as_of=None,
        confidence="verified",
        source_url="https://www.deccanherald.com/amp/story/india%2Fmaharashtra%2Fmumbai-to-face-water-cuts-from-may-30-3038301",
        note="First of a two-step escalation in 2024.",
    ),
    dict(
        event_date="2024-06-05", pct_cut=10, action="imposed",
        areas="Mumbai city + suburbs",
        stated_reason="Stock down to ~9.69% of useful capacity",
        cause_category="scarcity", system_stock_pct=9.69, stock_as_of="2024-06-05",
        confidence="verified",
        source_url="https://www.deccanherald.com/amp/story/india%2Fmaharashtra%2Fmumbai-withdraws-10-water-cut-as-lakes-overflow-amid-heavy-rain-3121876",
        note="Escalation from the 30 May 5% cut. Genuine scarcity: lowest stock in the series.",
    ),
    dict(
        event_date="2024-07-29", pct_cut=10, action="withdrawn",
        areas="Mumbai city + suburbs",
        stated_reason="Heavy rain restored catchment stock",
        cause_category="scarcity", system_stock_pct=None, stock_as_of=None,
        confidence="verified",
        source_url="https://www.deccanherald.com/india/maharashtra/mumbai-withdraws-10-water-cut-as-lakes-overflow-amid-heavy-rain-3121876",
        note="Cut lasted ~8 weeks. The scarcity case resolved exactly as expected once rain arrived.",
    ),
    dict(
        event_date="2026-05-15", pct_cut=10, action="imposed",
        areas="Mumbai city + suburbs",
        stated_reason="Pre-monsoon conservation; El Nino rainfall-deficit forecast",
        cause_category="precaution", system_stock_pct=None, stock_as_of=None,
        confidence="verified",
        source_url="https://www.freepressjournal.in/mumbai/despite-four-lakes-overflowing-and-77-stock-bmc-keeps-10-water-cut-over-el-nio-rainfall-deficit-fears",
        note="Imposition date confirmed by the 24 Jul 2026 FPJ retrospective.",
    ),
    dict(
        event_date="2026-07-14", pct_cut=20, action="imposed",
        areas="Mumbai city, western suburbs, parts of eastern suburbs",
        stated_reason=("Urgent repairs to pneumatic gates at Pise weir/bandhara plus "
                       "irregular discharge from Bhatsa Dam, reducing pumping at "
                       "Bhandup water treatment plant"),
        cause_category="conveyance", system_stock_pct=49.73, stock_as_of="2026-07-15",
        confidence="verified",
        source_url="https://www.lokmattimes.com/mumbai/mumbai-water-cut-mumbai-lake-levels-fall-to-4973-bmc-imposes-20-water-cut-a527/",
        note=("THE CENTRAL CASE. Storage was rising steeply (49.73% on 15 Jul -> 88.4% "
              "on 27 Jul) while this cut was in force. Cause is infrastructure, not scarcity. "
              "Headline nonetheless framed it as a storage story."),
    ),
    dict(
        event_date="2026-07-24", pct_cut=10, action="retained",
        areas="Mumbai city + suburbs",
        stated_reason=("El Nino expected to persist; state irrigation department "
                       "directed civic bodies to plan availability to 31 Aug 2027"),
        cause_category="precaution", system_stock_pct=77.0, stock_as_of="2026-07-24",
        confidence="verified",
        source_url="https://www.freepressjournal.in/mumbai/despite-four-lakes-overflowing-and-77-stock-bmc-keeps-10-water-cut-over-el-nio-rainfall-deficit-fears",
        note="Four of seven lakes overflowing; 11.23 lakh ML held. Cut retained anyway on forecast grounds.",
    ),
]

# Observed system-total stock points, independent of events. Used to plot the
# 2026 trajectory against the cut dates.
STOCK_POINTS = [
    ("2024-07-15", 35.11, "lokmattimes (same-date prior-year figure)"),
    ("2025-07-15", 78.30, "lokmattimes (same-date prior-year figure)"),
    ("2026-07-15", 49.73, "BMC HE Dept 6am reading via lokmattimes"),
    ("2026-07-24", 77.00, "BMC via Free Press Journal"),
    ("2026-07-25", 83.68, "BMC via Free Press Journal"),
    ("2026-07-27", 88.40, "mumbailakewaterlevel.in live scrape"),
    ("2024-07-27", 71.95, "tracker same-date prior-year figure"),
    ("2025-07-27", 89.70, "tracker same-date prior-year figure"),
    ("2024-06-05", 9.69, "BMC via Deccan Herald"),
]


def main():
    ev = OUT / "water_cut_events.csv"
    cols = ["event_date", "pct_cut", "action", "areas", "stated_reason",
            "cause_category", "system_stock_pct", "stock_as_of", "confidence",
            "source_url", "note"]
    with open(ev, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(sorted(EVENTS, key=lambda e: e["event_date"]))

    sp = OUT / "system_stock_points.csv"
    with open(sp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["obs_date", "system_stock_pct", "system_stock_ml", "source"])
        for d, pct, src in sorted(STOCK_POINTS):
            w.writerow([d, pct, round(SYSTEM_CAPACITY_ML * pct / 100), src])

    print(f"wrote {len(EVENTS)} events -> {ev}")
    print(f"wrote {len(STOCK_POINTS)} stock points -> {sp}\n")
    from collections import Counter
    for k, v in Counter(e["cause_category"] for e in EVENTS).items():
        print(f"  {k:<12} {v}")
    print()
    for k, v in Counter(e["confidence"] for e in EVENTS).items():
        print(f"  {k:<12} {v}")


if __name__ == "__main__":
    main()
