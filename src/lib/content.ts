/* Holds the whole curriculum. Import values from here in server components only;
   client components get the small outline from "@/lib/outline" instead. */
import modulesData from "@/content/modules.json";
import glossaryData from "@/content/glossary.json";
import type { Outline } from "@/lib/outline";

export type Video = {
  title: string;
  channel: string;
  url?: string;
  level?: string;
  note?: string;
};

export type Read = {
  title: string;
  site: string;
  url?: string;
  why: string;
};

export type Feeder = { id: string; label: string };

export type FlagSection = {
  id: string;
  title: string;
  intro?: string;
  body?: string;
  checklist: string[];
};

export type FlagIdea = {
  name: string;
  problem: string;
  hard: string;
  topics: string;
  metrics: string;
  baseline: string;
  uniqueness: string;
  stack: string;
};

export type Project = {
  id: string;
  tier: string;
  navLabel: string;
  title: string;
  kind?: string;
  feeders: Feeder[];
  idea: string;
  useCase: string;
  uses: string;
  tech: string[];
  features: string[];
  metrics: string[];
  bar: string;
  sections?: FlagSection[];
  ideas?: FlagIdea[];
};

export type Lesson = {
  id: string;
  slug: string;
  title: string;
  summary: string;
  order: number;
  type: "read" | "topic";
  tags?: string[];
  what?: string;
  where?: string;
  prereq?: string;
  /** Where the lesson sits in the path, in words. `order` is only its number. */
  place?: string;
  checklist?: string[];
  videos?: Video[];
  searches?: string[];
  reads?: Read[];
  mastery?: string[];
  exercise?: string;
};

export type Module = {
  id: string;
  slug: string;
  num: string;
  title: string;
  summary: string;
  kind: "orientation" | "skill";
  navLabel?: string;
  lessons: Lesson[];
  projects?: Project[];
};

export type GlossaryTerm = {
  term: string;
  def: string;
  example?: string;
};

export const modules = modulesData as Module[];
export const glossary = glossaryData as GlossaryTerm[];

export function getModule(slug: string): Module | undefined {
  return modules.find((m) => m.slug === slug);
}

export function getLesson(moduleSlug: string, lessonSlug: string) {
  const mod = getModule(moduleSlug);
  if (!mod) return null;
  const lesson = mod.lessons.find((l) => l.slug === lessonSlug || l.id === lessonSlug);
  if (!lesson) return null;
  const idx = mod.lessons.findIndex((l) => l.id === lesson.id);
  return {
    module: mod,
    lesson,
    prev: mod.lessons[idx - 1] || null,
    next: mod.lessons[idx + 1] || null,
    index: idx,
  };
}

export function getProject(id: string) {
  for (const mod of modules) {
    for (const p of mod.projects || []) {
      if (p.id === id) return { module: mod, project: p };
    }
  }
  return null;
}

/** The small version of the course that the browser needs for navigation and progress. */
export function getOutline(): Outline {
  return modules.map((m) => ({
    slug: m.slug,
    num: m.num,
    title: m.title,
    summary: m.summary,
    kind: m.kind,
    lessons: m.lessons.map((l) => ({
      id: l.id,
      slug: l.slug,
      title: l.title,
      ticks: l.checklist?.length ?? 0,
    })),
    projects: (m.projects ?? []).map((p) => ({
      id: p.id,
      navLabel: p.navLabel,
      name: projectName(p.title),
      feeders: p.feeders.map((f) => f.id),
      sections: (p.sections ?? []).map((s) => ({ id: s.id, ticks: s.checklist.length })),
    })),
  }));
}

/** "Checkpoint C — A grounded assistant" → "A grounded assistant" */
export function projectName(title: string) {
  const name = title.replace(/^[^—]+—\s*/, "");
  return name.charAt(0).toUpperCase() + name.slice(1);
}

/** Every lesson id mapped to its title and address. */
export function lessonLinks() {
  const map = new Map<string, { title: string; href: string }>();
  for (const m of modules) {
    for (const l of m.lessons) map.set(l.id, { title: l.title, href: `/modules/${m.slug}/${l.slug}` });
  }
  return map;
}

export type Step = { href: string; title: string; kind: "lesson" | "project"; module: string };

/** Lessons and projects in the order a learner meets them. */
const sequence: Step[] = modules.flatMap((m) => [
  ...m.lessons.map((l): Step => ({
    href: `/modules/${m.slug}/${l.slug}`,
    title: l.title,
    kind: "lesson",
    module: m.title,
  })),
  ...(m.projects ?? []).map((p): Step => ({
    href: `/projects/${p.id}`,
    title: projectName(p.title),
    kind: "project",
    module: m.title,
  })),
]);

export function getNeighbours(href: string) {
  const i = sequence.findIndex((s) => s.href === href);
  return { prev: sequence[i - 1] ?? null, next: sequence[i + 1] ?? null };
}
