import { cssVar } from "../utils.js";
import { state, setFilter } from "../state.js";

let chartInstance = null;

export function renderDaysOfSupplyChart(canvas, lakes) {
  const sorted = [...lakes].sort((a, b) => b.days_if_sole_source - a.days_if_sole_source);
  const accent = cssVar("--accent");
  const faint = cssVar("--surface-3");
  const selectedLake = state.filters.lake;

  const colors = sorted.map((l) => (selectedLake && selectedLake !== l.lake ? faint : accent));

  if (chartInstance) chartInstance.destroy();
  chartInstance = new Chart(canvas.getContext("2d"), {
    type: "bar",
    data: {
      labels: sorted.map((l) => l.lake),
      datasets: [{
        data: sorted.map((l) => l.days_if_sole_source),
        backgroundColor: colors,
        borderRadius: 4,
        barThickness: 16,
      }],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: {
          ticks: { color: cssVar("--text-faint"), font: { family: "ui-monospace", size: 10 }, callback: (v) => `${v}d` },
          grid: { color: cssVar("--line") },
          title: { display: true, text: "Days of supply if this lake were the sole source", color: cssVar("--text-faint"), font: { size: 10 } },
        },
        y: {
          ticks: { color: cssVar("--text-dim"), font: { size: 11, weight: "600" } },
          grid: { display: false },
        },
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => {
              const l = sorted[item.dataIndex];
              return [`${l.days_if_sole_source} days`, `${l.stock_pct}% full · ${l.pct_of_system_capacity}% of system capacity`];
            },
          },
        },
      },
      onClick: (evt, elements) => {
        if (!elements.length) return;
        const lake = sorted[elements[0].index].lake;
        setFilter("lake", state.filters.lake === lake ? null : lake);
      },
    },
  });
  return chartInstance;
}
