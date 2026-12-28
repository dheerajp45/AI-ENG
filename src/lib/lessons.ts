import { existsSync, readFileSync } from "fs";
import path from "path";
import type { PageSection } from "@/components/OnThisPage";

/*
 * A full lesson is two files in src/content/lessons:
 *   <lesson id>.mdx   the lesson itself
 *   <lesson id>.json  its intro line, its sources and the date they were last checked
 * Lessons without these files keep the older link-based page.
 */
const DIR = path.join(process.cwd(), "src", "content", "lessons");
const WORDS_PER_MINUTE = 180;

export type Source = { title: string; by: string; year?: string; url: string; usedFor: string };
export type LessonInfo = { lead?: string; sections: PageSection[]; minutes: number; checked: string; sources: Source[] };

export function headingId(text: string) {
  return text
    .toLowerCase()
    .replace(/[’']/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

export function hasFullLesson(id: string) {
  return existsSync(path.join(DIR, `${id}.mdx`));
}

export function getLessonInfo(id: string): LessonInfo {
  const text = readFileSync(path.join(DIR, `${id}.mdx`), "utf8");
  const { lead, checked, sources } = JSON.parse(readFileSync(path.join(DIR, `${id}.json`), "utf8"));
  // Skip "## " lines inside fenced code blocks: they are not page headings.
  const prose = text.replace(/^(```|~~~)[\s\S]*?^\1/gm, "");
  const sections = [...prose.matchAll(/^## (.+)$/gm)].map((m) => ({ id: headingId(m[1]), label: m[1].trim() }));
  const words = text
    .replace(/^(import|export) .*$/gm, "")
    .replace(/<[^>]+>/g, " ")
    .split(/\s+/)
    .filter((w) => /[a-z0-9]/i.test(w)).length;
  return { sections, minutes: Math.max(1, Math.round(words / WORDS_PER_MINUTE)), checked, sources, lead };
}
