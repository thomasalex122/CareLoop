import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CareLoop — AI Follow-up Agent for Clinics",
  description:
    "CareLoop remembers every patient interaction, automates post-visit care, and gets smarter over time — powered by Cognee persistent memory.",
  keywords: ["healthcare", "AI", "patient follow-up", "clinic management"],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      </head>
      <body>{children}</body>
    </html>
  );
}
