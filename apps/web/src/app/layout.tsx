import type { Metadata } from "next";
import type * as React from "react";

import { ThemeProvider } from "@/components/theme-provider";
import { NavBar } from "@/components/nav-bar";
import { ToastProvider } from "@/components/toast-provider";
import "./../styles/globals.css";

export const metadata: Metadata = {
  title: "FiyatPilot",
  description: "Price recommendations for second-hand products"
};

export default function RootLayout({
  children
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <ThemeProvider>
          <div className="min-h-screen">
            <NavBar />
            <ToastProvider>
              <main className="mx-auto max-w-6xl px-4 py-8">
                {children}
              </main>
            </ToastProvider>
          </div>
        </ThemeProvider>
      </body>
    </html>
  );
}

