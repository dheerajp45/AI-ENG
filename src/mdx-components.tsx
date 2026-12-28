import type { MDXComponents } from "mdx/types";
import type { ReactNode } from "react";
import { Code } from "@/components/lesson/Code";
import { Example, Mistake, More, Note, Question, Quiz } from "@/components/lesson/Blocks";
import { Figure, Flow } from "@/components/lesson/Figure";
import { Term } from "@/components/lesson/Term";
import { headingId } from "@/lib/lessons";

function textOf(node: ReactNode): string {
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(textOf).join("");
  return "";
}

/** Everything a lesson file (src/content/lessons/*.mdx) can use without importing it. */
const components: MDXComponents = {
  h2: ({ children }) => <h2 id={headingId(textOf(children))}>{children}</h2>,
  a: ({ href = "", children }) =>
    href.startsWith("http") ? (
      <a href={href} target="_blank" rel="noopener noreferrer">
        {children}
      </a>
    ) : (
      <a href={href}>{children}</a>
    ),
  table: ({ children }) => (
    <div className="table-scroll" tabIndex={0} role="region" aria-label="Table">
      <table>{children}</table>
    </div>
  ),
  Code,
  Example,
  Figure,
  Flow,
  Mistake,
  More,
  Note,
  Question,
  Quiz,
  Term,
};

export function useMDXComponents(): MDXComponents {
  return components;
}
