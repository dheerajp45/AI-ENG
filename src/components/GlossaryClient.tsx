"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import type { GlossaryTerm } from "@/lib/content";

export function GlossaryClient({ terms }: { terms: GlossaryTerm[] }) {
  const [q, setQ] = useState("");
  const items = useMemo(() => {
    const sorted = [...terms].sort((a, b) => a.term.localeCompare(b.term));
    const query = q.trim().toLowerCase();
    if (!query) return sorted;
    return sorted.filter((g) =>
      `${g.term} ${g.def} ${g.example || ""}`.toLowerCase().includes(query)
    );
  }, [terms, q]);

  return (
    <>
      <nav className="crumb">
        <Link href="/">Home</Link>
        <span className="sep">/</span>
        <span>Glossary</span>
      </nav>
      <h1>Glossary</h1>
      <p className="lead">Every term and metric, in one place.</p>
      <input
        className="search-field"
        type="search"
        placeholder="Filter terms…"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        aria-label="Filter glossary"
      />
      <dl className="glossary-grid">
        {items.length === 0 && <p className="faint">Nothing matches that search.</p>}
        {items.map((g) => (
          <div className="gterm" key={g.term}>
            <dt>{g.term}</dt>
            <dd>
              {g.def}
              {g.example ? <span className="gex">Example: {g.example}</span> : null}
            </dd>
          </div>
        ))}
      </dl>
    </>
  );
}
