import { glossary, modules, projectName } from "@/lib/content";
import { getLessonInfo, hasFullLesson } from "@/lib/lessons";
import { termId, type SearchEntry } from "@/lib/search";

/* Built once, and fetched the first time someone opens search. */
export const dynamic = "force-static";

export function GET() {
  const entries: SearchEntry[] = [];
  for (const m of modules) {
    for (const l of m.lessons) {
      entries.push({
        kind: "lesson",
        title: l.title,
        href: `/modules/${m.slug}/${l.slug}`,
        where: m.title,
        text: l.summary,
        tags: l.tags ?? [],
        items: [...(hasFullLesson(l.id) ? getLessonInfo(l.id).sections.map((s) => s.label) : []), ...(l.checklist ?? [])],
      });
    }
    for (const p of m.projects ?? []) {
      entries.push({
        kind: "project",
        title: projectName(p.title),
        href: `/projects/${p.id}`,
        where: p.navLabel.split(" · ")[0],
        text: p.uses,
        tags: p.tech,
        items: [
          ...p.features,
          ...(p.sections ?? []).flatMap((s) => s.checklist),
          ...(p.ideas ?? []).map((i) => i.name),
        ],
      });
    }
  }
  for (const g of glossary) {
    entries.push({
      kind: "term",
      title: g.term,
      href: `/glossary#${termId(g.term)}`,
      where: "Glossary",
      text: g.def,
      tags: [],
      items: g.example ? [g.example] : [],
    });
  }
  return Response.json(entries);
}
