# Mumbai Water Supply Risk — What Actually Causes a Water Cut?

**An audit of every documented BMC water-supply cut against the reservoir stock that was in the lakes when it was announced.**

Mumbai's seven lakes hold 1,447,363 ML of useful storage and supply drinking water to over 20 million people. When BMC cuts supply, the story is reported as scarcity — the lakes are low. This project tests that assumption against the data.

**They don't always match.** Of eight documented cut events, only one occurred at genuinely low storage.

---

## Headline finding

On **14 July 2026** BMC imposed a **20% supply cut** on Mumbai city, the western suburbs and parts of the eastern suburbs. The stated cause was *"urgent repair work on the pneumatic gates at Pise weir"* plus irregular discharge from Bhatsa Dam, which reduced pumping at the Bhandup treatment plant.

That is an **infrastructure failure, not a drought.** Over the same fortnight, storage did this:

| Date (2026) | System stock | Change | BMC action |
|---|---|---|---|
| 15 Jul | 49.73% | — | 20% cut in force (conveyance) |
| 24 Jul | 77.00% | +27.3 pts | 10% cut **retained** (precaution) |
| 25 Jul | 83.68% | +6.7 pts | |
| 27 Jul | 88.40% | +4.7 pts | |

**Storage rose 38.7 points in twelve days while supply cuts stayed in force.**

Meanwhile a widely-syndicated headline read *"Mumbai Lake Levels **Fall** to 49.73%; BMC Imposes 20% Water Cut"* — welding a pipe-repair outage to a storage number in one sentence. The 49.73% figure was not a fall. It was a year-on-year comparison against a much wetter 2025, taken mid-fill. By 27 July the year-on-year gap had closed from **−28.57 points to −1.3 points**.

## Three causes, one message to citizens

| Cause | Events | Stock when known | What it actually asks of citizens |
|---|---|---|---|
| **Scarcity** — storage genuinely low | 5 | 9.7% – 88.3% | Conserve; the shortage is real |
| **Precaution** — storage adequate, cut on forecast risk | 2 | 77.0% | Accept a buffer against a forecast |
| **Conveyance** — pump/weir/treatment failure | 1 | 49.7% and rising | Wait for a repair; conservation changes nothing |

Only **one of eight** events sits below 30% storage: 5 June 2024, at **9.69%** — the one unambiguous scarcity cut in the record.

**Recommendation:** BMC should publish a **cause code** with every supply-cut notice. All three causes currently reach the citizen as one undifferentiated message. A shortage asks people to conserve; a broken weir gate asks them to wait. Conflating them spends public trust for nothing and mis-targets household behaviour.

---

## Data sources and their limitations

Read this section first. The gaps are the most important thing to understand about this project.

| Source | What it gave | Limitation |
|---|---|---|
| **CWC Reservoir Storage Bulletin** (Central Water Commission) | 103 weekly Bhatsa observations, 2020-08 → 2024-09, with current %, last-year % and 10-year-average % | Weekly, not daily. Covers **only Bhatsa and Vaitarna** of the seven lakes. **CWC stopped publishing this bulletin after May 2025** — there is no official 2026 series |
| **BMC Hydraulic Engineer's Dept** (via public trackers) | Today's per-lake stock for all 7 lakes | **Live snapshot only.** BMC publishes no public archive |
| **News archives** | The water-cut event table, and system stock on specific dates | Hand-assembled. Two of eight rows have unverified announcement dates |
| **Public trackers** | Same-date prior-year figures (3 observations per page fetch) | No history pages, no API |

### What does not exist, and how I know

The original plan assumed 3–5 years of daily per-lake data. **It is not publicly obtainable.** I verified this rather than assuming it:

- `mumbailakewaterlevel.in` — **zero** Wayback Machine snapshots
- `numerical.co.in` lakes page — 9 snapshots in 6 years
- `memumbai.com` — 9 snapshots
- Tracker sitemaps — 64 URLs, all current-state by city, **no dated archive**
- India-WRIS — JavaScript single-page app, no documented public API

So this project deliberately **does not** claim a multi-year daily per-lake dataset. It claims an event audit with an officially-sourced weekly spine for the largest reservoir, and it says so.

### Units and denominators — the trap here

Indian reservoir data mixes **gross** and **useful/live** storage and reports in ML, BCM and TMC. CWC lists Bhatsa's live capacity as **0.942 BCM (942,000 ML)**; BMC's useful figure for Bhatsa is **717,037 ML**, because the dam also serves irrigation and Thane municipal draw. These are different denominators for the same reservoir. Mixing them produces percentages that look plausible and are wrong.

Every percentage in this project is computed against its own source's denominator, and the two are never combined.

### Statistical honesty

Eight events is **not** enough to fit a predictive model, and this project does not attempt one. The contribution is **classification of causes**, not forecasting. Anyone who tells you they can predict Mumbai water cuts from eight labelled events is overclaiming.

---

## Data quality checks

`scripts/06_build_db.py` runs 8 integrity checks on every build. Current result: **8/8 pass** (`docs/validation_report.json`).

Two are worth calling out because they are real reconciliations, not tautologies:

- **V5** — the seven per-lake useful capacities sum to **1,447,392 ML** against BMC's published system total of **1,447,363 ML**: agreement to within **0.002%**.
- **V6** — per-lake stock on the snapshot date sums to the independently-reported system total within tolerance.

The audit query also refuses to mislead: the 2018 event carries an August stock reading against a November announcement, so `01_cut_audit.sql` flags it **`STOCK NOT CONTEMPORANEOUS — do not interpret`** rather than letting an unrelated number read as stock-at-announcement.

---

## Approach

```
scripts/01_discover_cwc.py        find CWC bulletin PDF URLs (live index + Wayback CDX)
scripts/02b_size_filter_download.py  HEAD-probe by Content-Length, download real bulletins
scripts/03_scrape_live.py         today's 7-lake snapshot (robots.txt permits; raw HTML cached)
scripts/04_build_events.py        the water-cut event table, hand-sourced with citations
scripts/05b_parse_bhatsa.py       structured extraction of Bhatsa from bulletin PDFs
scripts/06_build_db.py            build SQLite + run 8 validation checks
scripts/07_run_analysis.py        execute sql/*.sql -> docs/findings.md + CSVs
```

**One debugging note worth keeping**, because it is the kind of thing that silently ruins an analysis: CWC publishes two unrelated weekly PDFs in the same directory with overlapping names — the Reservoir Storage Bulletin and the *Flood* Bulletin (Lower Krishna Division). Filename matching pulled in 84 flood bulletins with no reservoir table at all. Reservoir bulletins are 18–26 pages (~0.7–4.7 MB); flood bulletins are 1–2 pages (~90 KB). A `HEAD` request on `Content-Length` separates them for almost no bandwidth.

## Queries

| File | Question |
|---|---|
| `sql/01_cut_audit.sql` | Does low storage explain Mumbai's water cuts? |
| `sql/02_cause_breakdown.sql` | How do causes group, and at what storage levels? |
| `sql/03_case_2026.sql` | What was storage doing across the 2026 cuts? |
| `sql/04_days_of_supply.sql` | Days of supply remaining at 3,850 MLD draw |
| `sql/05_year_on_year.sql` | Same-date comparison across 2024 / 2025 / 2026 |
| `sql/06_bhatsa_official.sql` | Bhatsa vs its own 10-year norm, from CWC data |

## Supply concentration (27 July 2026)

| Lake | Stock | % of system capacity | Days if sole source |
|---|---|---|---|
| Bhatsa | 86.86% | 49.5% | 161.8 |
| Middle Vaitarna | 91.21% | 13.4% | 45.8 |
| Upper Vaitarna | 75.76% | 15.7% | 44.7 |
| Tansa | 98.93% | 10.0% | 37.3 |
| Modak Sagar | 100.0% | 8.9% | 33.5 |
| Vihar | 100.0% | 1.9% | 7.2 |
| Tulsi | 100.0% | 0.6% | 2.1 |

Bhatsa is close to half the system. That concentration is why a single weir failure on the Bhatsa line could force a 20% city-wide cut while the lakes were filling — the structural point behind the headline finding.

## What I would do differently with better access

- **Zone-level risk** was scoped and then deliberately cut. Mumbai's trunk mains blend sources across service reservoirs, BMC applies cuts city-wide rather than by lake-of-origin, and no public lake→ward mapping exists. Building it would have meant inventing a mapping and presenting it as measurement. With BMC's distribution-network data it becomes real analysis.
- **Catchment rainfall.** IMD's 0.25° gridded daily rainfall would allow a proper runoff coefficient per lake, normalised by catchment area. Dropped for time; the tracker's rainfall is a point gauge at the dam, not a catchment average.
- **A daily per-lake archive** could be built going forward by scraping the BMC tracker daily. Worth doing — it does not exist today, and in three years it would be the only one.
- **More events.** The record thins before 2019. BMC press-release archives or an RTI request would extend it and make the cause classification statistically testable rather than descriptive.

## Reproducing

```bash
pip install requests beautifulsoup4 pypdf
python scripts/03_scrape_live.py && python scripts/04_build_events.py
python scripts/06_build_db.py && python scripts/07_run_analysis.py
```

CWC harvesting (`01`, `02b`, `05b`) takes ~45 minutes and ~1 GB. Raw PDFs are cached and never re-requested.

## Dashboard

Two dashboards ship with this project, for different purposes:

| | `dashboard/index.html` | `app/` |
|---|---|---|
| What it is | The original written report | An interactive analytics app |
| Stack | Single static HTML file | Flask + SQLite backend, vanilla JS/Chart.js frontend |
| Use it to | Read the finding once, in order | Explore the data — filter by lake, cause, year; click through the reservoir network |

`dashboard/index.html` is untouched from the original submission (see `MANIFEST.md`) and needs nothing but a browser.

`app/` is the production build — see `app/README.md` for architecture, the API reference, and setup. Quick start:

```bash
cd app
pip install -r requirements.txt
python app.py
# open http://127.0.0.1:5000
```

The SQLite database is built automatically on first run from `data/processed/*.csv` — it does not touch the CWC scrape.

---

*Data as of 27 July 2026. Storage figures are BMC Hydraulic Engineer's Department 6 a.m. readings. Every water-cut event in `data/processed/water_cut_events.csv` carries its source URL and a confidence flag.*
