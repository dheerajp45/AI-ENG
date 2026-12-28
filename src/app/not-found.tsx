import Link from "next/link";

export default function NotFound() {
  return (
    <main id="main" className="page">
      <h1>This page does not exist</h1>
      <p className="lead">The lesson may have moved. Search for it above, or pick it from the module list.</p>
      <p>
        <Link href="/">See all modules</Link>
      </p>
    </main>
  );
}
