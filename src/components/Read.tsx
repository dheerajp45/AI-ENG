import { Crumb } from "@/components/Crumb";
import { MarkRead } from "@/components/MarkRead";
import { Pager } from "@/components/Pager";
import type { Lesson, Module } from "@/lib/content";
import { getReadHtml } from "@/lib/reads";

export function Read({ module: mod, lesson, index }: { module: Module; lesson: Lesson; index: number }) {
  return (
    <main id="main" className="column">
      <MarkRead id={lesson.id} />
      <Crumb trail={[{ href: "/", label: "Modules" }, { href: `/modules/${mod.slug}`, label: mod.title }]} here={`Read ${index + 1} of ${mod.lessons.length}`} />
      <h1>{lesson.title}</h1>
      <p className="lead">{lesson.summary}</p>
      <article className="prose" dangerouslySetInnerHTML={{ __html: getReadHtml(lesson.id) }} />
      <Pager href={`/modules/${mod.slug}/${lesson.slug}`} module={mod.title} />
    </main>
  );
}
