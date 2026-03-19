import Link from "next/link";

import { SiteLogo } from "./site-logo";

export function NavBar() {
  return (
    <header className="sticky top-0 z-40 border-b bg-white/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <SiteLogo />
        <nav className="flex items-center gap-4">
          <Link href="/dashboard" className="text-sm font-medium text-foreground">
            Dashboard
          </Link>
          <Link
            href="/dashboard/admin"
            className="text-sm font-medium text-foreground"
          >
            Admin
          </Link>
        </nav>
      </div>
    </header>
  );
}

