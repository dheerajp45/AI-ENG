"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { Lesson, Module, Project } from "@/lib/content";
import { topicStats, useProgress } from "@/lib/progress";

function CopyButton({ text }: { text: string }) {
  const [ok, setOk] = useState(false);
  return (
    <button
      className={`copy-btn${ok ? " ok" : ""}`}
      type="button"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
        } catch {
          const ta = document.createElement("textarea");
          ta.value = text;
          document.body.appendChild(ta);
          ta.select();
          try {
            document.execCommand("copy");
          } catch {
            /* ignore */
          }
          document.body.removeChild(ta);
        }
        setOk(true);
        setTimeout(() => setOk(false), 1200);
      }}
    >
      {ok ? "Copied" : "Copy"}
    </button>
  );
}

export function TopicClient({
  module: mod,
  lesson,
  prev,
  next,
  index,
  project,
}: {
  module: Module;
  lesson: Lesson;
  prev: Lesson | null;
  next: Lesson | null;
  index: number;
  project: Project | null;
}) {
  const { progress, setChecked, ready } = useProgress();
  const checklist = lesson.checklist || [];
  const ts = topicStats(progress, lesson.id, checklist.length);

  let nextHref = `/modules/${mod.slug}`;
  let nextLabel = "Back to module";
  if (next) {
    nextHref = `/modules/${mod.slug}/${next.slug}`;
    nextLabel = "Next lesson";
  } else if (project) {
    nextHref = `/projects/${project.id}`;
    nextLabel = "Open the project";
  }

  return (
    <>
      <nav className="crumb">
        <Link href="/">Home</Link>
        <span className="sep">/</span>
        <Link href={`/modules/${mod.slug}`}>{mod.title}</Link>
        <span className="sep">/</span>
        <span>{lesson.title}</span>
      </nav>

      <p className="faint" style={{ marginBottom: "0.5rem" }}>
        Lesson {index + 1} of {mod.lessons.length}
      </p>
      <h1>{lesson.title}</h1>
      <p className="lead">{lesson.summary}</p>
      <p className="faint" data-livecount>
        {ready ? `${ts.done} / ${ts.total} done in this lesson` : "…"}
      </p>

      {lesson.what && (
        <div className="block">
          <h4>What it is and why it matters</h4>
          <p className="why" dangerouslySetInnerHTML={{ __html: lesson.what }} />
          {lesson.where && (
            <div className="where">
              <b>Where it shows up in real products:</b>{" "}
              <span dangerouslySetInnerHTML={{ __html: lesson.where }} />
            </div>
          )}
        </div>
      )}

      {(lesson.prereq || lesson.order) && (
        <div className="block">
          <p className="prereq">
            {lesson.prereq && (
              <>
                <b>Prerequisites:</b> {lesson.prereq}
              </>
            )}
            {lesson.prereq && lesson.order ? " · " : null}
            {lesson.order && (
              <>
                <b>Where it sits:</b> {lesson.order}
              </>
            )}
          </p>
        </div>
      )}

      {checklist.length > 0 && (
        <div className="block">
          <h4>Tick these as you learn them</h4>
          <ul className="check">
            {checklist.map((item, i) => {
              const id = `${lesson.id}::${i}`;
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
        </div>
      )}

      {(lesson.videos || []).length > 0 && (
        <div className="block">
          <h4>Watch</h4>
          <ul className="res-list">
            {lesson.videos!.map((v) => (
              <li key={v.title + v.channel}>
                <span className="r-title">
                  {v.url ? (
                    <a href={v.url} target="_blank" rel="noopener noreferrer">
                      {v.title}
                    </a>
                  ) : (
                    v.title
                  )}
                  {v.level === "beginner" && <span className="lvl">best for beginners</span>}
                  {v.level === "deep" && <span className="lvl">goes deeper</span>}
                </span>
                <span className="r-src">{v.channel}</span>
                {v.note && <span className="r-why">{v.note}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {(lesson.searches || []).length > 0 && (
        <div className="block">
          <h4>Search YouTube for</h4>
          <ul className="searches">
            {lesson.searches!.map((q) => (
              <li key={q}>
                <span className="q">{q}</span>
                <CopyButton text={q} />
              </li>
            ))}
          </ul>
        </div>
      )}

      {(lesson.reads || []).length > 0 && (
        <div className="block">
          <h4>Read</h4>
          <ul className="res-list">
            {lesson.reads!.map((r) => (
              <li key={r.title}>
                <span className="r-title">
                  {r.url ? (
                    <a href={r.url} target="_blank" rel="noopener noreferrer">
                      {r.title}
                    </a>
                  ) : (
                    r.title
                  )}
                </span>
                <span className="r-src">{r.site}</span>
                <span className="r-why">{r.why}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {(lesson.mastery || []).length > 0 && (
        <div className="block">
          <h4>How to know you have learned it</h4>
          <ul className="mastery">
            {lesson.mastery!.map((m) => (
              <li key={m}>{m}</li>
            ))}
          </ul>
        </div>
      )}

      {lesson.exercise && (
        <div className="exercise">
          <h4>Hands-on exercise</h4>
          <p dangerouslySetInnerHTML={{ __html: lesson.exercise }} />
        </div>
      )}

      <div className="pager">
        {prev ? (
          <Link className="btn" href={`/modules/${mod.slug}/${prev.slug}`}>
            Previous lesson
          </Link>
        ) : (
          <Link className="btn" href={`/modules/${mod.slug}`}>
            Back to module
          </Link>
        )}
        <Link className="btn btn-solid" href={nextHref}>
          {nextLabel}
        </Link>
      </div>
    </>
  );
}

export function ReadClient({
  module: mod,
  lesson,
  prev,
  next,
  index,
  html,
}: {
  module: Module;
  lesson: Lesson;
  prev: Lesson | null;
  next: Lesson | null;
  index: number;
  html: string;
}) {
  const { markRead } = useProgress();
  useEffect(() => {
    markRead(lesson.id);
  }, [lesson.id, markRead]);

  const nextHref = next
    ? `/modules/${mod.slug}/${next.slug}`
    : modulesNext(mod);
  const nextLabel = next ? "Next read" : "Start module 1";

  return (
    <>
      <nav className="crumb">
        <Link href="/">Home</Link>
        <span className="sep">/</span>
        <Link href={`/modules/${mod.slug}`}>{mod.title}</Link>
        <span className="sep">/</span>
        <span>{lesson.title}</span>
      </nav>

      <p className="faint" style={{ marginBottom: "0.5rem" }}>
        Read {index + 1} of {mod.lessons.length}
      </p>

      <article className="prose" dangerouslySetInnerHTML={{ __html: html }} />

      <div className="pager">
        {prev ? (
          <Link className="btn" href={`/modules/${mod.slug}/${prev.slug}`}>
            Previous read
          </Link>
        ) : (
          <Link className="btn" href="/">
            Back home
          </Link>
        )}
        <Link className="btn btn-solid" href={nextHref}>
          {nextLabel}
        </Link>
      </div>
    </>
  );
}

function modulesNext(mod: Module) {
  // after orientation → foundations
  if (mod.slug === "orientation") return "/modules/foundations";
  return `/modules/${mod.slug}`;
}
