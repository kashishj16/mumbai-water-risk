# Data Dictionary

All processed tables live in `data/processed/` as CSV and in `mumbai_water.db` as SQLite.
Raw inputs are immutable and cached under `data/raw/` — never edited in place.

**System constant:** BMC useful (live) storage capacity, all seven lakes = **1,447,363 ML**

---

## `water_cut_events` — the outcome variable

One row per documented BMC supply-cut action. Hand-assembled from news archives and BMC statements; no machine-readable source exists.

| Column | Type | Notes |
|---|---|---|
| `event_date` | DATE | Date the action was announced or took effect |
| `pct_cut` | INT | Size of the cut, percent of normal supply |
| `action` | TEXT | `imposed` · `retained` · `withdrawn` |
| `areas` | TEXT | Areas affected, as stated by BMC |
| `stated_reason` | TEXT | BMC's own stated reason, paraphrased close to source |
| `cause_category` | TEXT | **The analytical contribution.** `scarcity` · `conveyance` · `precaution` · `unclear` |
| `system_stock_pct` | REAL | 7-lake stock % associated with the event. **Check `stock_as_of` before using** |
| `stock_as_of` | DATE | Date the stock figure was measured. May differ from `event_date` |
| `confidence` | TEXT | `verified` = date + reason + stock confirmed from a dated source · `reported` = widely reported, exact date unpinned |
| `source_url` | TEXT | Citation. Never null (enforced by check V4) |
| `note` | TEXT | Caveats, including any date mismatch |

**Cause categories:**

- `scarcity` — BMC's stated reason is low storage
- `conveyance` — infrastructure, pumping or treatment failure; storage was not the constraint
- `precaution` — storage adequate; cut imposed or retained on forecast risk
- `unclear` — reason not stated, or sources conflict

⚠️ **`system_stock_pct` is only evidence about a cut if `stock_as_of` is within ~7 days of `event_date`.** `sql/01_cut_audit.sql` computes a `stock_usability` flag and marks the 2018 row `STOCK NOT CONTEMPORANEOUS — do not interpret`.

## `system_stock` — 7-lake total over time

| Column | Type | Notes |
|---|---|---|
| `obs_date` | DATE | Reading date (BMC readings are taken at 6 a.m.) |
| `system_stock_pct` | REAL | Percent of 1,447,363 ML useful capacity |
| `system_stock_ml` | REAL | Volume in ML. Derived where only % was published |
| `source` | TEXT | Where the figure came from |

Sparse and event-driven, not a continuous series — no public archive exists. Includes same-date prior-year figures harvested from tracker pages.

## `lake_snapshot` — per-lake, point in time

| Column | Type | Notes |
|---|---|---|
| `obs_date` | DATE | Snapshot date |
| `lake` | TEXT | One of the seven, or `SYSTEM_TOTAL` |
| `stock_pct` | REAL | Percent of that lake's useful capacity |
| `stock_ml` | REAL | Volume in ML |
| `source` | TEXT | Tracker republishing BMC's 6 a.m. reading |
| `note` | TEXT | `live snapshot` or `same-date prior-year figure` |

⚠️ Filter `lake <> 'SYSTEM_TOTAL'` before aggregating, or you will double-count.

## `lake_reference` — static attributes

| Column | Type | Notes |
|---|---|---|
| `lake` | TEXT | Primary key |
| `useful_capacity_ml` | INT | BMC useful/live capacity |
| `treatment_plant` | TEXT | Bhandup or Panjrapur. **Indicative, not an exclusive mapping** |
| `inside_city_limits` | INT | 1 for Vihar and Tulsi (inside SGNP), else 0 |
| `notes` | TEXT | |

⚠️ `treatment_plant` must **not** be used to infer which neighbourhoods depend on which lake. Mumbai's trunk mains blend sources before distribution. See the README on why zone-level risk scoring was cut.

## `cwc_bhatsa` — the official spine

Weekly Bhatsa readings extracted from Central Water Commission Reservoir Storage Bulletin PDFs, 2020-08-06 → 2024-09-26 (103 observations).

| Column | Type | Notes |
|---|---|---|
| `reading_date` | DATE | Date of the reading as printed in the bulletin |
| `frl_m` | REAL | Full Reservoir Level, metres |
| `level_m` | REAL | Observed level, metres |
| `live_cap_bcm` | REAL | Live capacity at FRL, **BCM** |
| `live_stock_bcm` | REAL | Live storage, **BCM** |
| `live_cap_ml` | INT | Derived: BCM × 1,000,000 |
| `live_stock_ml` | INT | Derived: BCM × 1,000,000 |
| `pct_of_live_cap` | REAL | Percent of CWC live capacity |
| `pct_last_year` | REAL | Same week, prior year — as published by CWC |
| `pct_10yr_avg` | REAL | 10-year average for that week — as published by CWC |
| `bulletin_file` | TEXT | Provenance: which bulletin PDF this came from |

### ⚠️ Denominator warning — read before comparing to BMC figures

`live_cap_bcm` for Bhatsa is **0.942 BCM = 942,000 ML**. This is the **dam's** live capacity.
BMC's **useful** capacity for Bhatsa is **717,037 ML**, because Bhatsa also serves irrigation and Thane municipal draw.

**These are different denominators for the same reservoir.** `pct_of_live_cap` is *not* comparable to the Bhatsa percentage in `lake_snapshot`. Never mix them; never average across them.

---

## Validation checks

Run by `scripts/06_build_db.py`; results in `docs/validation_report.json`. Current: **8/8 pass**.

| ID | Check |
|---|---|
| V1 | `stock_pct` within 0–100 in `lake_snapshot` |
| V2 | `stock_ml` never exceeds the lake's useful capacity |
| V3 | `system_stock_pct` within 0–100 |
| V4 | Every water-cut event carries a source URL |
| V5 | Per-lake capacities sum to BMC's system total (1,447,363 ML) within 0.1% — **actual agreement: 0.002%** |
| V6 | Per-lake stock sums to the reported system total on the snapshot date |
| V7 | Every event has a `cause_category` |
| V8 | No event dated in the future |
