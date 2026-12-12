import { readFileSync } from "fs";
import path from "path";

export function getReadHtml(id: string): string {
  const file = path.join(process.cwd(), "src", "content", "reads", `${id}.html`);
  return readFileSync(file, "utf8");
}
