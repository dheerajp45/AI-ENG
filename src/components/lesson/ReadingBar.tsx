"use client";

import { useEffect, useRef } from "react";

/** A thin bar under the header that fills as the lesson is read. */
export function ReadingBar() {
  const fill = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const lesson = document.getElementById("main");
    if (!lesson) return;
    let frame = 0;
    function draw() {
      frame = 0;
      if (!lesson || !fill.current) return;
      const start = lesson.offsetTop;
      const length = lesson.offsetHeight - window.innerHeight;
      const share = length > 0 ? (window.scrollY - start + 60) / length : 1;
      fill.current.style.transform = `scaleX(${Math.min(Math.max(share, 0), 1)})`;
    }
    const queue = () => (frame ||= requestAnimationFrame(draw));
    draw();
    window.addEventListener("scroll", queue, { passive: true });
    // Opening a toggle or loading a font changes the length of the page.
    const sizes = new ResizeObserver(queue);
    sizes.observe(lesson);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", queue);
      sizes.disconnect();
    };
  }, []);

  return (
    <div className="reading-bar" aria-hidden="true">
      <div ref={fill} />
    </div>
  );
}
