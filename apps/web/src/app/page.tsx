import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export default function HomePage() {
  return (
    <div className="space-y-10">
      <section className="space-y-5">
        <div className="flex flex-wrap items-center gap-3">
          <Badge>Production-minded pricing</Badge>
          <Badge className="border-foreground/10 bg-foreground/0">
            Fast + typed foundation
          </Badge>
        </div>

        <h1 className="text-balance text-3xl font-semibold sm:text-5xl">
          Get a recommended selling price for your second-hand items.
        </h1>
        <p className="max-w-2xl text-pretty text-sm text-foreground/70 sm:text-base">
          Enter product specs and condition. FiyatPilot searches marketplace listings, normalizes them, compares similar items, and suggests a gross price range and a net selling price (future).
        </p>

        <div className="flex flex-wrap gap-3">
          <Button asChild={true}>
            <Link href="/dashboard">Start a new analysis</Link>
          </Button>
          <Button variant="outline" asChild={true}>
            <Link href="#how-it-works">How it works</Link>
          </Button>
        </div>
      </section>

      <section className="max-w-3xl space-y-3">
        <div className="text-sm font-semibold text-foreground/80">Product positioning</div>
        <p className="text-pretty text-base text-foreground/85">
          FiyatPilot helps users estimate realistic resale prices for second-hand electronics using comparable listings and condition-aware pricing.
        </p>
      </section>

      <section id="how-it-works" className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardContent className="p-6">
            <p className="text-sm font-semibold">1. Describe</p>
            <p className="mt-2 text-sm text-foreground/70">
              Provide specs and a condition rating. Keep it simple, structured, and readable.
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6">
            <p className="text-sm font-semibold">2. Normalize</p>
            <p className="mt-2 text-sm text-foreground/70">
              Marketplace listings are normalized into a consistent feature schema.
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6">
            <p className="text-sm font-semibold">3. Recommend</p>
            <p className="mt-2 text-sm text-foreground/70">
              Similarity and relevance grouping powers a recommended price range.
            </p>
          </CardContent>
        </Card>
      </section>

      <section className="grid gap-4 md:grid-cols-3 pt-2">
        <Card className="md:col-span-1">
          <CardContent className="p-6">
            <p className="text-sm font-semibold">Why confidence matters</p>
            <p className="mt-2 text-sm text-foreground/70">
              Confidence is a deterministic quality signal: it rises when inputs are complete and when marketplace evidence closely matches your specs.
            </p>
          </CardContent>
        </Card>
        <Card className="md:col-span-2">
          <CardContent className="p-6">
            <p className="text-sm font-semibold">What affects second-hand pricing</p>
            <div className="mt-3 grid gap-2 text-sm text-foreground/70">
              <div>- Match quality (brand/model/specs)</div>
              <div>- Condition adjustments (cosmetic, battery, warranty/invoice/box)</div>
              <div>- Recency + marketplace reliability</div>
              <div>- Outlier filtering to keep the recommendation realistic</div>
            </div>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}

