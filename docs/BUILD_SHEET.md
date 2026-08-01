# Build Sheet — your ~3 hours

Everything else is done. These are the steps that need your Google account, your GitHub identity, or your judgement. Work top to bottom.

**Deadline context:** Google apprenticeship closes 3 August. This should be finished well before then.

---

## 0. First — understand it (45 min, do this before anything else)

You will be asked about this project in an interview. Read, in order:

1. `README.md` — the whole thing
2. `docs/findings.md` — the six query outputs
3. `sql/01_cut_audit.sql` — the central query, read the comments
4. `docs/risk_brief.md`

Then be able to answer these four cold. If you can, the project is a strong asset. If you can't, it's a liability.

| Question | Answer |
|---|---|
| *Why weekly, not daily?* | CWC publishes weekly. BMC publishes daily but archives nothing. A daily multi-year series does not exist publicly — I checked Wayback for four tracker sites and got 0, 9, 9 and no dated pages. |
| *Why only Bhatsa historically, not all seven lakes?* | CWC's bulletin covers Bhatsa and Vaitarna only. The other five are municipal, not irrigation-department, so no central agency publishes them. Bhatsa is 49.5% of system capacity, so it's the right one to have. |
| *Gross vs useful storage?* | CWC says Bhatsa's live capacity is 0.942 BCM; BMC says its useful capacity is 717,037 ML. Different denominators — the dam also serves irrigation and Thane. Mixing them gives wrong percentages. Every figure is computed against its own source's denominator. |
| *Can you predict the next water cut?* | No, and I don't claim to. Eight events cannot support a model. The contribution is classifying causes, not forecasting. |

**Also know the one bug worth telling a story about:** CWC puts the Reservoir Storage Bulletin and the *Flood* Bulletin in the same directory with overlapping filenames. Matching on filename downloaded 84 flood bulletins containing no reservoir data. Fixed by probing `Content-Length` with a HEAD request — reservoir bulletins are ~1 MB, flood bulletins ~90 KB. Interviewers like this kind of answer far more than a clean story.

---

## 1. BigQuery sandbox (20 min)

Free, no credit card. I cannot do this — I'm not able to create accounts or sign in as you.

1. `console.cloud.google.com` → create project `mumbai-water-risk`
2. Open **BigQuery** → it will offer the sandbox; accept
3. Create dataset: ID `mumbai_water`, location `asia-south1`
4. For each file below: **Create table → Upload → CSV → Schema: auto-detect**

| CSV in `data/processed/` | Table name |
|---|---|
| `water_cut_events.csv` | `water_cut_events` |
| `system_stock_points.csv` | `system_stock` |
| `live_snapshot.csv` | `lake_snapshot` |
| `cwc_bhatsa_series.csv` | `cwc_bhatsa` |

5. Open each file in `sql/`, paste into the BigQuery editor, run it.

**Two edits needed** — BigQuery is not SQLite:
- `substr(x, 1, 4)` → `SUBSTR(x, 1, 4)` works fine, no change
- `julianday(a) - julianday(b)` → `DATE_DIFF(DATE(a), DATE(b), DAY)`
- `GROUP_CONCAT(x)` → `STRING_AGG(x, ', ')`
- Prefix tables with the dataset: `FROM mumbai_water.water_cut_events`

6. Screenshot the result pane for `01_cut_audit` and `02_cause_breakdown` → save into `docs/screenshots/`

*If the sandbox stalls more than 30 minutes, skip it.* `mumbai_water.db` already works — `sqlite3 mumbai_water.db < sql/01_cut_audit.sql`. BigQuery is a signal bonus for a Google application, not a requirement.

## 2. Looker Studio dashboard (60–90 min)

The single strongest artifact, because it produces a **live link** rather than a screenshot.

**Easiest data path:** upload the four CSVs to Google Sheets (one tab each), then connect Looker Studio to the Sheet. More reliable than sandbox→Looker.

1. `lookerstudio.google.com` → Blank Report → **Google Sheets** connector

**View 1 — The finding (build this one properly, it carries the project)**
- Chart: **Time series**, or Combo chart
- Data: `system_stock` · Dimension `obs_date` · Metric `system_stock_pct`
- Filter: `obs_date >= 2026-01-01`
- Add **reference lines** at 2026-07-14 and 2026-07-24, labelled "20% cut — conveyance" and "10% cut retained — precaution"
- Title: **"Storage rose 38.7 points in 12 days while supply cuts stayed in force"**

**View 2 — Cause scatter**
- Chart: **Scatter**
- Data: `water_cut_events` · Dimension `event_date` · X `system_stock_pct` · Y `pct_cut`
- Colour by `cause_category`
- Filter out rows where `system_stock_pct` is null
- Title: **"Only one of eight cuts happened at low storage"**

**View 3 — Supply concentration**
- Chart: **Bar** (horizontal), plus a scorecard
- Data: `lake_snapshot`, filter `obs_date = 2026-07-27` and `lake != 'SYSTEM_TOTAL'`
- Dimension `lake` · Metric `stock_ml` · sort descending
- Scorecard: system total 88.4%
- Title: **"Bhatsa is 49.5% of Mumbai's storage"**

**View 4 — Year on year**
- Chart: **Bar**, grouped
- Data: `system_stock` · Dimension `obs_date` · Metric `system_stock_pct`
- Title: **"The 15 July gap to 2025 was −28.6 points. By 27 July it was −1.3."**

Then: **Share → Anyone with the link → Viewer**. Put the URL at the top of the README.

## 3. GitHub (20 min)

```bash
cd D:\mumbai-water-risk
git init && git add -A
git commit -m "Mumbai water supply risk: cause audit of BMC water cuts"
gh repo create mumbai-water-risk --public --source=. --push
```

Add a `.gitignore` first — `data/raw/cwc/pdf/` is ~1 GB and should not go in the repo:

```
data/raw/cwc/pdf/
*.db
__pycache__/
```

Keep `data/processed/*.csv` in the repo — they're small and make it reproducible.

Then paste the Looker Studio link into the README where it says so.

## 4. Verify two facts I couldn't (30 min)

Two event rows are marked `confidence: reported` rather than `verified` because the announcement dates sit behind PressReader:

- **2016-08-05** — 20% cut. Date needs a primary source.
- **2018-11-01** — 10% cut. Date is my estimate; the stock figure is from August and is already flagged unusable in the query.

If you can confirm them (library access, Times of India archive, BMC press releases), update `scripts/04_build_events.py` and re-run `06` and `07`. **If you can't, leave them as `reported`** — that's the honest state, and the query already handles it correctly.

## 5. The 90-second pitch (15 min, practise out loud)

> Mumbai gets its water from seven lakes, and when supply gets cut it's reported as scarcity — the lakes are low. I pulled every BMC water cut I could document since 2016 and checked what was actually in the reservoirs on the day each was announced. Only one of eight happened at low storage. This July, BMC cut supply 20% across the city — and storage rose from 49% to 88% full over the same twelve days. That cut was a broken weir gate at Pise, not a drought, but the headline read "lake levels fall." So Mumbai's water risk has three causes — real scarcity, infrastructure failure, and precaution against a forecast — and they all reach residents as the same message. My recommendation is that BMC publish a cause code with every cut notice, because a shortage asks people to conserve and a broken pipe asks them to wait, and treating those identically spends public trust for nothing.

Time it. Trim to fit. Lead with the finding, not the method.

---

## Checklist

- [ ] Read README + findings + risk brief; can answer the four questions cold
- [ ] BigQuery sandbox loaded, queries run, screenshots saved
- [ ] Looker Studio dashboard built and shared; link in README
- [ ] GitHub repo pushed with `.gitignore` excluding the PDFs
- [ ] Two `reported` events verified or left honestly flagged
- [ ] Pitch practised out loud and under 90 seconds
- [ ] Applied before 3 August
