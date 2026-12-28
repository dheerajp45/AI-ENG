import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Read } from "@/components/Read";
import { Topic } from "@/components/Topic";
import { FullLesson } from "@/components/lesson/FullLesson";
import { getLesson, modules } from "@/lib/content";
import { getLessonInfo, hasFullLesson } from "@/lib/lessons";
import { JsonLd } from "@/components/JsonLd";
import { SITE_NAME, SITE_URL, pageMeta, shortText } from "@/lib/site";

type Props = { params: Promise<{ slug: string; lesson: string }> };

export function generateStaticParams() {
  return modules.flatMap((m) => m.lessons.map((l) => ({ slug: m.slug, lesson: l.slug })));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug, lesson } = await params;
  const found = getLesson(slug, lesson);
  if (!found) return {};
  const item = found.lesson;
  // A full lesson has its own one-line lead; older pages use the module list's summary.
  const description = hasFullLesson(item.id) ? getLessonInfo(item.id).lead || item.summary : item.summary;
  return pageMeta({ title: item.title, description, path: `/modules/${slug}/${lesson}` });
}

export default async function LessonPage({ params }: Props) {
  const { slug, lesson } = await params;
  const found = getLesson(slug, lesson);
  if (!found) notFound();

  const { lesson: item } = found;
  const full = item.type !== "read" && hasFullLesson(item.id);
  const info = full ? getLessonInfo(item.id) : undefined;
  const ld = (
    <JsonLd
      data={{
        "@context": "https://schema.org",
        "@type": "LearningResource",
        name: item.title,
        description: shortText(info?.lead || item.summary),
        url: `${SITE_URL}/modules/${slug}/${lesson}`,
        inLanguage: "en",
        learningResourceType: item.type === "read" ? "Reading" : "Lesson",
        isPartOf: { "@type": "Course", name: SITE_NAME, url: SITE_URL },
        ...(info?.checked ? { dateModified: info.checked } : {}),
      }}
    />
  );
  if (item.type === "read") return <>{ld}<Read {...found} /></>;
  if (!full || !info) return <>{ld}<Topic {...found} /></>;

  const { default: Body } = await import(`@/content/lessons/${item.id}.mdx`);
  return <>{ld}<FullLesson {...found} info={info} Body={Body} /></>;
}
