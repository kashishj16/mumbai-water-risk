import { icon } from "./icons.js";
import { initTheme } from "./theme.js";
import { fetchAll } from "./api.js";
import { state, setData, onChange } from "./state.js";
import { fmtDate, fmtDateShort, fmtNum, fmtPct } from "./utils.js";

import { renderKpiCards } from "./components/kpiCards.js";
import { renderFilters, syncFilterControls, updateFilterNote } from "./components/filters.js";
import { renderReservoirMap } from "./components/reservoirMap.js";
import { renderEventsTable, renderEventsTimeline } from "./components/eventsTable.js";
import { renderRiskPanel, renderPredictionPlaceholder, renderRecommendation, renderConfidencePanel } from "./components/insights.js";

import { renderTrajectoryChart } from "./charts/trajectoryChart.js";
import { renderBhatsaChart } from "./charts/bhatsaChart.js";
import { renderCauseDonut } from "./charts/causeDonut.js";
import { renderDaysOfSupplyChart } from "./charts/daysOfSupplyChart.js";
import { renderYoyChart } from "./charts/yoyChart.js";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: "overview" },
  { id: "trajectory", label: "Trajectory", icon: "trend" },
  { id: "reservoirs", label: "Reservoirs", icon: "droplet" },
  { id: "causes", label: "Causes", icon: "pie" },
  { id: "bhatsa", label: "Bhatsa", icon: "waves" },
  { id: "events", label: "Events", icon: "list" },
  { id: "risk", label: "Risk", icon: "shield" },
  { id: "methodology", label: "Notes", icon: "book" },
];

function renderNav() {
  const railNav = document.getElementById("rail-nav");
  railNav.innerHTML = NAV_ITEMS.map(
    (item) => `<a class="rail-link" href="#${item.id}" data-section="${item.id}">${icon(item.icon)}<span>${item.label}</span></a>`
  ).join("");
}

function initScrollSpy() {
  const links = [...document.querySelectorAll(".rail-link")];
  const sections = NAV_ITEMS.map((i) => document.getElementById(i.id)).filter(Boolean);
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        links.forEach((l) => l.classList.toggle("active", l.dataset.section === entry.target.id));
      });
    },
    { rootMargin: "-40% 0px -50% 0px", threshold: 0 }
  );
  sections.forEach((s) => observer.observe(s));
}

function renderCase2026Table(container, rows) {
  container.innerHTML = `
    <p class="panel-title">Reference readings</p>
    <div class="table-wrap" style="margin-top:8px">
      <table class="data-table">
        <thead><tr><th>Date</th><th class="num">System stock</th><th class="num">Change</th><th>BMC action that day</th></tr></thead>
        <tbody>
          ${rows.map((r) => `
            <tr>
              <td>${fmtDate(r.obs_date)}</td>
              <td class="num">${fmtPct(r.system_stock_pct)}</td>
              <td class="num">${r.change_since_prev !== null ? (r.change_since_prev > 0 ? "+" : "") + r.change_since_prev + " pts" : "—"}</td>
              <td>${r.bmc_action_that_day || "—"}</td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`;
}

function renderLakesTable(container, lakes) {
  const sorted = [...lakes].sort((a, b) => b.pct_of_system_capacity - a.pct_of_system_capacity);
  container.innerHTML = `
    <p class="panel-title">Per-lake standing, 27 July 2026</p>
    <div class="table-wrap" style="margin-top:8px">
      <table class="data-table">
        <thead><tr><th>Lake</th><th class="num">Stock</th><th class="num">% of system capacity</th><th>Treatment plant</th><th class="num">Days if sole source</th></tr></thead>
        <tbody>
          ${sorted.map((l) => `
            <tr>
              <td>${l.lake}</td>
              <td class="num">${fmtPct(l.stock_pct)}</td>
              <td class="num">${fmtPct(l.pct_of_system_capacity)}</td>
              <td>${l.treatment_plant}</td>
              <td class="num">${l.days_if_sole_source}</td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`;
}

function renderBhatsaYearlyTable(container, rows) {
  container.innerHTML = `
    <p class="panel-title">Bhatsa vs its own 10-year norm, by year</p>
    <div class="table-wrap" style="margin-top:8px">
      <table class="data-table">
        <thead><tr><th>Year</th><th class="num">Readings</th><th class="num">Avg % of live cap.</th><th class="num">10yr norm</th><th class="num">Range</th><th>Assessment</th></tr></thead>
        <tbody>
          ${rows.map((r) => `
            <tr>
              <td>${r.year}</td>
              <td class="num">${r.weekly_readings}</td>
              <td class="num">${fmtPct(r.avg_pct, 1)}</td>
              <td class="num">${fmtPct(r.avg_10yr_norm, 1)} <span style="color:${r.vs_10yr_norm < 0 ? "var(--neg)" : "var(--pos)"}">(${r.vs_10yr_norm > 0 ? "+" : ""}${r.vs_10yr_norm})</span></td>
              <td class="num">${r.min_pct}–${r.max_pct}%</td>
              <td>${r.assessment}</td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`;
}

function renderValidationChecklist(container, checks) {
  container.innerHTML = checks.map((c) => `
    <div style="display:flex;align-items:flex-start;gap:8px;padding:6px 0;border-bottom:1px solid var(--line-soft);font-size:.82rem">
      <span class="badge risk-low" style="flex:0 0 auto;margin-top:1px">${icon("check")}</span>
      <span><strong>${c.id}</strong> — ${c.check}</span>
    </div>`).join("");
}

function renderGlanceStats(container, summary) {
  container.innerHTML = `
    <div class="stat"><span class="stat-label">System capacity</span><span class="stat-value">${fmtNum(summary.system_capacity_ml)} ML</span></div>
    <div class="stat"><span class="stat-label">Daily draw</span><span class="stat-value">${fmtNum(summary.daily_draw_mld)} MLD</span></div>
    <div class="stat"><span class="stat-label">Lakes tracked</span><span class="stat-value">7</span></div>
    <div class="stat"><span class="stat-label">Event window</span><span class="stat-value">2016–2026</span></div>`;
}

function renderYoyStats(container, yoy) {
  if (!yoy.length) { container.innerHTML = ""; return; }
  container.innerHTML = yoy.map((r) => `
    <div class="stat">
      <span class="stat-label">${r.month_day}</span>
      <span class="stat-value" style="color:${r.y2026_vs_y2025 < 0 ? "var(--neg)" : "var(--pos)"}">${r.y2026_vs_y2025 > 0 ? "+" : ""}${r.y2026_vs_y2025} pts</span>
    </div>`).join("");
}

async function main() {
  renderNav();
  initTheme(document.getElementById("theme-toggle"));
  initScrollSpy();

  const railStatus = document.querySelector(".rail-status");
  try {
    const data = await fetchAll();
    Object.entries(data).forEach(([key, value]) => setData(key, value));
    state.loaded = true;

    const lastUpdated = document.getElementById("last-updated-badge");
    lastUpdated.textContent = `Updated ${fmtDateShort(data.summary.latest_stock?.obs_date)}`;
    const lastUpdatedTip = `Latest reading: ${fmtDate(data.summary.latest_stock?.obs_date)}`;
    lastUpdated.dataset.tip = lastUpdatedTip;
    lastUpdated.setAttribute("aria-label", lastUpdatedTip);

    renderAll(data);

    const filterBar = document.getElementById("filter-bar");
    onChange(() => {
      syncFilterControls(filterBar);
      renderEventsTable(document.getElementById("events-table"), data.cutEvents);
      renderEventsTimeline(document.getElementById("events-timeline"), data.cutEvents);
      renderReservoirMap(document.getElementById("network-panel"), data.lakes);
      renderDaysOfSupplyChart(document.getElementById("days-of-supply-chart"), data.lakes);
    });

    window.addEventListener("mwr:theme-changed", () => renderCharts(data));
  } catch (err) {
    console.error(err);
    railStatus.style.background = "var(--risk-elevated)";
    document.querySelector(".main").innerHTML = `
      <div class="empty-state" style="padding:80px 20px">
        <p style="font-size:1rem;color:var(--text)">Couldn't reach the API.</p>
        <p>Make sure the Flask app is running (<code>python app.py</code>) and reload this page.</p>
      </div>`;
  }
}

function renderAll(data) {
  renderKpiCards(document.getElementById("kpi-row"), data.summary);
  renderFilters(document.getElementById("filter-bar"), data.filters);
  renderReservoirMap(document.getElementById("network-panel"), data.lakes);
  renderGlanceStats(document.getElementById("glance-stats"), data.summary);

  renderCase2026Table(document.getElementById("case-2026-table"), data.case2026);
  renderYoyStats(document.getElementById("yoy-stats"), data.yearOnYear);

  renderLakesTable(document.getElementById("lakes-table"), data.lakes);

  renderConfidencePanel(document.getElementById("confidence-panel"), data.summary, data.validation);

  renderBhatsaYearlyTable(document.getElementById("bhatsa-yearly-table"), data.bhatsaYearly);

  renderEventsTimeline(document.getElementById("events-timeline"), data.cutEvents);
  renderEventsTable(document.getElementById("events-table"), data.cutEvents);

  renderRiskPanel(document.getElementById("risk-snapshot"), data.summary);
  renderPredictionPlaceholder(document.getElementById("risk-prediction"));
  renderRecommendation(document.getElementById("risk-recommendation"));
  renderConfidencePanel(document.getElementById("risk-confidence"), data.summary, data.validation);

  renderValidationChecklist(document.getElementById("validation-checklist"), data.validation);

  renderCharts(data);
}

function renderCharts(data) {
  renderTrajectoryChart(document.getElementById("trajectory-chart"), data.case2026, data.cutEvents);
  renderBhatsaChart(document.getElementById("bhatsa-chart"), data.bhatsa);
  renderCauseDonut(document.getElementById("cause-donut"), data.causeBreakdown);
  renderDaysOfSupplyChart(document.getElementById("days-of-supply-chart"), data.lakes);
  renderYoyChart(document.getElementById("yoy-chart"), data.yearOnYear);
}

main();
