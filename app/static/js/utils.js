export function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

export function fmtPct(v, digits = 1) {
  if (v === null || v === undefined) return "—";
  return `${Number(v).toFixed(digits)}%`;
}

export function fmtNum(v) {
  if (v === null || v === undefined) return "—";
  return Number(v).toLocaleString("en-IN");
}

export function fmtDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso + "T00:00:00");
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

export function fmtDateShort(iso) {
  if (!iso) return "—";
  const d = new Date(iso + "T00:00:00");
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short" });
}

export function causeColorVar(cause) {
  return { scarcity: "--scarcity", conveyance: "--conveyance", precaution: "--precaution" }[cause] || "--text-faint";
}

export function riskClass(label) {
  return { low: "risk-low", moderate: "risk-moderate", elevated: "risk-elevated" }[label] || "";
}

/** Re-run fn on next animation frame after theme changes (charts need real hex, not var()). */
export function onThemeChange(fn) {
  window.addEventListener("mwr:theme-changed", () => requestAnimationFrame(fn));
}

export function el(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}
