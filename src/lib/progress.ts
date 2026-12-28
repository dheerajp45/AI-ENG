"use client";

import { useSyncExternalStore } from "react";

const LS_PROGRESS = "aieng_roadmap_progress_v1";
const LS_READS = "aieng_roadmap_reads_v1";

export type ProgressState = {
  progress: Record<string, boolean>;
  reads: Record<string, number>;
};

const EMPTY: ProgressState = { progress: {}, reads: {} };
let state: ProgressState | null = null;
const listeners = new Set<() => void>();

function load<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function save(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* Storage is blocked or full: progress lasts for this visit only. */
  }
}

function read(): ProgressState {
  state ??= { progress: load(LS_PROGRESS, {}), reads: load(LS_READS, {}) };
  return state;
}

function update(next: ProgressState) {
  state = next;
  save(LS_PROGRESS, next.progress);
  save(LS_READS, next.reads);
  listeners.forEach((fn) => fn());
}

/** Another tab changed something: drop the copy in memory and read it again. */
function onStorage(e: StorageEvent) {
  if (e.key !== null && e.key !== LS_PROGRESS && e.key !== LS_READS) return;
  state = null;
  listeners.forEach((fn) => fn());
}

function subscribe(fn: () => void) {
  if (listeners.size === 0) window.addEventListener("storage", onStorage);
  listeners.add(fn);
  return () => {
    listeners.delete(fn);
    if (listeners.size === 0) window.removeEventListener("storage", onStorage);
  };
}

export function useProgress(): ProgressState {
  return useSyncExternalStore(subscribe, read, () => EMPTY);
}

export function setChecked(id: string, checked: boolean) {
  const { progress, reads } = read();
  const next = { ...progress };
  if (checked) next[id] = true;
  else delete next[id];
  update({ progress: next, reads });
}

export function markRead(id: string) {
  const { progress, reads } = read();
  if (!reads[id]) update({ progress, reads: { ...reads, [id]: 1 } });
}

export function resetProgress() {
  update(EMPTY);
}
