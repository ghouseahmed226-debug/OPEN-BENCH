import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OpenBench AI — Measure Intelligence. Compare Models. Advance Open AI.",
  description:
    "Open-source LLM benchmarking, evaluation, and reproducibility platform integrated with Hugging Face.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">{children}</body>
    </html>
  );
}
