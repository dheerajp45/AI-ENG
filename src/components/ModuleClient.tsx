"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { findLessonById, type Module } from "@/lib/content";
import { moduleStats, topicStats, useProgress } from "@/lib/progress";

export function ModuleClient({ mod }: { mod: Module }) {
  const { progress, reads, ready } = useProgress();
  const isOrientation = mod.kind === "orientation";
  const s = isOrientation
    ? {
        done: mod.lessons.filter((l) => reads[l.id]).length,
        total: mod.lessons.length,
      }
    : moduleStats(progress, mod.lessons);
  const pct = s.total ? Math.round((s.done / s.total) * 100) : 0;

  return (
    <>
      <nav className="crumb">
        <Link href="/">Home</Link>
        <span className="sep">/</span>
        <span>{mod.title}</span>
      </nav>

      <p className="faint" style={{ marginBottom: "0.5rem" }}>
        {isOrientation
          ? "Module 0 · orientation"
          : `Module ${mod.num} of 8`}
      </p>
      <h1>{mod.title}</h1>
      <p className="lead">{mod.summary}</p>

      <div className="progress-box" style={{ marginTop: "1rem" }}>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: ready ? `${pct}%` : "0%" }} />
        </div>
        <div className="progress-meta">
          <span>
            {ready ? s.done : "—"} / {s.total} {isOrientation ? "reads opened" : "checklist items"}
          </span>
        </div>
      </div>

      <div className="section-head">
        <h2>{isOrientation ? "Read these" : "Do these in order"}</h2>
        <p>
          {isOrientation
            ? "Open one. Read it. Come back for the next."
            : "Open one lesson. Tick what you can actually do. Come back here for the next one."}
        </p>
      </div>

      <div className="list">
        {mod.lessons.map((l, i) => {
          let right: ReactNode = "Open";
          if (isOrientation) {
            right = reads[l.id] ? <b>Read</b> : "Read";
          } else if (l.checklist) {
            const ts = topicStats(progress, l.id, l.checklist.length);
            right =
              ts.done === 0
                ? "Not started"
                : ts.done === ts.total
                  ? <b>Done</b>
                  : `${ts.done} / ${ts.total}`;
          }
          return (
            <Link
              key={l.id}
              className="rowlink"
              href={`/modules/${mod.slug}/${l.slug}`}
            >
              <span className="n">{i + 1}</span>
              <span>
                <span className="t">{l.title}</span>
                <span className="s">{l.summary}</span>
              </span>
              <span className="r">{ready ? right : "…"}</span>
            </Link>
          );
        })}
      </div>

      {(mod.projects || []).length > 0 && (
        <>
          <div className="section-head">
            <h2>Then build this</h2>
            <p>Finish the lessons above first. You can still open the brief while it is locked.</p>
          </div>
          <div className="list">
            {(mod.projects || []).map((cp) => {
              const unlocked = cp.feeders.every((f) => {
                const found = findLessonById(f.id);
                if (!found?.lesson.checklist) return false;
                const ts = topicStats(progress, found.lesson.id, found.lesson.checklist.length);
                return ts.done === ts.total;
              });
              return (
                <Link key={cp.id} className="rowlink" href={`/projects/${cp.id}`}>
                  <span className="n">★</span>
                  <span>
                    <span className="t">{cp.title}</span>
                    <span className="s">Project. Build this after the lessons above.</span>
                  </span>
                  <span className="r">
                    {ready ? unlocked ? <b>Ready</b> : "Locked" : "…"}
                  </span>
                </Link>
              );
            })}
          </div>
        </>
      )}

      <div className="pager">
        <Link className="btn" href="/">
          All modules
        </Link>
        {mod.lessons[0] && (
          <Link className="btn btn-solid" href={`/modules/${mod.slug}/${mod.lessons[0].slug}`}>
            Open first {isOrientation ? "read" : "lesson"}
          </Link>
        )}
      </div>
    </>
  );
}
