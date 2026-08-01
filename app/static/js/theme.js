import { icon } from "./icons.js";

const STORAGE_KEY = "mwr-theme";

export function initTheme(toggleEl) {
  const stored = localStorage.getItem(STORAGE_KEY);
  const preferred = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  applyTheme(stored || preferred, toggleEl);

  toggleEl.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(next, toggleEl);
    localStorage.setItem(STORAGE_KEY, next);
  });
}

function applyTheme(theme, toggleEl) {
  document.documentElement.dataset.theme = theme;
  toggleEl.innerHTML = theme === "dark" ? icon("moon") : icon("sun");
  toggleEl.setAttribute("aria-label", theme === "dark" ? "Switch to light theme" : "Switch to dark theme");
  // Chart.js instances read CSS variables at draw time; nudge a redraw.
  window.dispatchEvent(new CustomEvent("mwr:theme-changed", { detail: { theme } }));
}
