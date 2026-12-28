import Link from "next/link";

export function Crumb({ trail, here }: { trail: { href: string; label: string }[]; here: string }) {
  return (
    <nav className="crumb" aria-label="Breadcrumb">
      <ol>
        {trail.map((t) => (
          <li key={t.href}>
            <Link href={t.href}>{t.label}</Link>
          </li>
        ))}
        <li aria-current="page">{here}</li>
      </ol>
    </nav>
  );
}
