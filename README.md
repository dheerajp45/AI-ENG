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

Progress uses the same `localStorage` keys as the old HTML file (`aieng_roadmap_progress_v1`).
