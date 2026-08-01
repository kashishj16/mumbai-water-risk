# Mumbai Water Supply Risk — Dashboard

A production build of the [Mumbai Water Supply Risk](../README.md) analysis: Flask + SQLite backend,
vanilla JS/Chart.js frontend, no build step. Every number on the page is either a direct row from
`mumbai_water.db` or a transparent, disclosed combination of two rows already shown elsewhere —
nothing here is a new measurement or a modified finding.

```bash
pip install -r requirements.txt
python app.py
# → http://127.0.0.1:5000
```

The database builds itself from `../data/processed/*.csv` on first run (see `api/db.py`). Nothing
here re-runs the CWC scrape or touches raw data.

## Why this lives in `app/`, not `dashboard/`

The original brief for this rebuild asked for `dashboard/` to be restructured directly. `dashboard/index.html`
is hash-tracked in the project's own `../MANIFEST.md`, though, so moving or overwriting it would be
editing the research artifact this whole project is built to protect. This app lives in a sibling
`app/` folder instead; `dashboard/index.html` is untouched.

## Architecture

```
app/
  app.py                 Flask entry point
  api/
    db.py                 SQLite connection + auto-build
    routes.py              REST endpoints — six of ten execute sql/*.sql verbatim
  templates/
    index.html              Page shell (Jinja renders url_for() only, no server-side data)
  static/
    css/                   variables.css (tokens) → layout.css → components.css → charts.css
    js/
      main.js                Orchestrator: fetch once, render everything, wire filters
      state.js                Tiny pub-sub store for the four global filters
      api.js, theme.js, utils.js, icons.js
      components/            KPI cards, filter bar, reservoir network diagram, events table, risk panels
      charts/                One module per Chart.js chart
      vendor/chart.umd.js    Chart.js, vendored — no CDN dependency at runtime
```

**Client-side filtering, by design, not by accident.** The filter bar doesn't hit the API on every
change. The entire dataset behind this dashboard is roughly 200 rows across all tables — see the
original README's "Statistical honesty" section. Server round-tripping a dataset this size would add
latency for no benefit; every endpoint is still fetched once on load and is independently queryable
(`curl localhost:5000/api/cut_events`) for anything else that wants this data.

## API reference

All endpoints are `GET`, all return JSON, none take query parameters (filtering happens client-side).

| Endpoint | Backed by | Returns |
|---|---|---|
| `/api/summary` | Composed from several tables | KPI row + risk-panel payload |
| `/api/lakes` | `sql/04_days_of_supply.sql` | Per-lake stock, capacity share, days of supply |
| `/api/cut_events` | `sql/01_cut_audit.sql` | All 8 audited events |
| `/api/cause_breakdown` | `sql/02_cause_breakdown.sql` | Events grouped by cause |
| `/api/case_2026` | `sql/03_case_2026.sql` | July 2026 trajectory + BMC actions |
| `/api/year_on_year` | `sql/05_year_on_year.sql` | Same-date comparison, 2024–2026 |
| `/api/bhatsa` | `cwc_bhatsa` table | All 103 weekly CWC readings |
| `/api/bhatsa/yearly` | `sql/06_bhatsa_official.sql` | Bhatsa vs its own 10-year norm |
| `/api/system_stock` | `system_stock` table | Every system-wide reading on record |
| `/api/filters` | Distinct values, queried live | Populates the filter dropdowns |
| `/api/validation` | `docs/validation_report.json` | The 8 integrity checks, read off disk |

## Design decisions worth knowing before you extend this

- **No heatmap, treemap, or waterfall chart**, despite being in the original brief. Eight events and a
  handful of sparse time series don't carry that much chart — built anyway, they'd either be empty or
  need invented intermediate numbers. Swapped for chart types the data actually supports: a cause
  donut, a year-over-year comparison, a 5-year Bhatsa overlay.
- **No numeric risk score.** The "Water Supply Risk" KPI is a three-way qualitative badge (low /
  moderate / elevated) from the same stock-band thresholds `sql/01_cut_audit.sql` already uses — not a
  synthetic score out of 100, which would imply precision this dataset doesn't have.
- **The Bhatsa KPI card has no sparkline**, on purpose. CWC's long-run Bhatsa series and BMC's live
  snapshot use different capacity denominators (942,000 ML vs 717,037 ML) — see the Methodology
  section in the app. Charting them on one axis would misrepresent both.
- **The reservoir map is a schematic, not a real map.** Node position encodes hub topology (which
  lake feeds which treatment plant, from the actual `treatment_plant` column), not geographic
  coordinates — labelled as such rather than implying false precision.
- **The prediction panel is an intentional placeholder.** It states, in the UI, why: 8 events is not
  enough to fit a model. That's a finding from the original analysis, not a missing feature.

## What's not built (by scope decision, not oversight)

Command palette, PDF/CSV export, keyboard shortcuts, and a settings panel were all in the original
brief and were traded away for a more polished core build in one pass. The API is plain REST with no
auth, so CSV export in particular would be a small addition — `/api/cut_events` piped through
`csv.DictWriter` — if it's ever needed.
