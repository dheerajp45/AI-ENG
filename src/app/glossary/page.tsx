import type { Metadata } from "next";
import { Glossary } from "@/components/Glossary";
import { glossary } from "@/lib/content";
import { pageMeta } from "@/lib/site";

export const metadata: Metadata = pageMeta({
  title: "Glossary",
  description: "Every AI engineering term and metric used in the course, with a plain definition and an example.",
  path: "/glossary",
});

export default function GlossaryPage() {
  const terms = [...glossary].sort((a, b) => a.term.localeCompare(b.term, "en"));
  return (
    <main id="main" className="page">
      <h1>Glossary</h1>
      <p className="lead">All {terms.length} terms and metrics used in the course, each with an example.</p>
      <Glossary terms={terms} />
    </main>
  );
}
