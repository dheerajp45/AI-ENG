import { Icon } from "@/components/Icon";
import type { Status } from "@/lib/outline";

const LABEL: Record<Status, string> = { todo: "Not started", doing: "In progress", done: "Done" };

/** Empty circle, half circle or tick, with the state in words for screen readers. */
export function StatusMark({ status }: { status: Status }) {
  return (
    <span className="status" data-status={status}>
      {status === "done" && <Icon name="check" />}
      <span className="sr-only">{LABEL[status]}</span>
    </span>
  );
}
