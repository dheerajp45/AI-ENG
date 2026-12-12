"use client";

import Link from "next/link";
import { findLessonById, type Module, type Project } from "@/lib/content";
import { topicStats, useProgress } from "@/lib/progress";

export function ProjectClient({
  module: mod,
  project,
}: {
  module: Module;
  project: Project;
}) {
  const { progress, setChecked, ready } = useProgress();
  const feeds = project.feeders.map((f) => {
    const found = findLessonById(f.id);
    let ok = false;
    if (found?.lesson.checklist) {
      const ts = topicStats(progress, found.lesson.id, found.lesson.checklist.length);
      ok = ts.done === ts.total;
    }
    return { ...f, ok };
  });
  const unlocked = feeds.every((f) => f.ok);
  const isFlagship = project.kind === "flagship";

  return (
    <>
      <nav className="crumb">
        <Link href="/">Home</Link>
        <span className="sep">/</span>
        <Link href={`/modules/${mod.slug}`}>{mod.title}</Link>
        <span className="sep">/</span>
        <span>{isFlagship ? "Flagship" : "Project"}</span>
      </nav>

      <section className="checkpoint">
        <div className="cp-head">
          <p className="faint" style={{ margin: 0 }}>
            {isFlagship ? "Flagship capstone" : "Checkpoint project"} · {project.tier}
          </p>
          <h1 style={{ fontSize: "clamp(1.4rem, 3vw, 1.9rem)", marginTop: "0.35rem" }}>
            {project.title}
          </h1>
        </div>
        <div className="cp-body">
          <div className="unlock">
            <span className="ulbl">Build this after:</span>
            {feeds.map((f) => (
              <span key={f.id} className={`feeds${f.ok ? " ok" : ""}`}>
                {f.label}
              </span>
            ))}
            <span className={`ustate ${unlocked ? "unlocked" : "locked"}`}>
              {ready ? (unlocked ? "Ready to build" : "Finish the feeder topics first") : "…"}
            </span>
          </div>
          <p dangerouslySetInnerHTML={{ __html: project.idea }} />
          <dl className="kv">
            <dt>Real-life use case</dt>
            <dd dangerouslySetInnerHTML={{ __html: project.useCase }} />
            <dt>Uses topics</dt>
            <dd>{project.uses}</dd>
            <dt>Tech to use</dt>
            <dd>
              <span className="taglist">
                {project.tech.map((t) => (
                  <span className="tg" key={t}>
                    {t}
                  </span>
                ))}
              </span>
            </dd>
          </dl>
          {project.features?.length > 0 && (
            <>
              <h4>Key deliverables</h4>
              <ul className="feature-list">
                {project.features.map((f) => (
                  <li key={f}>{f}</li>
                ))}
              </ul>
            </>
          )}

          {isFlagship &&
            (project.sections || []).map((sec) => (
              <details key={sec.id} className="flag-sec" open>
                <summary>{sec.title}</summary>
                {sec.intro && (
                  <p className="section-note" dangerouslySetInnerHTML={{ __html: sec.intro }} />
                )}
                {sec.body && <div className="prose" dangerouslySetInnerHTML={{ __html: sec.body }} />}
                <ul className="check flag-check">
                  {(sec.checklist || []).map((item, i) => {
                    const id = `${project.id}::${sec.id}::${i}`;
                    const checked = !!progress[id];
                    return (
                      <li key={id} className={checked ? "done" : undefined}>
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={(e) => setChecked(id, e.target.checked)}
                          data-id={id}
                        />
                        <span>{item}</span>
                      </li>
                    );
                  })}
                </ul>
              </details>
            ))}

          <h4 style={{ marginTop: "1.5rem" }}>Fill this in with your real numbers</h4>
          <div className="table-scroll">
            <table className="beforeafter">
              <thead>
                <tr>
                  <th>Metric</th>
                  <th>Before</th>
                  <th>After</th>
                  <th>Change</th>
                </tr>
              </thead>
              <tbody>
                {project.metrics.map((m) => (
                  <tr key={m}>
                    <td>{m}</td>
                    <td />
                    <td />
                    <td />
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="callout" style={{ marginTop: "1.25rem" }}>
            <b>Portfolio bar:</b> {project.bar}
          </div>
        </div>
      </section>

      <div className="pager">
        <Link className="btn" href={`/modules/${mod.slug}`}>
          Back to module
        </Link>
      </div>
    </>
  );
}
