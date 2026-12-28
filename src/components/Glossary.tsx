"use client";

import { useMemo, useState } from "react";
import type { GlossaryTerm } from "@/lib/content";
import { termId } from "@/lib/search";

const letterOf = (term: string) => (/^[a-z]/i.test(term) ? term[0].toUpperCase() : "#");

export function Glossary({ terms }: { terms: GlossaryTerm[] }) {
  const [query, setQuery] = useState("");
  const groups = useMemo(() => {
    const q = query.trim().toLowerCase();
    const found = q ? terms.filter((g) => `${g.term} ${g.def} ${g.example ?? ""}`.toLowerCase().includes(q)) : terms;
    const map = new Map<string, GlossaryTerm[]>();
    for (const g of found) map.set(letterOf(g.term), [...(map.get(letterOf(g.term)) ?? []), g]);
    return [...map];
  }, [terms, query]);
  const shown = groups.reduce((n, [, list]) => n + list.length, 0);

  return (
    <>
      <div className="glossary-tools">
        <input
          type="search"
          placeholder="Filter terms"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Filter glossary terms, definitions and examples"
        />
        <nav aria-label="Jump to a letter">
          {groups.map(([letter]) => (
            <a key={letter} href={`#letter-${letter === "#" ? "other" : letter}`}>
              {letter}
            </a>
          ))}
        </nav>
        <p className="sr-only" role="status">
          {query ? `${shown} terms found` : ""}
        </p>
      </div>

      {shown === 0 && <p className="empty">Nothing matches “{query.trim()}”. Try a shorter word.</p>}

      {groups.map(([letter, list]) => (
        <section key={letter} className="letter" id={`letter-${letter === "#" ? "other" : letter}`}>
          <h2>{letter}</h2>
          <dl>
            {list.map((g) => (
              <div key={g.term} id={termId(g.term)}>
                <dt>{g.term}</dt>
                <dd>
                  {g.def}
                  {g.example && <p>Example: {g.example}</p>}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </>
  );
}
