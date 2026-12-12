import { GlossaryClient } from "@/components/GlossaryClient";
import { glossary } from "@/lib/content";

export default function GlossaryPage() {
  return (
    <main className="page wide">
      <GlossaryClient terms={glossary} />
    </main>
  );
}
