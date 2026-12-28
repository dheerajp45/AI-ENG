import { readFileSync } from "fs";
import path from "path";

/**
 * The orientation reads come from roadmap.html, where they sit on one page.
 * Here each one has its own page title, so its first heading is dropped and the
 * headings below it move up to keep the outline correct.
 */
export function getReadHtml(id: string): string {
  const file = path.join(process.cwd(), "src", "content", "reads", `${id}.html`);
  const html = readFileSync(file, "utf8")
    .replace(/^\s*<h3>[\s\S]*?<\/h3>/, "")
    .replace(/<h4 style="margin-top[^"]*">([\s\S]*?)<\/h4>/g, "<h2>$1</h2>");
  return html.replace(/<(\/?)h4/g, html.includes("<h2") ? "<$1h3" : "<$1h2");
}
