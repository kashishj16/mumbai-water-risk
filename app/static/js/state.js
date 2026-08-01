// Minimal pub-sub store. The whole dataset behind this dashboard is small by
// design (see README "Statistical honesty") — every endpoint is fetched once
// on load and filters are applied client-side against that in-memory copy.
// A dataset this size does not warrant a server round-trip per filter change.

const listeners = new Set();

export const state = {
  data: {},              // raw API payloads, keyed by endpoint name
  filters: { lake: null, cause: null, year: null, band: null },
  loaded: false,
};

export function setData(key, value) {
  state.data[key] = value;
}

export function setFilter(key, value) {
  state.filters[key] = value || null;
  notify();
}

export function clearFilters() {
  state.filters = { lake: null, cause: null, year: null, band: null };
  notify();
}

export function hasActiveFilters() {
  return Object.values(state.filters).some(Boolean);
}

export function onChange(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

function notify() {
  listeners.forEach((fn) => fn(state.filters));
}

// ---- filter predicates shared by every component ----
export function eventMatchesFilters(e) {
  const f = state.filters;
  if (f.cause && e.cause_category !== f.cause) return false;
  if (f.year && !e.event_date.startsWith(f.year)) return false;
  if (f.band && e.stock_band !== f.band) return false;
  return true;
}

export function lakeMatchesFilter(lakeName) {
  return !state.filters.lake || state.filters.lake === lakeName;
}
