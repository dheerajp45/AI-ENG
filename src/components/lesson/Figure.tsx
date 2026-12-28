import { Fragment, type ReactNode } from "react";

/** A diagram with a caption. `alt` describes it for people who cannot see it. */
export function Figure({ alt, caption, children }: { alt: string; caption?: string; children: ReactNode }) {
  return (
    <figure className="figure">
      <div role="img" aria-label={alt}>
        {children}
      </div>
      {caption && <figcaption>{caption}</figcaption>}
    </figure>
  );
}

export function Arrow() {
  return (
    <svg className="flow-arrow" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 12h17m-6-6 6 6-6 6" />
    </svg>
  );
}

/** Steps joined by arrows: side by side on a wide screen, stacked on a phone. */
export function Flow({
  steps,
  loop,
  caption,
}: {
  steps: { title: string; text: string }[];
  loop?: string;
  caption?: string;
}) {
  return (
    <figure className="figure">
      <ol className="flow">
        {steps.map((s, i) => (
          <Fragment key={s.title}>
            {i > 0 && (
              <li className="flow-join" aria-hidden="true">
                <Arrow />
              </li>
            )}
            <li className="flow-step">
              <strong>{s.title}</strong>
              <span>{s.text}</span>
            </li>
          </Fragment>
        ))}
      </ol>
      {loop && (
        <p className="flow-loop">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M20 6v5a4 4 0 0 1-4 4H5m4-4-4 4 4 4" />
          </svg>
          {loop}
        </p>
      )}
      {caption && <figcaption>{caption}</figcaption>}
    </figure>
  );
}
