import { cssVar, causeColorVar } from "../utils.js";

let chartInstance = null;

function dayOfMonth(iso) { return Number(iso.slice(8, 10)); }

const eventAnnotationPlugin = {
  id: "eventAnnotations",
  afterDatasetsDraw(chart, args, opts) {
    const events = opts.events || [];
    const { ctx, chartArea, scales } = chart;
    if (!chartArea) return;
    ctx.save();
    events.forEach((e, i) => {
      const x = scales.x.getPixelForValue(dayOfMonth(e.event_date));
      if (x < chartArea.left || x > chartArea.right) return;
      const color = getComputedStyle(document.documentElement).getPropertyValue(causeColorVar(e.cause_category)).trim();
      ctx.strokeStyle = color;
      ctx.setLineDash([4, 3]);
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.moveTo(x, chartArea.top + 4);
      ctx.lineTo(x, chartArea.bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = color;
      ctx.font = "600 10px " + getComputedStyle(document.body).fontFamily;
      ctx.textAlign = i % 2 === 0 ? "left" : "left";
      const label = `${e.action} ${e.cut_pct}% — ${e.cause_category}`;
      ctx.fillText(label, x + 5, chartArea.top + 12 + (i % 2) * 13);
    });
    ctx.restore();
  },
};

export function renderTrajectoryChart(canvas, caseData, cutEvents) {
  const accent = cssVar("--accent");
  const text = cssVar("--text");
  const textFaint = cssVar("--text-faint");
  const line = cssVar("--line");

  const points = caseData.map((r) => ({ x: dayOfMonth(r.obs_date), y: r.system_stock_pct }));
  const julyEvents = cutEvents.filter((e) => e.event_date >= "2026-07-01" && e.event_date <= "2026-07-31");

  if (chartInstance) chartInstance.destroy();
  chartInstance = new Chart(canvas.getContext("2d"), {
    type: "line",
    data: {
      datasets: [{
        label: "System stock (%)",
        data: points,
        borderColor: accent,
        backgroundColor: hexToRgba(accent, 0.14),
        fill: "origin",
        tension: 0.15,
        pointRadius: 4,
        pointHoverRadius: 6,
        pointBackgroundColor: accent,
        borderWidth: 2.4,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      layout: { padding: { top: 30 } },
      scales: {
        x: {
          type: "linear",
          min: 12, max: 29,
          ticks: { color: textFaint, font: { family: "ui-monospace", size: 10 }, callback: (v) => `${v} Jul` },
          grid: { color: line },
        },
        y: {
          min: 0, max: 100,
          ticks: { color: textFaint, font: { family: "ui-monospace", size: 10 }, callback: (v) => `${v}%` },
          grid: { color: line },
        },
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            title: (items) => `${items[0].parsed.x} July 2026`,
            label: (item) => `System stock: ${item.parsed.y}%`,
          },
        },
        eventAnnotations: { events: julyEvents },
      },
    },
    plugins: [eventAnnotationPlugin],
  });

  return chartInstance;
}

function hexToRgba(hex, alpha) {
  const h = hex.replace("#", "");
  const bigint = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16);
  const r = (bigint >> 16) & 255, g = (bigint >> 8) & 255, b = bigint & 255;
  return `rgba(${r},${g},${b},${alpha})`;
}

export { hexToRgba };
