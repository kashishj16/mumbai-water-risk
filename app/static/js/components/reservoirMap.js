import { setFilter, state } from "../state.js";

const W = 660, H = 400;
const LAKE_X = 92, HUB_X = 360, SYS_X = 590;

function stockColorVar(pct) {
  if (pct === null || pct === undefined) return "--text-faint";
  if (pct < 30) return "--risk-elevated";
  if (pct < 60) return "--risk-moderate";
  return "--risk-low";
}

function radiusFor(shareOfSystem) {
  // Area-proportional: r ∝ sqrt(share), clamped to a readable range.
  const r = 9 + Math.sqrt(shareOfSystem) * 5.6;
  return Math.max(9, Math.min(30, r));
}

function curve(x1, y1, x2, y2) {
  const mx = (x1 + x2) / 2;
  return `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`;
}

export function renderReservoirMap(container, lakes) {
  const sorted = [...lakes].sort((a, b) => b.pct_of_system_capacity - a.pct_of_system_capacity);
  const n = sorted.length;
  const topPad = 30, botPad = 30;
  const step = (H - topPad - botPad) / Math.max(n - 1, 1);
  const positions = {};
  sorted.forEach((l, i) => { positions[l.lake] = { x: LAKE_X, y: topPad + i * step }; });

  // hub membership derived from the actual treatment_plant field, not hardcoded
  const bandhup = sorted.filter((l) => (l.treatment_plant || "").includes("Bhandup"));
  const panjrapur = sorted.filter((l) => (l.treatment_plant || "").includes("Panjrapur"));
  const avgY = (arr) => arr.reduce((s, l) => s + positions[l.lake].y, 0) / arr.length;
  const bandhupY = avgY(bandhup);
  const panjrapurY = avgY(panjrapur);

  let edges = "";
  bandhup.forEach((l) => {
    const p = positions[l.lake];
    edges += `<path class="network-edge" d="${curve(p.x + 26, p.y, HUB_X - 34, bandhupY)}"/>`;
  });
  panjrapur.forEach((l) => {
    const p = positions[l.lake];
    edges += `<path class="network-edge" d="${curve(p.x + 26, p.y, HUB_X - 34, panjrapurY)}"/>`;
  });
  const sysY = H / 2;
  edges += `<path class="network-edge" d="${curve(HUB_X + 34, bandhupY, SYS_X - 22, sysY)}"/>`;
  edges += `<path class="network-edge" d="${curve(HUB_X + 34, panjrapurY, SYS_X - 22, sysY)}"/>`;

  let nodes = "";
  sorted.forEach((l) => {
    const p = positions[l.lake];
    const r = radiusFor(l.pct_of_system_capacity);
    const colorVar = stockColorVar(l.stock_pct);
    const selected = state.filters.lake === l.lake;
    const dimmed = state.filters.lake && !selected;
    nodes += `
      <g class="network-node${selected ? " selected" : ""}${dimmed ? " dimmed" : ""}"
         data-lake="${l.lake}" tabindex="0" role="button"
         aria-label="${l.lake}, ${l.stock_pct}% full, ${l.pct_of_system_capacity}% of system capacity">
        <circle class="node-ring" cx="${p.x}" cy="${p.y}" r="${r}" fill="var(${colorVar})" fill-opacity="0.16" stroke="var(${colorVar})" stroke-width="2"/>
        <circle cx="${p.x}" cy="${p.y}" r="${Math.max(r - 6, 3)}" fill="var(${colorVar})"/>
        <text class="n-name" x="${p.x + r + 8}" y="${p.y - 2}">${l.lake}</text>
        <text class="n-pct" x="${p.x + r + 8}" y="${p.y + 11}" fill="var(${colorVar})">${l.stock_pct.toFixed(1)}%</text>
      </g>`;
  });

  const hubs = `
    <g>
      <rect class="network-hub" x="${HUB_X - 30}" y="${bandhupY - 16}" width="60" height="32" rx="6"/>
      <text class="network-hub-label" x="${HUB_X}" y="${bandhupY + 4}" text-anchor="middle">Bhandup</text>
    </g>
    <g>
      <rect class="network-hub" x="${HUB_X - 30}" y="${panjrapurY - 16}" width="60" height="32" rx="6"/>
      <text class="network-hub-label" x="${HUB_X}" y="${panjrapurY + 4}" text-anchor="middle">Panjrapur</text>
    </g>
    <g>
      <rect class="network-hub" x="${SYS_X - 22}" y="${sysY - 22}" width="44" height="44" rx="8" fill="var(--accent-soft)" stroke="var(--accent)"/>
      <text class="network-hub-label" x="${SYS_X}" y="${sysY + 4}" text-anchor="middle" fill="var(--accent)">System</text>
    </g>`;

  container.innerHTML = `
    <div class="network-wrap">
      <svg class="network-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Schematic diagram of Mumbai's seven supply lakes flowing through Bhandup and Panjrapur treatment plants to the city system">
        ${edges}
        ${nodes}
        ${hubs}
      </svg>
      <p class="network-caption">Schematic, not to scale. Node size = share of system capacity · node color = current fill level · click a lake to filter the dashboard.</p>
    </div>`;

  container.querySelectorAll(".network-node").forEach((node) => {
    const activate = () => {
      const lake = node.dataset.lake;
      setFilter("lake", state.filters.lake === lake ? null : lake);
    };
    node.addEventListener("click", activate);
    node.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); activate(); } });
  });
}
