import { cssVar, causeColorVar } from "../utils.js";

let chartInstance = null;

export function renderCauseDonut(canvas, causeBreakdown) {
  const labels = causeBreakdown.map((c) => c.cause_category[0].toUpperCase() + c.cause_category.slice(1));
  const colors = causeBreakdown.map((c) => cssVar(causeColorVar(c.cause_category)));
  const values = causeBreakdown.map((c) => c.events);

  if (chartInstance) chartInstance.destroy();
  chartInstance = new Chart(canvas.getContext("2d"), {
    type: "doughnut",
    data: {
      labels,
      datasets: [{ data: values, backgroundColor: colors, borderColor: cssVar("--surface"), borderWidth: 2 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: {
        legend: {
          position: "right",
          labels: { color: cssVar("--text-dim"), boxWidth: 10, boxHeight: 10, font: { size: 11, weight: "600" }, usePointStyle: true, pointStyle: "circle" },
        },
        tooltip: {
          callbacks: {
            label: (item) => {
              const c = causeBreakdown[item.dataIndex];
              return [`${item.label}: ${item.parsed} events`, `avg stock when known: ${c.avg_stock_pct_when_known ?? "—"}%`];
            },
          },
        },
      },
    },
  });
  return chartInstance;
}
