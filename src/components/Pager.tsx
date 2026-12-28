import Link from "next/link";
import { Icon } from "@/components/Icon";
import { getNeighbours, type Step } from "@/lib/content";

function nextLabel(next: Step, here: string) {
  if (next.kind === "project") return "Now build the project";
  return next.module === here ? "Next lesson" : `Next module: ${next.module}`;
}

export function Pager({ href, module }: { href: string; module: string }) {
  const { prev, next } = getNeighbours(href);
  return (
    <nav className="pager" aria-label="Previous and next">
      {prev && (
        <Link className="pager-prev" href={prev.href}>
          <Icon name="back" />
          <span>
            <small>Previous</small>
            {prev.title}
          </span>
        </Link>
      )}
      {next && (
        <Link className="pager-next" href={next.href}>
          <span>
            <small>{nextLabel(next, module)}</small>
            {next.title}
          </span>
          <Icon name="arrow" />
        </Link>
      )}
    </nav>
  );
}
