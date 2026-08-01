import { setFilter, clearFilters, hasActiveFilters, state } from "../state.js";

function bandShortLabel(band) {
  return { "low (<30%)": "Low <30%", "moderate (30-60%)": "Moderate 30–60%", "high (>60%)": "High >60%", unusable: "Unusable reading", unknown: "Unknown" }[band] || band;
}

export function renderFilters(container, filterOptions) {
  container.innerHTML = `
    <div class="filter-group">
      <label class="filter-label" for="f-lake">Lake</label>
      <select id="f-lake" class="filter-select">
        <option value="">All lakes</option>
        ${filterOptions.lakes.map((l) => `<option value="${l}">${l}</option>`).join("")}
      </select>
    </div>
    <div class="filter-group">
      <label class="filter-label" for="f-cause">Cause</label>
      <select id="f-cause" class="filter-select">
        <option value="">All causes</option>
        ${filterOptions.causes.map((c) => `<option value="${c}">${c[0].toUpperCase() + c.slice(1)}</option>`).join("")}
      </select>
    </div>
    <div class="filter-group">
      <label class="filter-label" for="f-year">Year</label>
      <select id="f-year" class="filter-select">
        <option value="">All years</option>
        ${filterOptions.years.map((y) => `<option value="${y}">${y}</option>`).join("")}
      </select>
    </div>
    <div class="filter-group">
      <label class="filter-label" for="f-band">Stock band</label>
      <select id="f-band" class="filter-select">
        <option value="">All bands</option>
        ${filterOptions.stock_bands.map((b) => `<option value="${b}">${bandShortLabel(b)}</option>`).join("")}
      </select>
    </div>
    <div class="filter-active-note" id="filter-note" hidden>
      <span id="filter-note-text"></span>
      <button class="filter-clear" id="filter-clear-btn" type="button">Clear filters</button>
    </div>
  `;

  const selects = { lake: "#f-lake", cause: "#f-cause", year: "#f-year", band: "#f-band" };
  Object.entries(selects).forEach(([key, sel]) => {
    container.querySelector(sel).addEventListener("change", (e) => setFilter(key, e.target.value));
  });
  container.querySelector("#filter-clear-btn").addEventListener("click", () => {
    Object.values(selects).forEach((sel) => { container.querySelector(sel).value = ""; });
    clearFilters();
  });

  updateFilterNote(container);
}

export function updateFilterNote(container) {
  const note = container.querySelector("#filter-note");
  const text = container.querySelector("#filter-note-text");
  if (!note) return;
  const active = hasActiveFilters();
  note.hidden = !active;
  if (active) {
    const parts = Object.entries(state.filters).filter(([, v]) => v).map(([, v]) => v);
    text.textContent = `Filtering: ${parts.join(" · ")}`;
  }
}

/** Reflect an externally-set filter (e.g. clicking a network node) into the selects. */
export function syncFilterControls(container) {
  container.querySelector("#f-lake").value = state.filters.lake || "";
  container.querySelector("#f-cause").value = state.filters.cause || "";
  container.querySelector("#f-year").value = state.filters.year || "";
  container.querySelector("#f-band").value = state.filters.band || "";
  updateFilterNote(container);
}
