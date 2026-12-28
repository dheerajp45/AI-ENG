import type { ReactNode } from "react";
import { Icon } from "@/components/Icon";

function Callout({ kind, label, children }: { kind: string; label: string; children: ReactNode }) {
  return (
    <aside className="callout" data-kind={kind} aria-label={label}>
      <strong className="callout-label">{label}</strong>
      {children}
    </aside>
  );
}

/* The only three callouts. Use them rarely, or they stop standing out. */
export const Note = ({ children }: { children: ReactNode }) => (
  <Callout kind="note" label="Note">
    {children}
  </Callout>
);
export const Example = ({ children }: { children: ReactNode }) => (
  <Callout kind="example" label="Example">
    {children}
  </Callout>
);
export const Mistake = ({ children }: { children: ReactNode }) => (
  <Callout kind="mistake" label="Common mistake">
    {children}
  </Callout>
);

/** Extra detail a reader can leave closed. Never hide the main explanation in here. */
export function More({ title, children }: { title: string; children: ReactNode }) {
  return (
    <details className="more">
      <summary>
        <span>{title}</span>
        <Icon name="chevron" />
      </summary>
      <div>{children}</div>
    </details>
  );
}

export function Quiz({ children }: { children: ReactNode }) {
  return <ol className="quiz">{children}</ol>;
}

export function Question({ q, children }: { q: string; children: ReactNode }) {
  return (
    <li>
      <p>{q}</p>
      <details>
        <summary>Show the answer</summary>
        <div>{children}</div>
      </details>
    </li>
  );
}
