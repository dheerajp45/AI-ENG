"use client";

import Link from "next/link";
import { useProgress } from "@/lib/progress";

export function SiteHeader() {
  const { theme, toggleTheme } = useProgress();
  return (
    <header className="topbar">
      <div className="topbar-inner">
        <Link className="brand" href="/">
          <span className="brand-mark">AI</span>
          <span className="hide-sm">AI Engineer Roadmap</span>
        </Link>
        <nav>
          <Link className="btn" href="/glossary">
            Glossary
          </Link>
          <button className="btn" type="button" onClick={toggleTheme} aria-label="Toggle theme">
            {theme === "dark" ? "Light" : "Dark"}
          </button>
        </nav>
      </div>
    </header>
  );
}
