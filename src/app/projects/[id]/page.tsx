import { notFound } from "next/navigation";
import { ProjectClient } from "@/components/ProjectClient";
import { getProject, modules } from "@/lib/content";

export function generateStaticParams() {
  const ids: { id: string }[] = [];
  for (const m of modules) {
    for (const p of m.projects || []) ids.push({ id: p.id });
  }
  return ids;
}

export default async function ProjectPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const found = getProject(id);
  if (!found) notFound();

  return (
    <main className="page">
      <ProjectClient module={found.module} project={found.project} />
    </main>
  );
}
