import type { Metadata } from "next";
import type * as React from "react";

export const metadata: Metadata = {
  title: "Dashboard"
};

export default function DashboardLayout({
  children
}: {
  children: React.ReactNode;
}) {
  return (
    <section className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">Dashboard</h2>
        <p className="mt-1 text-sm text-foreground/70">
          Create price quotes and track jobs (scaffold).
        </p>
      </div>
      {children}
    </section>
  );
}

