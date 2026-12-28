import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="site-footer-inner">
        <p>
          Built by Dheeraj · <a href="https://dheerajp.in">dheerajp.in</a>
          {" · "}
          Made for my own learning and shared as is. May be wrong or out of date — use at your own risk.
          {" · "}
          <a href="mailto:hi@dheerajp.in">hi@dheerajp.in</a>
          {" · "}
          <Link href="/#disclaimer">Disclaimer</Link>
        </p>
      </div>
    </footer>
  );
}
