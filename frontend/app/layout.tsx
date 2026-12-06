import type { Metadata } from "next";

import "./globals.css";

import Navbar from "@/components/layout/navbar";
import { Footer } from "@/components/layout/footer";

export const metadata: Metadata = {
  title: "OccasionCart AI",
  description: "AI-powered occasion shopping.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" data-scroll-behavior="smooth">
      <body>
        <Navbar />

        {children}

        <Footer />
      </body>
    </html>
  );
}