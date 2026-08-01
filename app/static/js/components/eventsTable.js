import { eventMatchesFilters } from "../state.js";
import { fmtDate, causeColorVar } from "../utils.js";

function bandBadge(band) {
  if (band === "low (<30%)") return `<span class="badge risk-elevated">low &lt;30%</span>`;
  if (band === "moderate (30-60%)") return `<span class="badge risk-moderate">moderate</span>`;
  if (band === "high (>60%)") return `<span class="badge risk-low">high &gt;60%</span>`;
  if (band === "unusable") return `<span class="badge reported">unusable reading</span>`;
  return `<span class="badge reported">unknown</span>`;
}

function usabilityNote(u) {
  if (u === "STOCK NOT CONTEMPORANEOUS - do not interpret") {
    return `<div class="kpi-note" style="margin-top:3px;color:var(--scarcity)">reading not contemporaneous — do not interpret</div>`;
  }
  return "";
}

export function renderEventsTable(container, allEvents) {
  const rows = allEvents.filter(eventMatchesFilters);

  if (!rows.length) {
    container.innerHTML = `<div class="empty-state">No events match the current filters.</div>`;
    return;
  }

  container.innerHTML = `
    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Date</th><th>Action</th><th>Cause</th>
            <th class="num">Stock at event</th><th>Band</th>
            <th>BMC's stated reason</th><th>Confidence</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map(rowHtml).join("")}
        </tbody>
      </table>
    </div>`;
}

function rowHtml(e) {
  const colorVar = causeColorVar(e.cause_category);
  const stock = e.stock_pct_at_event !== null && e.stock_pct_at_event !== undefined
    ? `${Number(e.stock_pct_at_event).toFixed(2)}%` : "—";
  return `
    <tr>
      <td class="num">${fmtDate(e.event_date)}</td>
      <td>${capitalize(e.action)} ${e.cut_pct}%</td>
      <td>
        <span class="cause-cell"><span class="dot" style="background:var(${colorVar})"></span>${capitalize(e.cause_category)}</span>
      </td>
      <td class="num">${stock}${usabilityNote(e.stock_usability)}</td>
      <td>${bandBadge(e.stock_band)}</td>
      <td>${e.stated_reason}${e.stated_reason?.length >= 70 ? "…" : ""}</td>
      <td><span class="badge ${e.confidence}">${e.confidence}</span></td>
    </tr>`;
}

function capitalize(s) { return s ? s[0].toUpperCase() + s.slice(1) : ""; }

export function renderEventsTimeline(container, allEvents) {
  const dates = allEvents.map((e) => new Date(e.event_date).getTime());
  const min = Math.min(...dates), max = Math.max(...dates);
  const span = max - min || 1;

  const nodes = allEvents.map((e) => {
    const pct = ((new Date(e.event_date).getTime() - min) / span) * 100;
    const colorVar = causeColorVar(e.cause_category);
    const matched = eventMatchesFilters(e);
    const label = `${fmtDate(e.event_date)} — ${capitalize(e.action)} ${e.cut_pct}%, ${capitalize(e.cause_category)}`;
    return `
      <div class="timeline-node" tabindex="0"
           style="left:${pct}%; background:var(${colorVar}); ${matched ? "" : "opacity:.25"}"
           data-tip="${label}" aria-label="${label}">
      </div>
      <div class="timeline-label" style="left:${pct}%">${new Date(e.event_date).getFullYear()}</div>`;
  }).join("");

  container.innerHTML = `
    <div class="timeline">
      <div class="timeline-track">${nodes}</div>
    </div>`;
}
