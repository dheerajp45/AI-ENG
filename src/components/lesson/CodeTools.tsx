"use client";

import { useState, useSyncExternalStore, type KeyboardEvent, type MouseEvent } from "react";
import { LS_CODE, type CodeLang } from "@/lib/codeLang";

/* The chosen language lives on <html data-code>, so CSS shows the right pane before React loads. */
const listeners = new Set<() => void>();
const current = (): CodeLang => (document.documentElement.getAttribute("data-code") === "js" ? "js" : "py");

function choose(lang: CodeLang) {
  document.documentElement.setAttribute("data-code", lang);
  try {
    localStorage.setItem(LS_CODE, lang);
  } catch {
    /* Storage is blocked: the choice lasts for this visit. */
  }
  listeners.forEach((fn) => fn());
}

function subscribe(fn: () => void) {
  listeners.add(fn);
  return () => void listeners.delete(fn);
}

const TABS: { lang: CodeLang; label: string }[] = [
  { lang: "py", label: "Python" },
  { lang: "js", label: "JavaScript" },
];

export function LangTabs({ id }: { id: string }) {
  const active = useSyncExternalStore(subscribe, current, () => "py" as const);

  function pick(lang: CodeLang, button: HTMLElement) {
    // Every code block on the page switches, so hold this one still under the pointer.
    const before = button.getBoundingClientRect().top;
    choose(lang);
    window.scrollBy(0, button.getBoundingClientRect().top - before);
  }
  function onKey(e: KeyboardEvent<HTMLDivElement>) {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    const next = active === "py" ? "js" : "py";
    const button = e.currentTarget.querySelector<HTMLElement>(`[data-tab="${next}"]`);
    if (!button) return;
    pick(next, button);
    button.focus();
  }

  return (
    <div className="code-tabs" role="tablist" aria-label="Programming language" onKeyDown={onKey}>
      {TABS.map((t) => (
        <button
          key={t.lang}
          type="button"
          role="tab"
          data-tab={t.lang}
          aria-selected={active === t.lang}
          aria-controls={`${id}-${t.lang}`}
          tabIndex={active === t.lang ? 0 : -1}
          onClick={(e) => pick(t.lang, e.currentTarget)}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}

export function CopyCode() {
  const [state, setState] = useState<"Copy" | "Copied" | "Copy failed">("Copy");

  async function copy(e: MouseEvent<HTMLButtonElement>) {
    const panes = e.currentTarget.closest(".code")?.querySelectorAll<HTMLElement>(".code-pane") ?? [];
    const shown = [...panes].find((p) => p.offsetParent !== null);
    try {
      await navigator.clipboard.writeText(shown?.innerText ?? "");
      setState("Copied");
    } catch {
      setState("Copy failed");
    }
    setTimeout(() => setState("Copy"), 1500);
  }

  return (
    <button type="button" className="code-copy" onClick={copy} aria-label={state === "Copy" ? "Copy code" : undefined}>
      {state}
    </button>
  );
}
