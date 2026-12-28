import { Checklist } from "@/components/Checklist";
import { CopyButton } from "@/components/CopyButton";
import { Crumb } from "@/components/Crumb";
import { LessonProgress } from "@/components/LessonProgress";
import { OnThisPage, type PageSection } from "@/components/OnThisPage";
import { Pager } from "@/components/Pager";
import type { Lesson, Module, Read, Video } from "@/lib/content";

const LEVEL: Record<string, string> = { beginner: "Best for beginners", deep: "Goes deeper" };

export function Videos({ videos }: { videos: Video[] }) {
  return (
    <ul className="resources">
      {videos.map((v) => (
        <li key={v.title + v.channel}>
          <p className="resource-title">
            {v.url ? (
              <a href={v.url} target="_blank" rel="noopener noreferrer">
                {v.title}
              </a>
            ) : (
              v.title
            )}
          </p>
          <p className="resource-from">
            {v.channel}
            {v.level && LEVEL[v.level] && <span>{LEVEL[v.level]}</span>}
          </p>
          {v.note && <p>{v.note}</p>}
        </li>
      ))}
    </ul>
  );
}

export function Reads({ reads }: { reads: Read[] }) {
  return (
    <ul className="resources">
      {reads.map((r) => (
        <li key={r.title}>
          <p className="resource-title">
            {r.url ? (
              <a href={r.url} target="_blank" rel="noopener noreferrer">
                {r.title}
              </a>
            ) : (
              r.title
            )}
          </p>
          <p className="resource-from">{r.site}</p>
          <p>{r.why}</p>
        </li>
      ))}
    </ul>
  );
}

export function Topic({ module: mod, lesson, index }: { module: Module; lesson: Lesson; index: number }) {
  const { checklist = [], videos = [], searches = [], reads = [], mastery = [] } = lesson;
  const all: (PageSection | false)[] = [
    !!lesson.what && { id: "why", label: "Why it matters" },
    !!(lesson.prereq || lesson.place) && { id: "before", label: "Before you start" },
    checklist.length > 0 && { id: "learn", label: "What to learn" },
    videos.length > 0 && { id: "watch", label: "Watch" },
    searches.length > 0 && { id: "search", label: "Search YouTube" },
    reads.length > 0 && { id: "read", label: "Read" },
    !!lesson.exercise && { id: "practice", label: "Practise" },
    mastery.length > 0 && { id: "check", label: "Check yourself" },
  ];
  const sections = all.filter((s): s is PageSection => !!s);

  return (
    <div className="with-rail">
      <main id="main" className="column">
        <Crumb
          trail={[{ href: "/", label: "Modules" }, { href: `/modules/${mod.slug}`, label: mod.title }]}
          here={`Lesson ${index + 1} of ${mod.lessons.length}`}
        />
        <h1>{lesson.title}</h1>
        <p className="lead">{lesson.summary}</p>
        <LessonProgress id={lesson.id} ticks={checklist.length} />

        {lesson.what && (
          <section id="why">
            <h2>What it is and why it matters</h2>
            <p dangerouslySetInnerHTML={{ __html: lesson.what }} />
            {lesson.where && (
              <>
                <h3>Where it shows up in real products</h3>
                <p dangerouslySetInnerHTML={{ __html: lesson.where }} />
              </>
            )}
          </section>
        )}

        {(lesson.prereq || lesson.place) && (
          <section id="before">
            <h2>Before you start</h2>
            <dl className="facts">
              {lesson.prereq && (
                <div>
                  <dt>You need</dt>
                  <dd>{lesson.prereq}</dd>
                </div>
              )}
              {lesson.place && (
                <div>
                  <dt>Where it sits</dt>
                  <dd>{lesson.place}</dd>
                </div>
              )}
            </dl>
          </section>
        )}

        {checklist.length > 0 && (
          <section id="learn">
            <h2>Tick these as you learn them</h2>
            <Checklist id={lesson.id} items={checklist} />
          </section>
        )}

        {videos.length > 0 && (
          <section id="watch">
            <h2>Watch</h2>
            <Videos videos={videos} />
          </section>
        )}

        {searches.length > 0 && (
          <section id="search">
            <h2>Search YouTube for</h2>
            <ul className="phrases">
              {searches.map((q) => (
                <li key={q}>
                  <span>{q}</span>
                  <CopyButton text={q} label={`Copy “${q}”`} />
                </li>
              ))}
            </ul>
          </section>
        )}

        {reads.length > 0 && (
          <section id="read">
            <h2>Read</h2>
            <Reads reads={reads} />
          </section>
        )}

        {lesson.exercise && (
          <section id="practice" className="practice">
            <h2>Hands-on exercise</h2>
            <p dangerouslySetInnerHTML={{ __html: lesson.exercise }} />
          </section>
        )}

        {mastery.length > 0 && (
          <section id="check">
            <h2>How to know you have learned it</h2>
            <ul className="bullets">
              {mastery.map((m) => (
                <li key={m}>{m}</li>
              ))}
            </ul>
          </section>
        )}

        <Pager href={`/modules/${mod.slug}/${lesson.slug}`} module={mod.title} />
      </main>
      <OnThisPage sections={sections} />
    </div>
  );
}
