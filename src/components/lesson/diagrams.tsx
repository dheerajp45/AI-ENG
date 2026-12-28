/* Diagrams that need more than <Flow>. They are plain HTML and SVG, so text stays readable on a phone. */

/** A sentence cut into tokens. A dot stands for a space, because spaces belong to tokens. */
export function Tokens({ rows }: { rows: { label: string; tokens: string[] }[] }) {
  return (
    <div className="chip-rows">
      {rows.map((r) => (
        <div key={r.label}>
          <p>{r.label}</p>
          <div className="chips">
            {r.tokens.map((t, i) => (
              <span className="chip" key={i}>
                {t.replaceAll(" ", "·")}
              </span>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

/** Attention drawn as a highlighter: the stronger the colour, the more the focus word looks at it. */
export function Highlighter({ words, focus }: { words: [word: string, look: number][]; focus: number }) {
  return (
    <div className="glow">
      {words.map(([word, look], i) => (
        <span key={i} data-focus={i === focus || undefined} style={{ "--look": look } as React.CSSProperties}>
          {word}
        </span>
      ))}
    </div>
  );
}

export type ChanceSet = { title: string; note: string; chances: [word: string, share: number][] };

export function Chances({ sets }: { sets: ChanceSet[] }) {
  return (
    <div className="bars">
      {sets.map((s) => (
        <div key={s.title}>
          <h4>
            {s.title}
            <small>{s.note}</small>
          </h4>
          <dl>
            {s.chances.map(([word, share]) => (
              <div key={word}>
                <dt>{word}</dt>
                <i style={{ width: `${share * 100}%` }} />
                <dd>{Math.round(share * 100)}%</dd>
              </div>
            ))}
          </dl>
        </div>
      ))}
    </div>
  );
}

/** What fills a context window, top to bottom. `share` sets the height of each part. */
export function ContextWindow({ parts }: { parts: { name: string; text: string; share: number; free?: boolean }[] }) {
  return (
    <div className="window">
      {parts.map((p) => (
        <div key={p.name} data-fill={p.free ? "free" : undefined} style={{ minHeight: `${p.share}rem` }}>
          <strong>{p.name}</strong>
          <span>{p.text}</span>
        </div>
      ))}
    </div>
  );
}

export type MapPoint = { word: string; x: number; y: number; side?: "left" | "right" };
export type MapGroup = { label: string; x: number; y: number; rx: number; ry: number };

/** Words placed by meaning. Coordinates are in a 380 by 300 box. */
export function MeaningMap({ points, groups }: { points: MapPoint[]; groups: MapGroup[] }) {
  return (
    <div className="map">
      <svg viewBox="0 0 380 300">
        {groups.map((g) => (
          <g key={g.label}>
            <ellipse cx={g.x} cy={g.y} rx={g.rx} ry={g.ry} />
            <text className="map-label" x={g.x} y={g.y - g.ry - 8} textAnchor="middle">
              {g.label}
            </text>
          </g>
        ))}
        {points.map((p) => (
          <g key={p.word}>
            <circle cx={p.x} cy={p.y} r="4" />
            <text x={p.side === "left" ? p.x - 9 : p.x + 9} y={p.y + 5} textAnchor={p.side === "left" ? "end" : "start"}>
              {p.word}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

export function Messages({ rows }: { rows: { role: string; text: string }[] }) {
  return (
    <div className="stack">
      {rows.map((r, i) => (
        <div key={i}>
          <strong>{r.role}</strong>
          <span>{r.text}</span>
        </div>
      ))}
    </div>
  );
}
