"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

const LS_PROGRESS = "aieng_roadmap_progress_v1";
const LS_READS = "aieng_roadmap_reads_v1";
const LS_THEME = "aieng_roadmap_theme_v1";

type ProgressMap = Record<string, boolean>;
type ReadsMap = Record<string, number>;

type Ctx = {
  progress: ProgressMap;
  reads: ReadsMap;
  ready: boolean;
  setChecked: (id: string, checked: boolean) => void;
  markRead: (id: string) => void;
  reset: () => void;
  theme: "light" | "dark";
  toggleTheme: () => void;
};

const ProgressContext = createContext<Ctx | null>(null);

function loadJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

function saveJson(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* ignore */
  }
}

export function ProgressProvider({ children }: { children: ReactNode }) {
  const [progress, setProgress] = useState<ProgressMap>({});
  const [reads, setReads] = useState<ReadsMap>({});
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const p = loadJson<ProgressMap>(LS_PROGRESS, {});
    const r = loadJson<ReadsMap>(LS_READS, {});
    let t: "light" | "dark" = "light";
    try {
      const saved = localStorage.getItem(LS_THEME) as "light" | "dark" | null;
      if (saved === "light" || saved === "dark") t = saved;
    } catch {
      /* ignore */
    }
    setProgress(p);
    setReads(r);
    setTheme(t);
    document.documentElement.setAttribute("data-theme", t);
    setReady(true);
  }, []);

  const setChecked = useCallback((id: string, checked: boolean) => {
    setProgress((prev) => {
      const next = { ...prev, [id]: checked };
      if (!checked) delete next[id];
      else next[id] = true;
      saveJson(LS_PROGRESS, next);
      return next;
    });
  }, []);

  const markRead = useCallback((id: string) => {
    setReads((prev) => {
      if (prev[id]) return prev;
      const next = { ...prev, [id]: 1 };
      saveJson(LS_READS, next);
      return next;
    });
  }, []);

  const reset = useCallback(() => {
    if (!confirm("Clear all your ticked sub-topics? This cannot be undone.")) return;
    setProgress({});
    setReads({});
    saveJson(LS_PROGRESS, {});
    saveJson(LS_READS, {});
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => {
      const next = prev === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem(LS_THEME, next);
      } catch {
        /* ignore */
      }
      return next;
    });
  }, []);

  const value = useMemo(
    () => ({ progress, reads, ready, setChecked, markRead, reset, theme, toggleTheme }),
    [progress, reads, ready, setChecked, markRead, reset, theme, toggleTheme]
  );

  return <ProgressContext.Provider value={value}>{children}</ProgressContext.Provider>;
}

export function useProgress() {
  const ctx = useContext(ProgressContext);
  if (!ctx) throw new Error("useProgress outside provider");
  return ctx;
}

export function topicStats(progress: ProgressMap, lessonId: string, total: number) {
  let done = 0;
  for (let i = 0; i < total; i++) if (progress[`${lessonId}::${i}`]) done++;
  return { done, total };
}

export function moduleStats(
  progress: ProgressMap,
  lessons: { id: string; checklist?: string[]; type: string }[]
) {
  let done = 0;
  let total = 0;
  for (const l of lessons) {
    if (l.type !== "topic" || !l.checklist) continue;
    total += l.checklist.length;
    for (let i = 0; i < l.checklist.length; i++) {
      if (progress[`${l.id}::${i}`]) done++;
    }
  }
  return { done, total };
}

export function flagshipStats(
  progress: ProgressMap,
  project: { id: string; sections?: { id: string; checklist?: string[] }[] }
) {
  let done = 0;
  let total = 0;
  for (const sec of project.sections || []) {
    for (let i = 0; i < (sec.checklist || []).length; i++) {
      total++;
      if (progress[`${project.id}::${sec.id}::${i}`]) done++;
    }
  }
  return { done, total };
}
