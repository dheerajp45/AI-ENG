import type { ProgressState } from "@/lib/progress";

export type OutlineLesson = { id: string; slug: string; title: string; ticks: number };
export type OutlineProject = {
  id: string;
  navLabel: string;
  name: string;
  feeders: string[];
  sections: { id: string; ticks: number }[];
};
export type OutlineModule = {
  slug: string;
  num: string;
  title: string;
  summary: string;
  kind: "orientation" | "skill";
  lessons: OutlineLesson[];
  projects: OutlineProject[];
};
export type Outline = OutlineModule[];
export type Count = { done: number; total: number };

export const lessonHref = (m: { slug: string }, l: { slug: string }) => `/modules/${m.slug}/${l.slug}`;

const add = (a: Count, b: Count): Count => ({ done: a.done + b.done, total: a.total + b.total });
const ZERO: Count = { done: 0, total: 0 };

/** Saved ticks use the key "lessonId::index", so checklist order must never change. */
export function tickCount(state: ProgressState, id: string, ticks: number): Count {
  let done = 0;
  for (let i = 0; i < ticks; i++) if (state.progress[`${id}::${i}`]) done++;
  return { done, total: ticks };
}

export function projectCount(state: ProgressState, p: OutlineProject): Count {
  return p.sections.map((s) => tickCount(state, `${p.id}::${s.id}`, s.ticks)).reduce(add, ZERO);
}

/** Orientation counts pages opened. Every other module counts ticks. */
export function moduleCount(state: ProgressState, m: OutlineModule): Count {
  if (m.kind === "orientation") {
    return { done: m.lessons.filter((l) => state.reads[l.id]).length, total: m.lessons.length };
  }
  return m.lessons.map((l) => tickCount(state, l.id, l.ticks)).reduce(add, ZERO);
}

export function courseCount(state: ProgressState, outline: Outline): Count {
  return outline
    .filter((m) => m.kind === "skill")
    .flatMap((m) => [moduleCount(state, m), ...m.projects.map((p) => projectCount(state, p))])
    .reduce(add, ZERO);
}

export type Status = "todo" | "doing" | "done";

export function statusOf({ done, total }: Count): Status {
  if (!done) return "todo";
  return done >= total ? "done" : "doing";
}

export function lessonStatus(state: ProgressState, l: OutlineLesson): Status {
  if (!l.ticks) return state.reads[l.id] ? "done" : "todo";
  return statusOf(tickCount(state, l.id, l.ticks));
}

/** The first unfinished lesson, in course order. Orientation is skipped once ticking has begun. */
export function nextLesson(state: ProgressState, outline: Outline) {
  const started = courseCount(state, outline).done > 0;
  for (const m of outline) {
    if (m.kind === "orientation" && started) continue;
    for (const l of m.lessons) {
      if (lessonStatus(state, l) !== "done") return { module: m, lesson: l };
    }
  }
  return null;
}
