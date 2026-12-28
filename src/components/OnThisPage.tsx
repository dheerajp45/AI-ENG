"use client";

import { useEffect, useRef, useState } from "react";

export type PageSection = { id: string; label: string };

export function OnThisPage({ sections }: { sections: PageSection[] }) {
  const [active, setActive] = useState(sections[0]?.id);
  const nav = useRef<HTMLElement>(null);

  useEffect(() => {
    const seen = new Set<string>();
    const watcher = new IntersectionObserver(
      (changes) => {
        for (const c of changes) {
          if (c.isIntersecting) seen.add(c.target.id);
          else seen.delete(c.target.id);
        }
        const first = sections.find((s) => seen.has(s.id));
        if (first) setActive(first.id);
      },
      { rootMargin: "-80px 0px -60% 0px" }
    );
    for (const s of sections) {
      const el = document.getElementById(s.id);
      if (el) watcher.observe(el);
    }
    return () => watcher.disconnect();
  }, [sections]);

  // Keep the current section in view inside the right rail without moving the page.
  useEffect(() => {
    const box = nav.current;
    const current = box?.querySelector<HTMLElement>("[aria-current=location]");
    if (!box || !current || box.scrollHeight <= box.clientHeight) return;
    const a = box.getBoundingClientRect();
    const b = current.getBoundingClientRect();
    const pinned = box.querySelector<HTMLElement>("p")?.offsetHeight ?? 24;
    if (b.top < a.top + pinned || b.bottom > a.bottom - 24) {
      box.scrollTop += b.top - a.top - a.height / 3;
    }
  }, [active]);

  return (
    <nav className="rail" aria-label="On this page" ref={nav}>
      <p>On this page</p>
      <ul>
        {sections.map((s) => (
          <li key={s.id}>
            <a href={`#${s.id}`} aria-current={active === s.id ? "location" : undefined}>
              {s.label}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
