import Link from "next/link";

export function SiteLogo() {
  return (
    <Link href="/" className="inline-flex items-center gap-2 font-semibold">
      <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-foreground text-background">
        FP
      </span>
      <span className="text-sm sm:text-base">FiyatPilot</span>
    </Link>
  );
}

