import { notFound } from "next/navigation";
import { ModuleClient } from "@/components/ModuleClient";
import { getModule, modules } from "@/lib/content";

export function generateStaticParams() {
  return modules.map((m) => ({ slug: m.slug }));
}

export default async function ModulePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const mod = getModule(slug);
  if (!mod) notFound();

  return (
    <main className="page">
      <ModuleClient mod={mod} />
    </main>
  );
}
