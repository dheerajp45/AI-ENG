"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useOutline } from "@/components/CourseContext";
import { Icon } from "@/components/Icon";
import { highlight, search, wordsOf, type SearchEntry, type SearchHit } from "@/lib/search";

const MAX_LESSONS = 12;
const MAX_TERMS = 5;

function Marked({ text, words }: { text: string; words: string[] }) {
  return highlight(text, words).map((p, i) => (p.match ? <mark key={i}>{p.text}</mark> : p.text));
}

export function SearchDialog() {
  const outline = useOutline();
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const [entries, setEntries] = useState<SearchEntry[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);

  const load = useCallback(async () => {
    setFailed(false);
    try {
      const res = await fetch("/search-index.json");
      if (!res.ok) throw new Error(String(res.status));
      setEntries(await res.json());
    } catch {
      setFailed(true);
    }
  }, []);

  const open = useCallback(() => {
    if (dialog.current?.open) return;
    dialog.current?.showModal();
    if (!entries) load();
  }, [entries, load]);

  const close = () => dialog.current?.close();

  useEffect(() => {
    function onKey(e: globalThis.KeyboardEvent) {
      const typing = (e.target as HTMLElement).closest("input, textarea, select, [contenteditable]");
      const slash = e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey;
      const ctrlK = e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey);
      if (!slash && !ctrlK) return;
      e.preventDefault();
      open();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  const words = useMemo(() => wordsOf(query), [query]);
  const { lessons, terms } = useMemo(() => {
    const hits = entries ? search(entries, query) : [];
    return {
      lessons: hits.filter((h) => h.kind !== "term").slice(0, MAX_LESSONS),
      terms: hits.filter((h) => h.kind === "term").slice(0, MAX_TERMS),
    };
  }, [entries, query]);
  const hits = [...lessons, ...terms];

  function onInputKey(e: KeyboardEvent) {
    if (!hits.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const next = (active + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % hits.length;
      setActive(next);
      list.current?.querySelectorAll("[role=option]")[next]?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      e.preventDefault();
      router.push(hits[active].href);
      close();
    }
  }

  function renderHit(h: SearchHit, i: number) {
    return (
      <Link
        key={h.href + h.title}
        id={`hit-${i}`}
        className="hit"
        role="option"
        aria-selected={i === active}
        tabIndex={-1}
        prefetch={false}
        href={h.href}
        onClick={close}
        onMouseMove={() => i !== active && setActive(i)}
      >
        <span className="hit-title">
          <span>
            <Marked text={h.title} words={words} />
          </span>
          {h.kind !== "term" && <span className="hit-where">{h.kind === "project" ? `Project, ${h.where}` : h.where}</span>}
        </span>
        <span className="hit-text">
          <Marked text={h.snippet} words={words} />
        </span>
      </Link>
    );
  }

  return (
    <>
      <button className="search-open" type="button" onClick={open} aria-label="Search lessons and terms" aria-keyshortcuts="/ Control+K">
        <Icon name="search" />
        <span>Search lessons and terms</span>
        <kbd>/</kbd>
      </button>

      <dialog
        ref={dialog}
        className="search"
        aria-label="Search"
        onClose={() => {
          setQuery("");
          setActive(0);
        }}
        onClick={(e) => e.target === e.currentTarget && close()}
      >
        <div className="search-box">
          <div className="search-input">
            <Icon name="search" />
            <input
              type="text"
              role="combobox"
              aria-expanded={hits.length > 0}
              aria-controls="search-hits"
              aria-activedescendant={hits.length ? `hit-${active}` : undefined}
              aria-label="Search lessons, projects and glossary terms"
              placeholder="Try RAG, tokens or Docker"
              autoComplete="off"
              spellCheck={false}
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setActive(0);
              }}
              onKeyDown={onInputKey}
            />
            <button type="button" className="search-close" onClick={close}>
              Close
            </button>
          </div>

          <div className="search-results" ref={list}>
            {failed && (
              <p className="search-note">
                Search could not load. Check your connection, then{" "}
                <button type="button" className="link-btn" onClick={load}>
                  try again
                </button>
                .
              </p>
            )}
            {!failed && !entries && <p className="search-note">Loading the course index…</p>}
            {entries && words.length > 0 && hits.length === 0 && (
              <p className="search-note" role="status">
                Nothing found for “{query.trim()}”. Try one shorter word.
              </p>
            )}
            {hits.length > 0 && (
              <div id="search-hits" role="listbox" aria-label="Results">
                {lessons.length > 0 && (
                  <div role="group" aria-label="Lessons and projects">
                    <p className="hit-group">Lessons and projects</p>
                    {lessons.map((h, i) => renderHit(h, i))}
                  </div>
                )}
                {terms.length > 0 && (
                  <div role="group" aria-label="Glossary">
                    <p className="hit-group">Glossary</p>
                    {terms.map((h, i) => renderHit(h, lessons.length + i))}
                  </div>
                )}
              </div>
            )}
            {entries && words.length === 0 && (
              <nav aria-label="Modules">
                <p className="hit-group">Jump to a module</p>
                {outline.map((m) => (
                  <Link key={m.slug} className="hit hit-module" href={`/modules/${m.slug}`} onClick={close}>
                    <span className="num">{m.num}</span>
                    {m.title}
                  </Link>
                ))}
              </nav>
            )}
          </div>
        </div>
      </dialog>
    </>
  );
}
