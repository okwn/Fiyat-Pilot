import Link from "next/link";

export default function NotFound() {
  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="text-sm text-foreground/70">
        The page you requested doesn’t exist yet.
      </p>
      <Link href="/" className="text-sm font-medium text-foreground underline">
        Go back home
      </Link>
    </div>
  );
}

