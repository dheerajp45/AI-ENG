import type { MetadataRoute } from "next";
import { modules } from "@/lib/content";
import { SITE_URL } from "@/lib/site";

// Built from the course content, so new modules, lessons and projects appear by themselves.
export default function sitemap(): MetadataRoute.Sitemap {
  const url = (path: string) => `${SITE_URL}${path}`;
  return [
    { url: url("/"), changeFrequency: "weekly", priority: 1 },
    { url: url("/glossary"), changeFrequency: "monthly", priority: 0.5 },
    ...modules.flatMap((m) => [
      { url: url(`/modules/${m.slug}`), changeFrequency: "weekly" as const, priority: 0.8 },
      ...m.lessons.map((l) => ({ url: url(`/modules/${m.slug}/${l.slug}`), changeFrequency: "monthly" as const, priority: 0.7 })),
      ...(m.projects ?? []).map((p) => ({ url: url(`/projects/${p.id}`), changeFrequency: "monthly" as const, priority: 0.6 })),
    ]),
  ];
}
