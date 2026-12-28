"use client";

import Link from "next/link";
import { useOutline } from "@/components/CourseContext";
import { Icon } from "@/components/Icon";
import { StatusMark } from "@/components/StatusMark";
import { lessonHref, lessonStatus, tickCount, type OutlineProject } from "@/lib/outline";
import { useProgress } from "@/lib/progress";

export function ModuleLessons({ slug, summaries }: { slug: string; summaries: Record<string, string> }) {
  const m = useOutline().find((x) => x.slug === slug);
  const state = useProgress();
  if (!m) return null;
  const next = m.lessons.find((l) => lessonStatus(state, l) !== "done");

  return (
    <ol className="lesson-index">
      {m.lessons.map((l, i) => {
        const status = lessonStatus(state, l);
        const count = tickCount(state, l.id, l.ticks);
        return (
          <li key={l.id}>
            <Link href={lessonHref(m, l)} data-current={next?.id === l.id}>
              <span className="num">{i + 1}</span>
              <span className="module-text">
                <strong>{l.title}</strong>
                <span>{summaries[l.id]}</span>
              </span>
              <span className="module-state">
                {status === "doing" && (
                  <span aria-hidden="true">
                    {count.done}/{count.total}
                  </span>
                )}
                <StatusMark status={status} />
              </span>
            </Link>
          </li>
        );
      })}
    </ol>
  );
}

function useFeeders(project: OutlineProject) {
  const outline = useOutline();
  const state = useProgress();
  return project.feeders.flatMap((id) => {
    for (const m of outline) {
      const lesson = m.lessons.find((l) => l.id === id);
      if (lesson) return [{ lesson, href: lessonHref(m, lesson), status: lessonStatus(state, lesson) }];
    }
    return [];
  });
}

export function ModuleProjects({ slug }: { slug: string }) {
  const m = useOutline().find((x) => x.slug === slug);
  if (!m?.projects.length) return null;
  return (
    <section aria-labelledby="project-title">
      <h2 id="project-title">Then build this</h2>
      {m.projects.map((p) => (
        <ProjectLink key={p.id} project={p} />
      ))}
    </section>
  );
}

function ProjectLink({ project }: { project: OutlineProject }) {
  const feeders = useFeeders(project);
  const done = feeders.filter((f) => f.status === "done").length;
  return (
    <Link className="project-link" href={`/projects/${project.id}`}>
      <Icon name="build" />
      <span className="module-text">
        <strong>{project.name}</strong>
        <span>
          {done === feeders.length
            ? "Unlocked. You have finished every lesson it uses."
            : `Unlocks when you finish the ${feeders.length} lessons it uses. ${done} done so far. You can read the brief now.`}
        </span>
      </span>
      <Icon name="arrow" />
    </Link>
  );
}

/** What to finish before a project, with each lesson one click away. */
export function ProjectFeeders({ id }: { id: string }) {
  const project = useOutline()
    .flatMap((m) => m.projects)
    .find((p) => p.id === id);
  return project ? <FeederList project={project} /> : null;
}

function FeederList({ project }: { project: OutlineProject }) {
  const feeders = useFeeders(project);
  const done = feeders.filter((f) => f.status === "done").length;
  return (
    <>
      <p>
        {done === feeders.length
          ? "Ready to build. You have finished every lesson this project uses."
          : `${done} of ${feeders.length} lessons finished. Do the rest first, then come back and build.`}
      </p>
      <ul className="feeders">
        {feeders.map((f) => (
          <li key={f.lesson.id}>
            <Link href={f.href}>
              <StatusMark status={f.status} />
              <span>{f.lesson.title}</span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
