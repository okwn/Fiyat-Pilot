"use client";

import * as React from "react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

import { listAnalyses, type AnalysisListItem, type AnalysisStatus } from "@/lib/analyses";

function statusBadgeClass(status: AnalysisStatus) {
  if (status === "completed") return "border-foreground/15 bg-foreground/5";
  if (status === "failed") return "border-red-200 bg-red-50 text-red-700";
  return "border-foreground/15 bg-foreground/0";
}

export default function AnalysesHistoryPage() {
  const [items, setItems] = React.useState<AnalysisListItem[] | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);

  React.useEffect(() => {
    let cancelled = false;

    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const res = await listAnalyses({ limit: 20, offset: 0 });
        if (cancelled) return;
        setItems(res);
      } catch (e) {
        if (cancelled) return;
        setError(e instanceof Error ? e.message : "Failed to load history.");
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold">Analysis history</h1>
          <p className="text-sm text-foreground/70">
            Track past price recommendations. Recent analyses are shown first.
          </p>
        </div>

        <Button asChild={true}>
          <Link href="/dashboard">New analysis</Link>
        </Button>
      </div>

      {isLoading ? (
        <div className="grid gap-3 md:grid-cols-2">
          {Array.from({ length: 4 }).map((_, idx) => (
            <Card key={idx} className="shadow-none">
              <CardHeader className="p-4">
                <div className="flex items-center justify-between gap-3">
                  <Skeleton className="h-5 w-[140px]" />
                  <Skeleton className="h-6 w-[90px]" />
                </div>
                <Skeleton className="mt-3 h-4 w-[240px]" />
              </CardHeader>
              <CardContent className="p-4">
                <Skeleton className="h-4 w-[180px]" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : null}

      {error ? (
        <Card className="border-red-200 bg-red-50/60">
          <CardHeader>
            <CardTitle className="text-base">Could not load history</CardTitle>
            <CardDescription className="text-sm">{error}</CardDescription>
          </CardHeader>
          <CardContent>
            <Button
              variant="outline"
              onClick={() => {
                window.location.reload();
              }}
            >
              Retry
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {!isLoading && !error && items && items.length === 0 ? (
        <Card className="shadow-none">
          <CardHeader>
            <CardTitle className="text-base">No analyses yet</CardTitle>
            <CardDescription className="text-sm">
              Create your first analysis, or wait for the demo analyses to finish seeding.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild={true}>
              <Link href="/dashboard">Start a new analysis</Link>
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {!isLoading && !error && items && items.length ? (
        <div className="grid gap-3">
          {items.map((it) => (
            <Card key={it.id} className="shadow-none">
              <CardHeader className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge className={statusBadgeClass(it.status)}>
                        {it.status.replaceAll("_", " ")}
                      </Badge>
                      {typeof it.included_count === "number" ? (
                        <Badge className="border-foreground/15 bg-foreground/0">
                          Included: {it.included_count}
                        </Badge>
                      ) : null}
                      {typeof it.excluded_count === "number" ? (
                        <Badge className="border-red-200 bg-red-50 text-red-700">
                          Excluded: {it.excluded_count}
                        </Badge>
                      ) : null}
                    </div>
                    <div className="mt-3 truncate text-sm font-semibold">
                      Analysis ID: {it.id}
                    </div>
                    <div className="mt-1 text-xs text-foreground/70">
                      Created: {new Date(it.created_at).toLocaleString()}
                    </div>
                  </div>

                  <div className="flex shrink-0 flex-wrap gap-2">
                    <Button asChild={true} variant="outline">
                      <Link href={`/dashboard/analyses/${it.id}`}>View</Link>
                    </Button>
                    <Button asChild={true} variant="outline">
                      <Link href={`/dashboard/analyses/${it.id}/details`}>Details</Link>
                    </Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="p-4 pt-0">
                {it.result ? (
                  <div className="grid gap-3 md:grid-cols-3">
                    <div className="rounded-lg border border-foreground/10 bg-white p-3">
                      <div className="text-xs font-semibold">Market price</div>
                      <div className="mt-1 text-lg font-semibold">
                        TRY {it.result.market_price}
                      </div>
                    </div>
                    <div className="rounded-lg border border-foreground/10 bg-white p-3">
                      <div className="text-xs font-semibold">Premium price</div>
                      <div className="mt-1 text-lg font-semibold">
                        TRY {it.result.premium_price}
                      </div>
                    </div>
                    <div className="rounded-lg border border-foreground/10 bg-white p-3">
                      <div className="text-xs font-semibold">Confidence</div>
                      <div className="mt-1 text-lg font-semibold">
                        {(it.result.confidence_score * 100).toFixed(0)}%
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="text-sm text-foreground/70">
                    Prices will appear when processing completes.
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      ) : null}
    </div>
  );
}

