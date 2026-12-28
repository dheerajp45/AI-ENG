"use client";

import { Icon } from "@/components/Icon";
import { LS_THEME } from "@/lib/theme";

/* The theme lives on <html data-theme>. CSS decides which icon to show. */
function toggleTheme() {
  const root = document.documentElement;
  const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
  root.setAttribute("data-theme", next);
  try {
    localStorage.setItem(LS_THEME, next);
  } catch {
    /* Storage is blocked: the choice lasts for this visit. */
  }
}

export function ThemeToggle() {
  return (
    <button className="icon-btn theme-toggle" type="button" onClick={toggleTheme} aria-label="Switch between light and dark">
      <Icon name="moon" />
      <Icon name="sun" />
    </button>
  );
}
