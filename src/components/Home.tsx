"use client";

import Link from "next/link";
import { useOutline } from "@/components/CourseContext";
import { Icon } from "@/components/Icon";
import { ProgressBar } from "@/components/ProgressBar";
import { StatusMark } from "@/components/StatusMark";
import { courseCount, lessonHref, moduleCount, nextLesson, statusOf } from "@/lib/outline";
import { resetProgress, useProgress } from "@/lib/progress";

/** The one thing to do next. */
export function ContinueCard() {
  const outline = useOutline();
  const state = useProgress();
  const next = nextLesson(state, outline);
  const started = Object.keys(state.reads).length > 0 || Object.keys(state.progress).length > 0;

  if (!next) {
    return (
      <Link className="continue" href="/projects/cp-final">
        <span>
          <small>Every lesson is ticked</small>
          Finish your flagship project
        </span>
        <Icon name="arrow" />
      </Link>
    );
  }
  return (
    <Link className="continue" href={lessonHref(next.module, next.lesson)}>
      <span>
        <small>{started ? `Continue with module ${next.module.num}` : "Start here"}</small>
        {next.lesson.title}
      </span>
      <Icon name="arrow" />
    </Link>
  );
}

export function CourseSummary() {
  const outline = useOutline();
  const state = useProgress();
  const count = courseCount(state, outline);
  const skills = outline.filter((m) => m.kind === "skill");
  const lessons = skills.reduce((n, m) => n + m.lessons.length, 0);
  const projects = outline.reduce((n, m) => n + m.projects.length, 0);

  if (!count.done) {
    return (
      <p>
        Do these in order: {lessons} lessons and {projects} projects.
      </p>
    );
  }
  return <ProgressBar count={count} unit="ticked across the course" />;
}

export function ModuleIndex() {
  const outline = useOutline();
  const state = useProgress();
  const next = nextLesson(state, outline);
  const hasProgress = Object.keys(state.reads).length > 0 || Object.keys(state.progress).length > 0;

  return (
    <>
      <ol className="module-index">
        {outline.map((m) => {
          const count = moduleCount(state, m);
          const status = statusOf(count);
          return (
            <li key={m.slug}>
              <Link href={`/modules/${m.slug}`} data-current={next?.module.slug === m.slug}>
                <span className="num">{m.num}</span>
                <span className="module-text">
                  <strong>{m.title}</strong>
                  <span>{m.summary}</span>
                </span>
                <span className="module-inside">
                  <span>
                    {m.lessons.length} {m.kind === "orientation" ? "short reads" : "lessons"}
                  </span>
                  {m.projects.map((p) => (
                    <span key={p.id} className="module-build">
                      <Icon name="build" />
                      {p.navLabel.split(" · ")[1] ?? p.navLabel}
                    </span>
                  ))}
                </span>
                <span className="module-state">
                  <StatusMark status={status} />
                  {status === "doing" && <span aria-hidden="true">{Math.floor((count.done / count.total) * 100)}%</span>}
                </span>
              </Link>
            </li>
          );
        })}
      </ol>

      <p className="index-foot">
        Your ticks are saved in this browser only.
        {hasProgress && (
          <button
            className="link-btn"
            type="button"
            onClick={() => {
              if (confirm("Clear all your ticks and reading progress? This cannot be undone.")) resetProgress();
            }}
          >
            Reset progress
          </button>
        )}
      </p>
    </>
  );
}
