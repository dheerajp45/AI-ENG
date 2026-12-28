import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Crumb } from "@/components/Crumb";
import { ModuleProgress } from "@/components/LessonProgress";
import { ModuleLessons, ModuleProjects } from "@/components/ModuleLessons";
import { getModule, modules } from "@/lib/content";
import { pageMeta } from "@/lib/site";

type Props = { params: Promise<{ slug: string }> };

export function generateStaticParams() {
  return modules.map((m) => ({ slug: m.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const mod = getModule((await params).slug);
  return mod ? pageMeta({ title: mod.title, description: mod.summary, path: `/modules/${mod.slug}` }) : {};
}

export default async function ModulePage({ params }: Props) {
  const mod = getModule((await params).slug);
  if (!mod) notFound();
  const reading = mod.kind === "orientation";

  return (
    <main id="main" className="column">
      <Crumb trail={[{ href: "/", label: "Modules" }]} here={mod.title} />
      <h1>{mod.title}</h1>
      <p className="lead">{mod.summary}</p>
      <ModuleProgress slug={mod.slug} />

      <section aria-labelledby="lessons-title">
        <h2 id="lessons-title">{reading ? "Read these" : "Do these in order"}</h2>
        <ModuleLessons slug={mod.slug} summaries={Object.fromEntries(mod.lessons.map((l) => [l.id, l.summary]))} />
      </section>
      <ModuleProjects slug={mod.slug} />
    </main>
  );
}
