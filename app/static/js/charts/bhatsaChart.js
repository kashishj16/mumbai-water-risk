import { cssVar } from "../utils.js";

let chartInstance = null;

function dayOfYear(iso) {
  const d = new Date(iso + "T00:00:00");
  const start = new Date(d.getFullYear(), 0, 0);
  return Math.floor((d - start) / 86400000);
}

export function renderBhatsaChart(canvas, bhatsaRows) {
  const byYear = {};
  bhatsaRows.forEach((r) => {
    const year = r.reading_date.slice(0, 4);
    (byYear[year] ||= []).push(r);
  });
  const years = Object.keys(byYear).sort();
  const ramp = ["--seq-1", "--seq-2", "--seq-3", "--seq-4", "--seq-5"];
  const textFaint = cssVar("--text-faint");
  const line = cssVar("--line");

  const datasets = years.map((year, i) => ({
    label: year,
    data: byYear[year]
      .sort((a, b) => a.reading_date.localeCompare(b.reading_date))
      .map((r) => ({ x: dayOfYear(r.reading_date), y: r.pct_of_live_cap })),
    borderColor: cssVar(ramp[Math.min(i, ramp.length - 1)]),
    backgroundColor: "transparent",
    borderWidth: i === years.length - 1 ? 2.6 : 1.6,
    pointRadius: 2,
    pointHoverRadius: 4,
    tension: 0.2,
  }));

  if (chartInstance) chartInstance.destroy();
  chartInstance = new Chart(canvas.getContext("2d"), {
    type: "line",
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "nearest", intersect: false },
      scales: {
        x: {
          type: "linear", min: 180, max: 300,
          ticks: {
            color: textFaint, font: { family: "ui-monospace", size: 10 },
            callback: (v) => new Date(2024, 0, v).toLocaleDateString("en-IN", { month: "short", day: "numeric" }),
          },
          grid: { color: line },
          title: { display: true, text: "Jul – Oct (day of year)", color: textFaint, font: { size: 10 } },
        },
        y: {
          min: 0, max: 100,
          ticks: { color: textFaint, font: { family: "ui-monospace", size: 10 }, callback: (v) => `${v}%` },
          grid: { color: line },
          title: { display: true, text: "% of live capacity", color: textFaint, font: { size: 10 } },
        },
      },
      plugins: {
        legend: {
          position: "top", align: "end",
          labels: { color: cssVar("--text-dim"), boxWidth: 10, boxHeight: 10, font: { size: 11, weight: "600" }, usePointStyle: true, pointStyle: "circle" },
        },
        tooltip: {
          callbacks: {
            label: (item) => `${item.dataset.label}: ${item.parsed.y}% of live capacity`,
          },
        },
      },
    },
  });
  return chartInstance;
}
