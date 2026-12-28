import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ProjectBrief } from "@/components/ProjectBrief";
import { getProject, modules, projectName } from "@/lib/content";

type Props = { params: Promise<{ id: string }> };

export function generateStaticParams() {
  return modules.flatMap((m) => (m.projects ?? []).map((p) => ({ id: p.id })));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const found = getProject((await params).id);
  return found ? { title: projectName(found.project.title) } : {};
}

export default async function ProjectPage({ params }: Props) {
  const found = getProject((await params).id);
  if (!found) notFound();
  return <ProjectBrief {...found} />;
}
