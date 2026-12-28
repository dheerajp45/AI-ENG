export type SearchEntry = {
  kind: "lesson" | "project" | "term";
  title: string;
  href: string;
  where: string;
  text: string;
  tags: string[];
  /** Checklist items and other lines worth finding. */
  items: string[];
};

export type SearchHit = SearchEntry & { snippet: string };

/** The anchor of a glossary term, used by both the glossary page and search. */
export function termId(term: string) {
  return term.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

/** A word matches at the start of a word, so "rag" finds RAG but not "storage". */
function has(text: string, word: string) {
  const t = text.toLowerCase();
  for (let i = t.indexOf(word); i !== -1; i = t.indexOf(word, i + 1)) {
    if (i === 0 || !/[a-z0-9]/.test(t[i - 1])) return true;
  }
  return false;
}

export function wordsOf(query: string) {
  return query.toLowerCase().split(/\s+/).filter(Boolean);
}

function wordScore(e: SearchEntry, word: string): number {
  if (has(e.title, word)) return 10;
  if (e.tags.some((t) => has(t, word))) return 6;
  if (has(e.text, word)) return 3;
  return e.items.some((i) => has(i, word)) ? 2 : 0;
}

/** Every word must match somewhere. Titles count most, then tags, then the text. */
export function search(entries: SearchEntry[], query: string): SearchHit[] {
  const words = wordsOf(query);
  if (!words.length) return [];
  const phrase = words.join(" ");
  const scored: { hit: SearchHit; score: number }[] = [];
  for (const e of entries) {
    const scores = words.map((w) => wordScore(e, w));
    if (scores.includes(0)) continue;
    let score = scores.reduce((a, b) => a + b, 0);
    // The words side by side beat the same words scattered around the page.
    if (has(e.title, phrase)) score += e.title.toLowerCase().startsWith(phrase) ? 12 : 6;
    else if (words.length > 1 && [e.text, ...e.tags, ...e.items].some((t) => has(t, phrase))) score += 12;
    // Show the checklist line that matched when the title and summary do not explain the hit.
    const explained = words.every((w) => has(e.title, w) || has(e.text, w));
    const line = explained
      ? undefined
      : (e.items.find((i) => has(i, phrase)) ?? e.items.find((i) => words.some((w) => has(i, w))));
    scored.push({ hit: { ...e, snippet: line ?? e.text }, score });
  }
  return scored.sort((a, b) => b.score - a.score).map((s) => s.hit);
}

/** Splits text so the matched words can be marked. */
export function highlight(text: string, words: string[]) {
  if (!words.length) return [{ text, match: false }];
  const safe = words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const parts = text.split(new RegExp(`(?<![a-z0-9])(${safe.join("|")})`, "gi"));
  return parts.filter(Boolean).map((part) => ({ text: part, match: words.includes(part.toLowerCase()) }));
}
