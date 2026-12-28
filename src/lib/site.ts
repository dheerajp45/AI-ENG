import type { Metadata } from "next";

/** The one place the site's address lives. Set NEXT_PUBLIC_SITE_URL to move it. */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://ai-eng-sage.vercel.app").replace(/\/+$/, "");
export const SITE_NAME = "AI Engineer Roadmap";
export const SITE_DESCRIPTION =
  "A beginner-to-production curriculum for AI engineers. Modules, lessons and projects, in order, one screen at a time.";

/** Plain text, cut at a word boundary so search results do not end mid-word. */
export function shortText(text: string, max = 155) {
  const plain = text.replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
  if (plain.length <= max) return plain;
  const cut = plain.slice(0, max - 1);
  return cut.slice(0, cut.lastIndexOf(" ")).replace(/[,;:.\-–—]+$/, "") + "…";
}

/** The site-wide social card (src/app/opengraph-image.tsx). Pages must name it,
 * because a page that sets its own openGraph replaces the inherited one. */
const OG_IMAGE = {
  url: "/opengraph-image",
  width: 1200,
  height: 630,
  alt: "AI Engineer Roadmap: an ordered path from zero to shipping AI features",
};

/** Title, description, canonical URL and social-card text for one page. */
export function pageMeta({ title, description, path }: { title?: string; description: string; path: string }): Metadata {
  const desc = shortText(description);
  const ogTitle = title ? `${title} · ${SITE_NAME}` : SITE_NAME;
  return {
    ...(title ? { title } : {}),
    description: desc,
    alternates: { canonical: path },
    openGraph: {
      type: "website",
      siteName: SITE_NAME,
      url: path,
      title: ogTitle,
      description: desc,
      locale: "en",
      images: [OG_IMAGE],
    },
    twitter: { card: "summary_large_image", title: ogTitle, description: desc, images: [OG_IMAGE] },
  };
}
