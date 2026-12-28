"use client";

import { useState } from "react";

async function copy(text: string) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

export function CopyButton({ text, label, name = "Copy" }: { text: string; label: string; name?: string }) {
  const [state, setState] = useState<"idle" | "ok" | "failed">("idle");
  return (
    <button
      className="copy-btn"
      type="button"
      aria-label={state === "idle" ? label : undefined}
      onClick={async () => {
        setState((await copy(text)) ? "ok" : "failed");
        setTimeout(() => setState("idle"), 1500);
      }}
    >
      {state === "idle" ? name : state === "ok" ? "Copied" : "Copy failed"}
    </button>
  );
}
