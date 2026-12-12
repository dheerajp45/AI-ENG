import type { Metadata } from "next";
import { Analytics } from "@vercel/analytics/next";
import { SiteHeader } from "@/components/SiteHeader";
import { ProgressProvider } from "@/lib/progress";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Engineer Roadmap",
  description:
    "A beginner-to-production curriculum for AI engineers. Modules, lessons, and projects — one screen at a time.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <ProgressProvider>
          <div className="shell">
            <SiteHeader />
            {children}
          </div>
        </ProgressProvider>
        <Analytics />
      </body>
    </html>
  );
}
