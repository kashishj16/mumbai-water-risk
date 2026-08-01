const ENDPOINTS = {
  summary: "/api/summary",
  lakes: "/api/lakes",
  cutEvents: "/api/cut_events",
  causeBreakdown: "/api/cause_breakdown",
  case2026: "/api/case_2026",
  yearOnYear: "/api/year_on_year",
  bhatsa: "/api/bhatsa",
  bhatsaYearly: "/api/bhatsa/yearly",
  systemStock: "/api/system_stock",
  filters: "/api/filters",
  validation: "/api/validation",
};

async function get(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`${path} responded ${res.status}`);
  return res.json();
}

/** Fetch every endpoint in parallel and return a { key: data } map. */
export async function fetchAll() {
  const entries = Object.entries(ENDPOINTS);
  const results = await Promise.all(entries.map(([, path]) => get(path)));
  const out = {};
  entries.forEach(([key], i) => { out[key] = results[i]; });
  return out;
}

export { ENDPOINTS, get };
