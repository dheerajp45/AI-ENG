"use client";

import { ProgressBar } from "@/components/ProgressBar";
import { useOutline } from "@/components/CourseContext";
import { moduleCount, tickCount } from "@/lib/outline";
import { useProgress } from "@/lib/progress";

export function LessonProgress({ id, ticks }: { id: string; ticks: number }) {
  return <ProgressBar count={tickCount(useProgress(), id, ticks)} unit="ticked in this lesson" />;
}

export function ModuleProgress({ slug }: { slug: string }) {
  const state = useProgress();
  const m = useOutline().find((x) => x.slug === slug);
  if (!m) return null;
  return <ProgressBar count={moduleCount(state, m)} unit={m.kind === "orientation" ? "pages read" : "ticked in this module"} />;
}
