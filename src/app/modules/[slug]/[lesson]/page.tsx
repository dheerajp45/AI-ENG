import { notFound } from "next/navigation";
import { ReadClient, TopicClient } from "@/components/TopicClient";
import { getLesson, modules } from "@/lib/content";
import { getReadHtml } from "@/lib/reads";

export function generateStaticParams() {
  const params: { slug: string; lesson: string }[] = [];
  for (const m of modules) {
    for (const l of m.lessons) {
      params.push({ slug: m.slug, lesson: l.slug });
    }
  }
  return params;
}

export default async function LessonPage({
  params,
}: {
  params: Promise<{ slug: string; lesson: string }>;
}) {
  const { slug, lesson: lessonSlug } = await params;
  const found = getLesson(slug, lessonSlug);
  if (!found) notFound();

  const { module: mod, lesson, prev, next, index } = found;

  if (lesson.type === "read") {
    const html = getReadHtml(lesson.id);
    return (
      <main className="page">
        <ReadClient
          module={mod}
          lesson={lesson}
          prev={prev}
          next={next}
          index={index}
          html={html}
        />
      </main>
    );
  }

  const project = mod.projects?.[0] || null;

  return (
    <main className="page">
      <TopicClient
        module={mod}
        lesson={lesson}
        prev={prev}
        next={next}
        index={index}
        project={project}
      />
    </main>
  );
}
