import type { ComponentType } from "react";
import { Checklist } from "@/components/Checklist";
import { CopyButton } from "@/components/CopyButton";
import { Crumb } from "@/components/Crumb";
import { Icon } from "@/components/Icon";
import { LessonProgress } from "@/components/LessonProgress";
import { OnThisPage, type PageSection } from "@/components/OnThisPage";
import { Pager } from "@/components/Pager";
import { Reads, Videos } from "@/components/Topic";
import { ReadingBar } from "@/components/lesson/ReadingBar";
import { TermLayer } from "@/components/lesson/TermLayer";
import type { Lesson, Module } from "@/lib/content";
import type { LessonInfo } from "@/lib/lessons";

const longDate = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

/** A lesson that teaches the whole topic on the page. The text comes from an MDX file. */
export function FullLesson({
  module: mod,
  lesson,
  index,
  info,
  Body,
}: {
  module: Module;
  lesson: Lesson;
  index: number;
  info: LessonInfo;
  Body: ComponentType;
}) {
  const { checklist = [], videos = [], searches = [], reads = [] } = lesson;
  const sections: PageSection[] = [
    ...info.sections,
    { id: "ticks", label: "Tick what you learned" },
    { id: "further", label: "Go further" },
    { id: "sources", label: "Sources" },
  ];

  return (
    <div className="with-rail">
      <ReadingBar />
      <main id="main" className="column">
        <Crumb
          trail={[
            { href: "/", label: "Modules" },
            { href: `/modules/${mod.slug}`, label: mod.title },
          ]}
          here={`Lesson ${index + 1} of ${mod.lessons.length}`}
        />
        <h1>{lesson.title}</h1>
        <p className="lead">{info.lead ?? lesson.summary}</p>
        <p className="lesson-meta">
          <span>About {info.minutes} min to read</span>
          {lesson.prereq && <span>Before this lesson: {lesson.prereq}</span>}
        </p>

        <details className="toc">
          <summary>
            On this page
            <Icon name="chevron" />
          </summary>
          <ol>
            {sections.map((s) => (
              <li key={s.id}>
                <a href={`#${s.id}`}>{s.label}</a>
              </li>
            ))}
          </ol>
        </details>

        <div className="lesson">
          <Body />
        </div>

        <section id="ticks">
          <h2>Tick what you learned</h2>
          <p>Tick a line when you could explain it to a friend. Your ticks are saved in this browser.</p>
          <LessonProgress id={lesson.id} ticks={checklist.length} />
          <Checklist id={lesson.id} items={checklist} />
        </section>

        <section id="further">
          <details className="fold">
            <summary>
              <h2>Go further</h2>
              <Icon name="chevron" />
            </summary>
            <p>You do not need these to finish the lesson. Come back to them when you want more.</p>
            {videos.length > 0 && (
              <>
                <h3>Watch</h3>
                <Videos videos={videos} />
              </>
            )}
            {searches.length > 0 && (
              <>
                <h3>Search YouTube for</h3>
                <ul className="phrases">
                  {searches.map((q) => (
                    <li key={q}>
                      <span>{q}</span>
                      <CopyButton text={q} label={`Copy “${q}”`} />
                    </li>
                  ))}
                </ul>
              </>
            )}
            {reads.length > 0 && (
              <>
                <h3>Read</h3>
                <Reads reads={reads} />
              </>
            )}
          </details>
        </section>

        <section id="sources">
          <details className="fold">
            <summary>
              <h2>Sources ({info.sources.length})</h2>
              <Icon name="chevron" />
            </summary>
            <ol className="sources">
              {info.sources.map((s) => (
                <li key={s.url}>
                  <a href={s.url} target="_blank" rel="noopener noreferrer">
                    {s.title}
                  </a>
                  <span>
                    {s.by}
                    {s.year && `, ${s.year}`}
                  </span>
                  <p>{s.usedFor}</p>
                </li>
              ))}
            </ol>
          </details>
          <p className="checked">Last checked against these sources on {longDate(info.checked)}.</p>
        </section>

        <Pager href={`/modules/${mod.slug}/${lesson.slug}`} module={mod.title} />
      </main>
      <OnThisPage sections={sections} />
      <TermLayer />
    </div>
  );
}
