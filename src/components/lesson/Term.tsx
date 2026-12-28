import type { ReactNode } from "react";
import { glossary } from "@/lib/content";
import { termId } from "@/lib/search";

/** "Token" and "LLM (Large Language Model)" can both be found by their short name. */
const byName = new Map(
  glossary.flatMap((g) => [
    [termId(g.term), g] as const,
    [termId(g.term.replace(/\s*\(.*\)$/, "")), g] as const,
  ])
);

/**
 * A glossary word. Hover or focus shows the meaning, a click or tap opens it in a sheet.
 * It is a span, not a button element, so that it wraps and keeps its punctuation like normal text.
 * Use it once per section: <Term>token</Term> or <Term of="token">tokens</Term>.
 */
export function Term({ of, children }: { of?: string; children: ReactNode }) {
  const name = of ?? (typeof children === "string" ? children : "");
  const entry = byName.get(termId(name));
  if (!entry) throw new Error(`<Term>: "${name}" is not in glossary.json`);
  return (
    <span
      role="button"
      tabIndex={0}
      className="term"
      data-name={entry.term}
      data-def={entry.def}
      data-example={entry.example}
      data-href={`/glossary#${termId(entry.term)}`}
    >
      {children}
    </span>
  );
}
