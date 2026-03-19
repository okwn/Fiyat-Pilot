"use client";

import * as React from "react";
import { useParams } from "next/navigation";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ListingCard } from "@/components/listing-card";

import { getAnalysis, type AnalysisGetResponse } from "@/lib/analyses";

export default function AnalysisDetailsPage() {
  const params = useParams<{ id: string }>();
  const analysisId = params.id;

  const [analysis, setAnalysis] = React.useState<AnalysisGetResponse | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);

  React.useEffect(() => {
    let cancelled = false;
    let timer: number | undefined;

    async function tick() {
      if (!analysisId) return;
      try {
        const res = await getAnalysis(analysisId);
        if (cancelled) return;
        setAnalysis(res);
        setError(null);
        if (res.status === "completed" || res.status === "failed") {
          setIsLoading(false);
          return;
        }
      } catch (e) {
        if (cancelled) return;
        setError(e instanceof Error ? e.message : "Failed to fetch analysis.");
      }

      timer = window.setTimeout(tick, 2500);
    }

    void tick();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [analysisId]);

  const request = analysis?.request;
  const relevance = analysis?.relevance;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold">Analysis details</h1>
          <p className="text-sm text-foreground/70">
            Transparent relevance + pricing evidence for debugging.
          </p>
        </div>

        <Button asChild={true} variant="outline">
          <a href={`/dashboard/analyses/${analysisId}`}>Back to summary</a>
        </Button>
      </div>

      {isLoading && !analysis ? (
        <div className="space-y-3">
          <Card className="shadow-none">
            <CardHeader>
              <CardTitle className="text-base">
                <Skeleton className="h-6 w-[220px]" />
              </CardTitle>
              <CardDescription>
                <Skeleton className="h-4 w-[340px]" />
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2">
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-2/3" />
            </CardContent>
          </Card>
          <Card className="shadow-none">
            <CardHeader>
              <CardTitle className="text-base">Included listings</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3">
              {Array.from({ length: 3 }).map((_, idx) => (
                <Skeleton key={idx} className="h-[150px] w-full" />
              ))}
            </CardContent>
          </Card>
        </div>
      ) : null}

      {error ? (
        <Card className="border-red-200 bg-red-50/60">
          <CardHeader>
            <CardTitle className="text-base">Could not load analysis</CardTitle>
            <CardDescription className="text-sm">{error}</CardDescription>
          </CardHeader>
        </Card>
      ) : null}

      {analysis && !error ? (
        <div className="space-y-6">
          <Card className="shadow-none">
            <CardHeader>
              <CardTitle className="text-base">
                Request: {request ? `${request.brand} ${request.model}` : "—"}
              </CardTitle>
              <CardDescription className="text-sm">
                Analysis ID: <span className="font-mono">{analysis.id}</span>
                {analysis.created_at ? (
                  <>
                    {" "}
                    • {new Date(analysis.created_at).toLocaleString()}
                  </>
                ) : null}
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 md:grid-cols-3">
              <div className="space-y-1">
                <div className="text-xs font-semibold text-foreground/70">Condition</div>
                <div className="text-sm">
                  Cosmetic: {request ? `${request.cosmetic_score}/10` : "—"} • Battery:{" "}
                  {request ? `${request.battery_health}%` : "—"}
                </div>
              </div>
              <div className="space-y-1">
                <div className="text-xs font-semibold text-foreground/70">Options</div>
                <div className="text-sm">
                  {request?.warranty ? "Warranty" : "No warranty"},{" "}
                  {request?.invoice ? "Invoice" : "No invoice"},{" "}
                  {request?.box ? "Box" : "No box"}
                </div>
              </div>
              <div className="space-y-1">
                <div className="text-xs font-semibold text-foreground/70">Hardware</div>
                <div className="text-sm">
                  {request ? `${request.cpu} / ${request.gpu}` : "—"}
                </div>
                <div className="text-xs text-foreground/70">
                  RAM: {request ? `${request.ram_gb}GB` : "—"} • Storage:{" "}
                  {request ? `${request.storage_gb}GB ${request.storage_type}` : "—"}
                </div>
              </div>
            </CardContent>
          </Card>

          {analysis.relevance ? (
            <div className="grid gap-4 md:grid-cols-2">
              <Card className="shadow-none">
                <CardHeader>
                  <CardTitle className="text-base">Included listings</CardTitle>
                  <CardDescription className="text-sm">
                    Used for pricing recommendation.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {analysis.relevance.included.length ? (
                    analysis.relevance.included.map((l) => (
                      <ListingCard key={l.normalized_listing_id} listing={l} included={true} />
                    ))
                  ) : (
                    <div className="text-sm text-foreground/70">No included listings.</div>
                  )}
                </CardContent>
              </Card>

              <Card className="shadow-none">
                <CardHeader>
                  <CardTitle className="text-base">Excluded listings</CardTitle>
                  <CardDescription className="text-sm">
                    Filtered out due to mismatch.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {analysis.relevance.excluded.length ? (
                    analysis.relevance.excluded.map((l) => (
                      <ListingCard key={l.normalized_listing_id} listing={l} included={false} />
                    ))
                  ) : (
                    <div className="text-sm text-foreground/70">No excluded listings.</div>
                  )}
                </CardContent>
              </Card>
            </div>
          ) : (
            <Card className="shadow-none">
              <CardHeader>
                <CardTitle className="text-base">Relevance evidence</CardTitle>
                <CardDescription className="text-sm">
                  Available once the worker finishes scoring.
                </CardDescription>
              </CardHeader>
            </Card>
          )}
        </div>
      ) : null}
    </div>
  );
}

