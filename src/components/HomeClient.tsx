"use client";

import Link from "next/link";
import { modules, type Module } from "@/lib/content";
import { flagshipStats, moduleStats, useProgress } from "@/lib/progress";

function moduleMeta(m: Module, progress: Record<string, boolean>, reads: Record<string, number>) {
  if (m.kind === "orientation") {
    const done = m.lessons.filter((l) => reads[l.id]).length;
    const total = m.lessons.length;
    const label =
      done === 0 ? "Not started" : done === total ? "Done" : `${done} / ${total} read`;
    return {
      href: `/modules/${m.slug}`,
      count: `${total} reads`,
      label: done === total ? <b>Done</b> : label,
      extra: "Start here",
    };
  }
  const s = moduleStats(progress, m.lessons);
  const project = m.projects?.[0];
  const label =
    s.total === 0
      ? "—"
      : s.done === 0
        ? "Not started"
        : s.done === s.total
          ? "Done"
          : `${s.done} / ${s.total}`;
  return {
    href: `/modules/${m.slug}`,
    count: `${m.lessons.length} lessons${project ? ` · ${project.navLabel}` : ""}`,
    label: s.done === s.total && s.total > 0 ? <b>Done</b> : label,
    extra: project ? project.navLabel : "No project",
  };
}

export function HomeClient() {
  const { progress, reads, reset, ready } = useProgress();

  let allDone = 0;
  let allTotal = 0;
  for (const m of modules) {
    if (m.kind !== "skill") continue;
    const s = moduleStats(progress, m.lessons);
    allDone += s.done;
    allTotal += s.total;
    for (const p of m.projects || []) {
      const fs = flagshipStats(progress, p);
      allDone += fs.done;
      allTotal += fs.total;
    }
  }
  const pct = allTotal ? Math.round((allDone / allTotal) * 100) : 0;

  const firstUnread = modules[0]?.lessons.find((l) => !reads[l.id]);

  return (
    <>
      <div className="home-intro">
        <h1>Become a production AI engineer</h1>
        <p className="lead">
          This site is a fixed path from zero to shipping AI features. It is not one long page.
          First you learn what the job is. Then you open modules in order. Each module is a short
          list of lessons. Most modules end with a project that uses what you just learned.
        </p>
      </div>

      <section className="how" aria-labelledby="how-title">
        <h2 id="how-title">How this site works</h2>
        <ol>
          <li>
            <span className="n">1</span>
            <div>
              <strong>Read the first module</strong>
              <span>General information about AI engineering. No coding.</span>
            </div>
          </li>
          <li>
            <span className="n">2</span>
            <div>
              <strong>Open one module at a time</strong>
              <span>You only see that module’s lessons — not the whole course.</span>
            </div>
          </li>
          <li>
            <span className="n">3</span>
            <div>
              <strong>Finish lessons, then build the project</strong>
              <span>Tick what you can do. When a project unlocks, stop reading and ship it.</span>
            </div>
          </li>
        </ol>
        {firstUnread && (
          <p style={{ marginTop: "1.25rem" }}>
            <Link className="btn btn-solid" href={`/modules/orientation/${firstUnread.slug}`}>
              Start with “{firstUnread.title}”
            </Link>
          </p>
        )}
      </section>

      <div className="progress-box">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <strong>Progress</strong>
          <button className="btn" type="button" onClick={reset}>
            Reset
          </button>
        </div>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: ready ? `${pct}%` : "0%" }} />
        </div>
        <div className="progress-meta">
          <span>
            {ready ? allDone : "—"} of {allTotal} checklist items
          </span>
          <span>{ready ? `${pct}%` : ""}</span>
        </div>
      </div>

      <section className="module-index" aria-labelledby="modules-title">
        <h2 id="modules-title">Modules</h2>
        <p className="faint" style={{ marginBottom: "0.75rem" }}>
          Do these in order. Open a module to see what is inside.
        </p>
        {modules.map((m) => {
          const meta = moduleMeta(m, progress, reads);
          return (
            <Link key={m.id} className="mod-row" href={meta.href}>
              <span className="n">{m.num}</span>
              <span>
                <span className="t">{m.title}</span>
                <span className="s">{m.summary}</span>
                <span className="s" style={{ marginTop: "0.35rem" }}>
                  {meta.count}
                </span>
              </span>
              <span className="meta">{ready ? meta.label : "…"}</span>
            </Link>
          );
        })}
      </section>

      <p className="faint" style={{ marginTop: "2.5rem" }}>
        Words and metrics live in the <Link href="/glossary">glossary</Link>. Your ticks stay in
        this browser.
      </p>
    </>
  );
}
