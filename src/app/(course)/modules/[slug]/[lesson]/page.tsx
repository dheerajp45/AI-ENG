import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Read } from "@/components/Read";
import { Topic } from "@/components/Topic";
import { getLesson, modules } from "@/lib/content";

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

  return found.lesson.type === "read" ? <Read {...found} /> : <Topic {...found} />;
}
