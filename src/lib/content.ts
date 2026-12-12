import modulesData from "@/content/modules.json";
import glossaryData from "@/content/glossary.json";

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

export function findLessonById(id: string) {
  for (const mod of modules) {
    for (const lesson of mod.lessons) {
      if (lesson.id === id) return { module: mod, lesson };
    }
  }
  return null;
}
