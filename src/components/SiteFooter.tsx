import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="site-footer-inner">
        <p>
          Made for my own learning and shared as is. May be wrong or out of date — use at your own risk.{" · "}
          <a href="https://dheerajp.in" target="_blank" rel="noopener noreferrer">
            dheerajp.in
          </a>
          {" · "}
          <a href="mailto:hi@dheerajp.in">hi@dheerajp.in</a>
          {" · "}
          <Link href="/#disclaimer">Disclaimer</Link>
        </p>
      </div>
    </footer>
  );
}
