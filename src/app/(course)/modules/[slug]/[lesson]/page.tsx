import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Read } from "@/components/Read";
import { Topic } from "@/components/Topic";
import { FullLesson } from "@/components/lesson/FullLesson";
import { getLesson, modules } from "@/lib/content";
import { getLessonInfo, hasFullLesson } from "@/lib/lessons";

type Props = { params: Promise<{ slug: string; lesson: string }> };

export function generateStaticParams() {
  return modules.flatMap((m) => m.lessons.map((l) => ({ slug: m.slug, lesson: l.slug })));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug, lesson } = await params;
  const found = getLesson(slug, lesson);
  return found ? { title: found.lesson.title, description: found.lesson.summary } : {};
}

export default async function LessonPage({ params }: Props) {
  const { slug, lesson } = await params;
  const found = getLesson(slug, lesson);
  if (!found) notFound();

  const { lesson: item } = found;
  if (item.type === "read") return <Read {...found} />;
  if (!hasFullLesson(item.id)) return <Topic {...found} />;

  const { default: Body } = await import(`@/content/lessons/${item.id}.mdx`);
  return <FullLesson {...found} info={getLessonInfo(item.id)} Body={Body} />;
}
