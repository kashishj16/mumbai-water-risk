import { cssVar } from "../utils.js";

let chartInstance = null;

export function renderYoyChart(canvas, yoyRows) {
  const labels = yoyRows.map((r) => r.month_day);
  const seriesColors = { y2024: "--seq-2", y2025: "--seq-4", y2026: "--accent" };

  const datasets = ["y2024", "y2025", "y2026"].map((key) => ({
    label: key.replace("y", ""),
    data: yoyRows.map((r) => r[key]),
    backgroundColor: cssVar(seriesColors[key]),
    borderRadius: 4,
    barThickness: 22,
  }));

  if (chartInstance) chartInstance.destroy();
  chartInstance = new Chart(canvas.getContext("2d"), {
    type: "bar",
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: cssVar("--text-dim"), font: { family: "ui-monospace", size: 10 } }, grid: { display: false } },
        y: {
          min: 0, max: 100,
          ticks: { color: cssVar("--text-faint"), font: { family: "ui-monospace", size: 10 }, callback: (v) => `${v}%` },
          grid: { color: cssVar("--line") },
        },
      },
      plugins: {
        legend: {
          position: "top", align: "end",
          labels: { color: cssVar("--text-dim"), boxWidth: 10, boxHeight: 10, font: { size: 11, weight: "600" } },
        },
        tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${item.parsed.y}%` } },
      },
    },
  });
  return chartInstance;
}
