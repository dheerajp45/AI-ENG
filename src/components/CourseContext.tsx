"use client";

import { createContext, useContext, type ReactNode } from "react";
import type { Outline } from "@/lib/outline";

const CourseContext = createContext<Outline>([]);

export function CourseProvider({ outline, children }: { outline: Outline; children: ReactNode }) {
  return <CourseContext.Provider value={outline}>{children}</CourseContext.Provider>;
}

export function useOutline() {
  return useContext(CourseContext);
}
