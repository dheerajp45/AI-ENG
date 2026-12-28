import { readFileSync } from "fs";
import path from "path";
import { codeToHtml, createCssVariablesTheme } from "shiki";
import { CopyCode, LangTabs } from "@/components/lesson/CodeTools";
import type { CodeLang } from "@/lib/codeLang";

const theme = createCssVariablesTheme({ name: "ink", variablePrefix: "--code-", variableDefaults: {}, fontStyle: true });
const LANGS: { lang: CodeLang; ext: string; name: string; grammar: string }[] = [
  { lang: "py", ext: ".py", name: "Python", grammar: "python" },
  { lang: "js", ext: ".mjs", name: "JavaScript", grammar: "javascript" },
];

/** The text of a file in the examples folder, or null when there is none. */
function example(name: string) {
  try {
    return readFileSync(path.join(process.cwd(), "examples", name), "utf8").replace(/\r\n/g, "\n").trimEnd();
  } catch {
    return null;
  }
}

/**
 * Shows a file from the examples folder, so readers see exactly the code that was tested.
 * <Code file="foundations/count-tokens" /> loads count-tokens.py and count-tokens.mjs, plus the
 * saved output in count-tokens.txt when there is one.
 */
export async function Code({ file, needsKey, note }: { file: string; needsKey?: boolean; note?: string }) {
  const found = LANGS.flatMap((l) => {
    const code = example(file + l.ext);
    return code ? [{ ...l, code }] : [];
  });
  if (!found.length) throw new Error(`<Code>: no example file at examples/${file}`);
  const id = `code-${file.replace(/[^a-z0-9]+/gi, "-")}`;
  const panes = await Promise.all(
    found.map(async (l) => ({
      ...l,
      html: await codeToHtml(l.code, { lang: l.grammar, theme }),
      fileName: path.basename(file) + l.ext,
    }))
  );
  const output = example(`${file}.txt`);

  return (
    <figure className="code" data-both={found.length > 1} id={id}>
      <div className="code-bar">
        {found.length > 1 ? <LangTabs id={id} /> : <span className="code-only">{found[0].name} only</span>}
        {panes.map((p) => (
          <span key={p.lang} className="code-file" data-lang={p.lang}>
            {p.fileName}
          </span>
        ))}
        <CopyCode />
      </div>
      {panes.map((p) => (
        <div
          key={p.lang}
          id={`${id}-${p.lang}`}
          className="code-pane"
          data-lang={p.lang}
          role={found.length > 1 ? "tabpanel" : undefined}
          aria-label={`${p.name} code`}
          dangerouslySetInnerHTML={{ __html: p.html }}
        />
      ))}
      {output && (
        <div className="code-output">
          <p>What it prints</p>
          <pre tabIndex={0}>{output}</pre>
        </div>
      )}
      {(needsKey || note) && (
        <figcaption>
          {needsKey && "You need an API key to run this one. "}
          {note}
        </figcaption>
      )}
    </figure>
  );
}
