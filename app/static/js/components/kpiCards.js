import { icon } from "../icons.js";
import { fmtPct, fmtDateShort, causeColorVar, riskClass } from "../utils.js";
import { state } from "../state.js";

function sparklinePath(values, w, h, pad = 3) {
  if (!values.length) return "";
  const min = Math.min(...values), max = Math.max(...values);
  const span = max - min || 1;
  const step = (w - pad * 2) / Math.max(values.length - 1, 1);
  return values
    .map((v, i) => {
      const x = pad + i * step;
      const y = h - pad - ((v - min) / span) * (h - pad * 2);
      return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

function sparklineSVG(values, colorVar, w = 96, h = 26) {
  const path = sparklinePath(values, w, h);
  const last = values[values.length - 1];
  const min = Math.min(...values), max = Math.max(...values);
  const span = max - min || 1;
  const lastX = w - 3;
  const lastY = h - 3 - ((last - min) / span) * (h - 6);
  return `<svg class="kpi-spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
    <path d="${path}" fill="none" stroke="var(${colorVar})" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="${lastX}" cy="${lastY}" r="2.2" fill="var(${colorVar})"/>
  </svg>`;
}

function eventDotStrip(events, w = 96, h = 26) {
  if (!events.length) return "";
  const dates = events.map((e) => new Date(e.event_date).getTime());
  const min = Math.min(...dates), max = Math.max(...dates);
  const span = max - min || 1;
  const dots = events
    .map((e) => {
      const x = 4 + ((new Date(e.event_date).getTime() - min) / span) * (w - 8);
      const colorVar = causeColorVar(e.cause_category);
      return `<circle cx="${x.toFixed(1)}" cy="${h / 2}" r="3" fill="var(${colorVar})" />`;
    })
    .join("");
  return `<svg class="kpi-spark" viewBox="0 0 ${w} ${h}">
    <line x1="4" y1="${h / 2}" x2="${w - 4}" y2="${h / 2}" stroke="var(--line)" stroke-width="1"/>
    ${dots}
  </svg>`;
}

function twoBar(values, w = 96, h = 26) {
  const [a, b] = values;
  const maxAbs = Math.max(Math.abs(a), Math.abs(b), 1);
  const zero = h / 2;
  const scale = (h / 2 - 4) / maxAbs;
  const barW = 22;
  const barA = `<rect x="14" y="${a >= 0 ? zero - a * scale : zero}" width="${barW}" height="${Math.abs(a * scale)}" rx="1.5" fill="var(--text-faint)"/>`;
  const barB = `<rect x="${w - 14 - barW}" y="${b >= 0 ? zero - b * scale : zero}" width="${barW}" height="${Math.abs(b * scale)}" rx="1.5" fill="var(--accent)"/>`;
  return `<svg class="kpi-spark" viewBox="0 0 ${w} ${h}">
    <line x1="0" y1="${zero}" x2="${w}" y2="${zero}" stroke="var(--line)" stroke-width="1"/>
    ${barA}${barB}
  </svg>`;
}

function deltaTag(delta, suffix = " pts") {
  if (delta === null || delta === undefined || Number.isNaN(delta)) {
    return `<span class="kpi-delta flat">${icon("minus")}no prior reading</span>`;
  }
  const cls = delta > 0 ? "pos" : delta < 0 ? "neg" : "flat";
  const arrow = delta > 0 ? icon("arrowUp") : delta < 0 ? icon("arrowDown") : icon("minus");
  return `<span class="kpi-delta ${cls}">${arrow}${delta > 0 ? "+" : ""}${delta.toFixed(2)}${suffix}</span>`;
}

function cardShell({ label, iconName, value, valueClass = "", delta, note, spark, tip }) {
  return `
  <div class="kpi-card">
    <div class="kpi-top">
      <div class="kpi-icon">${icon(iconName)}</div>
      <div class="kpi-label">${label}</div>
    </div>
    <div class="kpi-value ${valueClass}">${value}</div>
    ${delta ?? ""}
    <div class="kpi-note">${note}</div>
    ${spark ?? `<div class="kpi-spark empty">no trend series available</div>`}
    ${tip ? `<span class="kpi-info" data-tip="${tip}" aria-label="${tip}" tabindex="0">${icon("info")}</span>` : ""}
  </div>`;
}

export function renderKpiCards(container, summary) {
  const stockSeries = (state.data.systemStock || []).map((r) => r.system_stock_pct);
  const stockDelta = summary.prior_stock
    ? summary.latest_stock.system_stock_pct - summary.prior_stock.system_stock_pct
    : null;

  const yoy = state.data.yearOnYear || [];
  const yoyValues = yoy.length >= 2 ? [yoy[0].y2026_vs_y2025, yoy[yoy.length - 1].y2026_vs_y2025] : null;

  const cards = [
    cardShell({
      label: "Current Reservoir Level",
      iconName: "droplet",
      value: fmtPct(summary.latest_stock?.system_stock_pct),
      delta: deltaTag(stockDelta),
      note: `System stock · ${fmtDateShort(summary.latest_stock?.obs_date)} reading`,
      spark: stockSeries.length > 1 ? sparklineSVG(stockSeries, "--accent") : null,
      tip: "All readings on record, not a continuous daily series — BMC publishes no public archive.",
    }),
    cardShell({
      label: "Bhatsa Contribution",
      iconName: "reservoir",
      value: fmtPct(summary.bhatsa?.stock_pct),
      note: `${fmtPct(summary.bhatsa?.pct_of_system_capacity, 1)} of system capacity · ${summary.bhatsa?.treatment_plant} WTP`,
      spark: null,
      tip: "No trend shown: CWC's long-run Bhatsa series uses the dam's own live capacity (942,000 ML), a different denominator than BMC's useful-capacity figure shown here. See Methodology.",
    }),
    cardShell({
      label: "Days of Supply Remaining",
      iconName: "waves",
      value: fmtNumSafe(summary.total_days_of_supply),
      note: `At ${fmtNumSafe(summary.daily_draw_mld)} MLD citywide draw · latest snapshot`,
      spark: null,
      tip: "Single most-recent snapshot across all 7 lakes ÷ BMC's stated daily draw rate. No historical daily series exists to trend this.",
    }),
    cardShell({
      label: "Historical Water Cuts",
      iconName: "list",
      value: String(summary.total_events),
      note: `${summary.low_stock_events} of ${summary.total_events} at genuinely low stock (<30%)`,
      spark: eventDotStrip(state.data.cutEvents || []),
      tip: "Every documented BMC cut, 2016–2026, colored by stated cause. Dot position is the event date.",
    }),
    cardShell({
      label: "Supply Stability (YoY)",
      iconName: "trend",
      value: yoy.length ? `${yoy[yoy.length - 1].y2026_vs_y2025 > 0 ? "+" : ""}${yoy[yoy.length - 1].y2026_vs_y2025} pts` : "—",
      note: yoy.length >= 2
        ? `vs 2025 same date · was ${yoy[0].y2026_vs_y2025 > 0 ? "+" : ""}${yoy[0].y2026_vs_y2025} pts on ${yoy[0].month_day}`
        : "vs same calendar date, 2025",
      spark: yoyValues ? twoBar(yoyValues) : null,
      tip: "The gap between 2026 and 2025 storage on the same calendar date. Only 2 comparable date-pairs exist in the record.",
    }),
    cardShell({
      label: "Water Supply Risk",
      iconName: "shield",
      value: capitalize(summary.risk?.label),
      valueClass: riskClass(summary.risk?.label),
      note: summary.risk?.basis,
      spark: null,
      tip: "A qualitative read from the current stock band, not a numeric score — 8 events is too few to fit a predictive model. See Methodology.",
    }),
  ];

  container.innerHTML = cards.join("");
}

function capitalize(s) { return s ? s[0].toUpperCase() + s.slice(1) : "—"; }
function fmtNumSafe(v) { return v === null || v === undefined ? "—" : Number(v).toLocaleString("en-IN"); }
