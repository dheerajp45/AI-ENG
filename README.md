# AI Engineer Roadmap (Next.js)

Curriculum site built from `../roadmap.html`. Same lessons, checklists, projects, and glossary — one module and one lesson at a time.

## Run

```bash
cd site
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Structure

- `/` — what the site is, how modules work, brief for every module
- `/modules/orientation` — “Read this first” (module 0)
- `/modules/[slug]` — one module’s lessons (+ project when it has one)
- `/modules/[slug]/[lesson]` — one lesson or orientation read
- `/projects/[id]` — checkpoint project brief
- `/glossary` — all terms
- `/search-index.json` — built once, loaded when someone opens search (`/` or `Ctrl+K`)

Checklist ticks are saved as `lessonId::index`, so add new checklist items at the end of a list and never reorder them.

Progress uses the same `localStorage` keys as the old HTML file (`aieng_roadmap_progress_v1`).

## Writing a full lesson

A full lesson is `src/content/lessons/<lesson id>.mdx` plus a `.json` file with its intro line, sources and the date they were checked. Lessons without these files show the older link-based page.

- Mark a glossary word once per section with `<Term>`. The build fails if the word is not in `glossary.json`.
- Show code with `<Code file="folder/name" />`. It reads `examples/folder/name.py`, `.mjs` and the saved output in `.txt`, so readers see the code that was tested. Versions are pinned in `examples/requirements.txt` and `examples/package.json`.
