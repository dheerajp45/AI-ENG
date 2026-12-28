import Link from "next/link";
import { SearchDialog } from "@/components/SearchDialog";
import { ThemeToggle } from "@/components/ThemeToggle";

export function SiteHeader() {
  return (
    <header className="topbar">
      <div className="topbar-inner">
        <Link className="brand" href="/">
          AI Engineer Roadmap
        </Link>
        <SearchDialog />
        <nav aria-label="Site">
          <Link className="topbar-link" href="/glossary">
            Glossary
          </Link>
          <ThemeToggle />
        </nav>
      </div>
    </header>
  );
}
