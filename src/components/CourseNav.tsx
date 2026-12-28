"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";
import { useOutline } from "@/components/CourseContext";
import { Icon } from "@/components/Icon";
import { StatusMark } from "@/components/StatusMark";
import { lessonHref, lessonStatus, moduleCount, statusOf } from "@/lib/outline";
import { useProgress } from "@/lib/progress";

/** The course outline. Only the module you are inside shows its lessons. */
function CourseNav() {
  const path = usePathname();
  const outline = useOutline();
  const state = useProgress();

  return (
    <nav className="course-nav" aria-label="Course">
      <ol>
        {outline.map((m) => {
          const href = `/modules/${m.slug}`;
          const open = path.startsWith(`${href}/`) || m.projects.some((p) => path === `/projects/${p.id}`);
          return (
            <li key={m.slug}>
              <Link className="nav-module" href={href} aria-current={path === href ? "page" : undefined} data-open={open}>
                <span className="num">{m.num}</span>
                <span>{m.title}</span>
                {statusOf(moduleCount(state, m)) === "done" && <StatusMark status="done" />}
              </Link>
              {open && (
                <ol className="nav-lessons">
                  {m.lessons.map((l) => {
                    const to = lessonHref(m, l);
                    return (
                      <li key={l.id}>
                        <Link href={to} aria-current={path === to ? "page" : undefined}>
                          <StatusMark status={lessonStatus(state, l)} />
                          <span>{l.title}</span>
                        </Link>
                      </li>
                    );
                  })}
                  {m.projects.map((p) => (
                    <li key={p.id}>
                      <Link href={`/projects/${p.id}`} aria-current={path === `/projects/${p.id}` ? "page" : undefined}>
                        <Icon name="build" />
                        <span>{p.navLabel}</span>
                      </Link>
                    </li>
                  ))}
                </ol>
              )}
            </li>
          );
        })}
      </ol>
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
    if (b.top < a.top + 24 || b.bottom > a.bottom - 24) box.scrollTop += b.top - a.top - a.height / 3;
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
  return (
    <details className="course-menu" key={path}>
      <summary>
        Course outline
        <Icon name="chevron" />
      </summary>
      <CourseNav />
    </details>
  );
}
