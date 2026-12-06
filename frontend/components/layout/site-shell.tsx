"use client";

import type { ReactNode } from "react";
import { usePathname } from "next/navigation";

import Navbar from "@/components/layout/navbar";
import { Footer } from "@/components/layout/footer";

export function SiteShell({
  children,
}: {
  children: ReactNode;
}) {
  const pathname = usePathname();

  const isMerchantRoute = pathname.startsWith("/merchant");

  if (isMerchantRoute) {
    return <>{children}</>;
  }

  return (
    <>
      <Navbar />

      {children}

      <Footer />
    </>
  );
}