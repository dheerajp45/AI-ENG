"use client";

import { setChecked, useProgress } from "@/lib/progress";

/** Ticks are saved as "id::index", so new items must always go at the end. */
export function Checklist({ id, items }: { id: string; items: string[] }) {
  const { progress } = useProgress();
  return (
    <ul className="checklist">
      {items.map((item, i) => {
        const key = `${id}::${i}`;
        return (
          <li key={key}>
            <label>
              <input type="checkbox" checked={!!progress[key]} onChange={(e) => setChecked(key, e.target.checked)} />
              <span>{item}</span>
            </label>
          </li>
        );
      })}
    </ul>
  );
}
