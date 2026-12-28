import type { Metadata } from "next";
import { Atkinson_Hyperlegible_Mono, Atkinson_Hyperlegible_Next } from "next/font/google";
import { Analytics } from "@vercel/analytics/next";
import { CourseProvider } from "@/components/CourseContext";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { getOutline } from "@/lib/content";
import { LS_CODE } from "@/lib/codeLang";
import { LS_THEME } from "@/lib/theme";
import { SITE_DESCRIPTION, SITE_NAME, SITE_URL, pageMeta } from "@/lib/site";
import "./globals.css";

const sans = Atkinson_Hyperlegible_Next({
  subsets: ["latin"],
  style: ["normal", "italic"],
  variable: "--font-sans-face",
  adjustFontFallback: false,
});
const mono = Atkinson_Hyperlegible_Mono({
  subsets: ["latin"],
  variable: "--font-mono-face",
  preload: false,
  adjustFontFallback: false,
});

export const metadata: Metadata = {
  ...pageMeta({ description: SITE_DESCRIPTION, path: "/" }),
  metadataBase: new URL(SITE_URL),
  title: { default: SITE_NAME, template: `%s · ${SITE_NAME}` },
  authors: [{ name: "dheerajp.in", url: "https://dheerajp.in" }],
};

/* Sets the theme and the code language before the first paint, so neither one flashes. */
const themeScript = `(function(){var t;try{t=localStorage.getItem("${LS_THEME}")}catch(e){}if(t!=="dark"&&t!=="light")t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.setAttribute("data-theme",t);try{if(localStorage.getItem("${LS_CODE}")==="js")document.documentElement.setAttribute("data-code","js")}catch(e){}})()`;

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" data-theme="light" className={`${sans.variable} ${mono.variable}`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <a className="skip-link" href="#main">
          Skip to content
        </a>
        <CourseProvider outline={getOutline()}>
          <SiteHeader />
          {children}
          <SiteFooter />
        </CourseProvider>
        <Analytics />
      </body>
    </html>
  );
}
