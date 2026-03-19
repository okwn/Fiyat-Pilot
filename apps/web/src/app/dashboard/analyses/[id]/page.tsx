"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ListingCard } from "@/components/listing-card";
import { formatTryAmount, getAnalysis, type AnalysisGetResponse, type AnalysisStatus } from "@/lib/analyses";

const steps: { status: AnalysisStatus; label: string }[] = [
  { status: "queued", label: "Queued" },
  { status: "collecting_listings", label: "Collecting listings" },
  { status: "normalizing", label: "Normalizing" },
  { status: "scoring", label: "Scoring" },
];

function StatusBadge({ status }: { status: AnalysisStatus }) {
  let cls = "border-foreground/15 bg-foreground/5";
  if (status === "failed") cls = "border-red-200 bg-red-50 text-red-700";
  if (status === "completed") cls = "border-foreground/15 bg-foreground/5";
  return (
    <div className="inline-flex items-center gap-2">
      <Badge className={cls}>{status.replaceAll("_", " ")}</Badge>
    </div>
  );
}

export default function AnalysisResultPage() {
  const params = useParams<{ id: string }>();
  const analysisId = params.id;

  const [analysis, setAnalysis] = React.useState<AnalysisGetResponse | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [isPolling, setIsPolling] = React.useState(true);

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
          setIsPolling(false);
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

  const status = analysis?.status;
  const currentStepIndex = status
    ? status === "completed"
      ? steps.length
      : steps.findIndex((x) => x.status === status)
    : -1;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold">Analysis</h1>
          <p className="text-sm text-foreground/70">
            {analysisId ? (
              <>
                ID: <span className="font-mono text-xs">{analysisId}</span>
              </>
            ) : (
              "Loading..."
            )}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {status ? <StatusBadge status={status} /> : <Badge>Loading</Badge>}
          {analysis?.status === "completed" ? (
            <Button asChild={true} variant="outline">
              <Link href={`/dashboard/analyses/${analysisId}/details`}>View details</Link>
            </Button>
          ) : null}
        </div>
      </div>

      <Card className="shadow-sm">
        <CardHeader>
          <CardTitle>{analysis?.status === "completed" ? "Result ready" : "Analysis in progress"}</CardTitle>
          <CardDescription>
            {analysis?.status === "completed"
              ? "Your price recommendation has been computed (deterministic pricing engine)."
              : analysis?.status === "failed"
                ? "Something went wrong while processing your request."
                : "We’re processing your request. This takes a few seconds."}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          {error ? (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3">
              <p className="text-sm font-medium text-red-700">Fetch error</p>
              <p className="mt-1 text-sm text-red-700/90">{error}</p>
            </div>
          ) : null}

          {analysis?.status === "failed" ? (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3">
              <p className="text-sm font-medium text-red-700">Analysis failed</p>
              <p className="mt-1 text-sm text-red-700/90">{analysis.error_message ?? "Unknown error"}</p>
            </div>
          ) : null}

          <div className="grid gap-3">
            <div className="text-sm font-semibold">Pipeline</div>
            <div className="grid gap-2 md:grid-cols-2">
              {steps.map((s) => {
                const stepIndex = steps.findIndex((x) => x.status === s.status);
                const isDone = currentStepIndex >= stepIndex && currentStepIndex !== -1;
                const isActive = status ? status === s.status : false;
                return (
                  <div
                    key={s.status}
                    className={[
                      "rounded-lg border p-3",
                      isDone ? "border-foreground/15 bg-foreground/5" : "border-foreground/10 bg-white",
                      isActive ? "ring-2 ring-foreground/20" : "",
                    ].join(" ")}
                  >
                    <div className="flex items-center justify-between gap-3">
                      <div className="text-sm font-medium">{s.label}</div>
                      {isDone ? <span className="text-xs text-foreground/70">Done</span> : <span className="text-xs text-foreground/50">…</span>}
                    </div>
                  </div>
                );
              })}
              <div
                className={[
                  "rounded-lg border p-3",
                  status === "completed" ? "border-foreground/15 bg-foreground/5" : "border-foreground/10 bg-white",
                ].join(" ")}
              >
                <div className="flex items-center justify-between gap-3">
                  <div className="text-sm font-medium">Completed</div>
                  {status === "completed" ? (
                    <span className="text-xs text-foreground/70">Ready</span>
                  ) : (
                    <span className="text-xs text-foreground/50">Waiting</span>
                  )}
                </div>
              </div>
            </div>
            {isPolling && status && status !== "completed" && status !== "failed" ? (
              <p className="text-xs text-foreground/70">Polling updates…</p>
            ) : null}
          </div>

          {analysis?.status === "completed" && analysis.result ? (
            <div className="space-y-5">
              <div className="grid gap-3 md:grid-cols-3">
                <div className="rounded-xl border border-foreground/10 bg-white p-4">
                  <div className="text-sm font-semibold">Quick sale price</div>
                  <div className="mt-2 text-2xl font-semibold">{formatTryAmount(analysis.result.quick_sale_price)}</div>
                </div>
                <div className="rounded-xl border border-foreground/10 bg-white p-4">
                  <div className="text-sm font-semibold">Market price</div>
                  <div className="mt-2 text-2xl font-semibold">{formatTryAmount(analysis.result.market_price)}</div>
                </div>
                <div className="rounded-xl border border-foreground/10 bg-white p-4">
                  <div className="text-sm font-semibold">Premium price</div>
                  <div className="mt-2 text-2xl font-semibold">{formatTryAmount(analysis.result.premium_price)}</div>
                </div>
              </div>

              <div className="rounded-xl border border-foreground/10 bg-white p-4">
                <div className="flex items-center justify-between gap-3">
                  <div className="text-sm font-semibold">Confidence score</div>
                  <div className="text-sm text-foreground/70">
                    {(analysis.result.confidence_score * 100).toFixed(0)}%
                  </div>
                </div>
                <p className="mt-3 text-sm text-foreground/70">
                  Confidence reflects deterministic match + pricing evidence quality (no ML in this phase).
                </p>
              </div>

              <div className="rounded-xl border border-foreground/10 bg-white p-4">
                <div className="text-sm font-semibold">Suggested net selling price</div>
                <div className="mt-2 text-2xl font-semibold">{formatTryAmount(analysis.result.suggested_net_price)}</div>
                <p className="mt-3 text-sm text-foreground/70">
                  Estimated after a fixed marketplace fee (scaffold fee model).
                </p>
              </div>

              <div className="rounded-xl border border-foreground/10 bg-white p-4">
                <div className="text-sm font-semibold">Explanation</div>
                <div className="mt-2 whitespace-pre-wrap text-sm text-foreground/80">
                  {analysis.result.explanation}
                </div>
              </div>

              {analysis.relevance ? (
                <div className="space-y-5">
                  <div className="grid gap-4 md:grid-cols-2">
                    <div className="rounded-xl border border-foreground/10 bg-white p-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="text-sm font-semibold">
                          Included listings
                        </div>
                        <Badge className="border-foreground/15 bg-foreground/5">
                          {analysis.relevance.included.length}
                        </Badge>
                      </div>
                      <div className="mt-3 grid gap-3">
                        {analysis.relevance.included.slice(0, 3).map((l) => (
                          <ListingCard
                            key={l.normalized_listing_id}
                            listing={l}
                            included={true}
                          />
                        ))}
                        {analysis.relevance.included.length === 0 ? (
                          <p className="text-sm text-foreground/70">
                            No included listings yet.
                          </p>
                        ) : null}
                      </div>
                    </div>

                    <div className="rounded-xl border border-foreground/10 bg-white p-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="text-sm font-semibold">
                          Excluded listings
                        </div>
                        <Badge className="border-red-200 bg-red-50 text-red-700">
                          {analysis.relevance.excluded.length}
                        </Badge>
                      </div>
                      <div className="mt-3 grid gap-3">
                        {analysis.relevance.excluded.slice(0, 3).map((l) => (
                          <ListingCard
                            key={l.normalized_listing_id}
                            listing={l}
                            included={false}
                          />
                        ))}
                        {analysis.relevance.excluded.length === 0 ? (
                          <p className="text-sm text-foreground/70">
                            No excluded listings.
                          </p>
                        ) : null}
                      </div>
                    </div>
                  </div>

                  <p className="text-xs text-foreground/70">
                    Scoring is deterministic (no ML) for auditability. See full evidence in Details.
                  </p>
                </div>
              ) : null}
            </div>
          ) : null}
        </CardContent>
      </Card>

      {/* result */}
    </div>
  );
}

