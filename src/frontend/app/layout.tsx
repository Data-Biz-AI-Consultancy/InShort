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
  { href: "/integration", label: "Integration" },
] as const;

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
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
