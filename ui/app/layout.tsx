import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Modern Data Stack E2E",
  description: "Bronze → silver → gold pipeline + lineage graph",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
