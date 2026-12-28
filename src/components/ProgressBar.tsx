import type { Count } from "@/lib/outline";

export function ProgressBar({ count, unit }: { count: Count; unit: string }) {
  const share = count.total ? count.done / count.total : 0;
  return (
    <div className="progress">
      <div className="progress-track" aria-hidden="true">
        <div className="progress-fill" style={{ transform: `scaleX(${share})` }} />
      </div>
      <p>
        {count.done} of {count.total} {unit}
      </p>
    </div>
  );
}
