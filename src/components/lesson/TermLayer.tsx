"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

type Entry = { name: string; def: string; example?: string; href: string };

const read = (el: HTMLElement): Entry => ({
  name: el.dataset.name ?? "",
  def: el.dataset.def ?? "",
  example: el.dataset.example,
  href: el.dataset.href ?? "/glossary",
});

const termAt = (e: Event) => (e.target as Element | null)?.closest?.<HTMLElement>(".term") ?? null;

/**
 * One listener for every glossary word on the page.
 * Mouse and keyboard focus show a small tooltip. A click, tap or Enter opens a sheet,
 * because hovering does not exist on a phone.
 */
export function TermLayer() {
  const tip = useRef<HTMLDivElement>(null);
  const sheet = useRef<HTMLDialogElement>(null);
  const [hint, setHint] = useState<Entry | null>(null);
  const [open, setOpen] = useState<Entry | null>(null);

  useEffect(() => {
    let timer = 0;
    let current: HTMLElement | null = null;

    function place(el: HTMLElement) {
      const box = tip.current;
      if (!box) return;
      const word = el.getBoundingClientRect();
      const gap = 8;
      const left = Math.min(Math.max(word.left, 12), window.innerWidth - box.offsetWidth - 12);
      const above = word.top - box.offsetHeight - gap;
      box.style.left = `${left}px`;
      box.style.top = `${above > 70 ? above : word.bottom + gap}px`;
      box.dataset.show = "true";
    }
    function show(el: HTMLElement) {
      current = el;
      setHint(read(el));
      el.setAttribute("aria-describedby", "term-tip");
      requestAnimationFrame(() => place(el));
    }
    function hide() {
      window.clearTimeout(timer);
      current?.removeAttribute("aria-describedby");
      current = null;
      if (tip.current) delete tip.current.dataset.show;
    }
    function onOver(e: PointerEvent) {
      if (e.pointerType !== "mouse") return;
      const el = termAt(e);
      if (el === current) return;
      window.clearTimeout(timer);
      if (el) timer = window.setTimeout(() => show(el), 120);
      else if (current) hide();
    }
    function onFocus(e: FocusEvent) {
      const el = termAt(e);
      if (el?.matches(":focus-visible")) show(el);
    }
    function openSheet(e: Event) {
      const el = termAt(e);
      if (!el) return;
      e.preventDefault();
      hide();
      setOpen(read(el));
      sheet.current?.showModal();
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") hide();
      if (e.key === "Enter" || e.key === " ") openSheet(e);
    }

    document.addEventListener("pointerover", onOver);
    document.addEventListener("focusin", onFocus);
    document.addEventListener("focusout", hide);
    document.addEventListener("click", openSheet);
    document.addEventListener("keydown", onKey);
    window.addEventListener("scroll", hide, { passive: true });
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("pointerover", onOver);
      document.removeEventListener("focusin", onFocus);
      document.removeEventListener("focusout", hide);
      document.removeEventListener("click", openSheet);
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("scroll", hide);
    };
  }, []);

  const close = () => sheet.current?.close();

  return (
    <>
      <div ref={tip} id="term-tip" role="tooltip" className="term-tip">
        {hint && (
          <>
            <strong>{hint.name}</strong>
            {hint.def}
          </>
        )}
      </div>
      <dialog
        ref={sheet}
        className="term-sheet"
        aria-labelledby="term-sheet-title"
        onClick={(e) => e.target === e.currentTarget && close()}
      >
        {open && (
          <div>
            <h2 id="term-sheet-title">{open.name}</h2>
            <p>{open.def}</p>
            {open.example && <p className="term-example">Example: {open.example}</p>}
            <div className="term-actions">
              <button type="button" className="btn-solid" onClick={close}>
                Back to the lesson
              </button>
              <Link href={open.href} onClick={close}>
                Open in glossary
              </Link>
            </div>
          </div>
        )}
      </dialog>
    </>
  );
}
