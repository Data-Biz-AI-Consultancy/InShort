import type { Metadata } from "next";
import { Inter } from "next/font/google";

import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "600", "700", "800"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "InShort",
  description: "Personal newsletter triage for the InShort vault",
};

const NAV = [
  { href: "/", label: "Overview" },
  { href: "/triage", label: "Triage" },
  { href: "/articles", label: "Articles" },
  { href: "/sources", label: "Sources" },
  { href: "/stats", label: "Stats" },
] as const;

/** Browser-reachable Swagger UI. Local compose/dev: set NEXT_PUBLIC_DOCS_URL to :8010; pilot/Caddy: default /docs. */
const DOCS_URL = process.env.NEXT_PUBLIC_DOCS_URL || "/docs";

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className={inter.className} style={{ fontFamily: "var(--font-inter), Inter, sans-serif" }}>
        <header className="site-header">
          <span className="mark">InShort</span>
          <nav>
            {NAV.map((item) => (
              <a key={item.href} href={item.href}>
                {item.label}
              </a>
            ))}
            <a href={DOCS_URL} target="_blank" rel="noopener noreferrer">
              API
            </a>
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
