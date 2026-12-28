"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";
import { useOutline } from "@/components/CourseContext";
import { Icon } from "@/components/Icon";
import { StatusMark } from "@/components/StatusMark";
import { lessonHref, lessonStatus, moduleCount, statusOf, type OutlineModule } from "@/lib/outline";
import { useProgress } from "@/lib/progress";

/** The module a lesson or project page belongs to. Nothing on a module's own page. */
function useCurrentModule() {
  const path = usePathname();
  return useOutline().find(
    (m) => path.startsWith(`/modules/${m.slug}/`) || m.projects.some((p) => path === `/projects/${p.id}`)
  );
}

/** Module pages list every module. */
function AllModules() {
  const path = usePathname();
  const outline = useOutline();
  const state = useProgress();
  return (
    <ol>
      {outline.map((m) => {
        const href = `/modules/${m.slug}`;
        return (
          <li key={m.slug}>
            <Link className="nav-module" href={href} aria-current={path === href ? "page" : undefined}>
              <span className="num">{m.num}</span>
              <span>{m.title}</span>
              {statusOf(moduleCount(state, m)) === "done" && <StatusMark status="done" />}
            </Link>
          </li>
        );
      })}
    </ol>
  );
}

/** Lesson and project pages list only the module they are in. */
function OneModule({ module: m }: { module: OutlineModule }) {
  const path = usePathname();
  const state = useProgress();
  const done = m.lessons.filter((l) => lessonStatus(state, l) === "done").length;
  return (
    <>
      <div className="nav-top">
        <Link className="nav-back" href="/#modules-title">
          <Icon name="back" />
          <span>All modules</span>
        </Link>
        <Link className="nav-current" href={`/modules/${m.slug}`}>
          <span className="num">{m.num}</span>
          <span>
            <strong>{m.title}</strong>
            <small>
              {done} of {m.lessons.length} done
            </small>
          </span>
        </Link>
      </div>
      <ol className="nav-lessons">
        {m.lessons.map((l) => {
          const href = lessonHref(m, l);
          return (
            <li key={l.id}>
              <Link href={href} aria-current={path === href ? "page" : undefined}>
                <StatusMark status={lessonStatus(state, l)} />
                <span>{l.title}</span>
              </Link>
            </li>
          );
        })}
        {m.projects.map((p) => {
          const href = `/projects/${p.id}`;
          return (
            <li key={p.id}>
              <Link href={href} aria-current={path === href ? "page" : undefined}>
                <Icon name="build" />
                <span>{p.navLabel}</span>
              </Link>
            </li>
          );
        })}
      </ol>
    </>
  );
}

function CourseNav() {
  const current = useCurrentModule();
  return (
    <nav className="course-nav" aria-label={current ? "This module" : "All modules"}>
      {current ? <OneModule module={current} /> : <AllModules />}
    </nav>
  );
}

export function CourseSidebar() {
  const path = usePathname();
  const aside = useRef<HTMLElement>(null);

  // Keep the current lesson in view inside the sidebar without moving the page.
  useEffect(() => {
    const box = aside.current;
    const current = box?.querySelector<HTMLElement>("[aria-current=page]");
    if (!box || !current) return;
    const a = box.getBoundingClientRect();
    const b = current.getBoundingClientRect();
    const pinned = box.querySelector<HTMLElement>(".nav-top")?.offsetHeight ?? 24;
    if (b.top < a.top + pinned || b.bottom > a.bottom - 24) box.scrollTop += b.top - a.top - a.height / 3;
  }, [path]);

  return (
    <aside className="course-side" ref={aside}>
      <CourseNav />
    </aside>
  );
}

/** The same outline for small screens. It starts closed on every page. */
export function CourseMenu() {
  const path = usePathname();
  const current = useCurrentModule();
  return (
    <details className="course-menu" key={path}>
      <summary>
        {current ? "Lessons in this module" : "All modules"}
        <Icon name="chevron" />
      </summary>
      <CourseNav />
    </details>
  );
}
