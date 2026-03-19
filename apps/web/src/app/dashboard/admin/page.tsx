"use client";

import * as React from "react";

import { adminApi, type AdminErrorLogRow, type AdminRecentAnalysisRuns, type ConnectorHealthRow, type JobQueueStatus } from "@/lib/admin";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

function SectionSkeleton() {
  return (
    <Card className="shadow-none">
      <CardHeader className="p-4">
        <div className="flex items-center justify-between gap-3">
          <Skeleton className="h-4 w-[180px]" />
          <Skeleton className="h-4 w-[70px]" />
        </div>
        <Skeleton className="mt-3 h-3 w-[260px]" />
      </CardHeader>
      <CardContent className="p-4">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="mt-2 h-4 w-2/3" />
      </CardContent>
    </Card>
  );
}

export default function AdminPage() {
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const [connectorHealth, setConnectorHealth] = React.useState<ConnectorHealthRow[] | null>(null);
  const [jobQueue, setJobQueue] = React.useState<JobQueueStatus | null>(null);
  const [recentRuns, setRecentRuns] = React.useState<AdminRecentAnalysisRuns[] | null>(null);
  const [errorLogs, setErrorLogs] = React.useState<AdminErrorLogRow[] | null>(null);

  React.useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [ch, jq, rr, el] = await Promise.all([
          adminApi.connectorHealth(),
          adminApi.jobQueue(),
          adminApi.recentAnalysisRuns(10),
          adminApi.errorLogs(20)
        ]);
        if (cancelled) return;
        setConnectorHealth(ch);
        setJobQueue(jq);
        setRecentRuns(rr);
        setErrorLogs(el);
      } catch (e) {
        if (cancelled) return;
        setError(e instanceof Error ? e.message : "Failed to load admin data.");
      } finally {
        if (!cancelled) setLoading(false);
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
          <h1 className="text-2xl font-semibold">Operational admin</h1>
          <p className="text-sm text-foreground/70">
            Connector health, queue status, recent runs, and error logs.
          </p>
        </div>
        <Button
          variant="outline"
          onClick={() => {
            window.location.reload();
          }}
        >
          Refresh
        </Button>
      </div>

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2">
          <SectionSkeleton />
          <SectionSkeleton />
        </div>
      ) : null}

      {error ? (
        <Card className="border-red-200 bg-red-50/60 shadow-none">
          <CardHeader>
            <CardTitle className="text-base">Admin access failed</CardTitle>
            <CardDescription className="text-sm">{error}</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-foreground/70">
              Check your admin credentials (Basic Auth) and that the API is reachable from the browser.
            </p>
          </CardContent>
        </Card>
      ) : null}

      {!loading && !error ? (
        <div className="grid gap-4 md:grid-cols-2">
          <Card className="shadow-none">
            <CardHeader className="p-4">
              <CardTitle className="text-base">Connector health</CardTitle>
              <CardDescription className="text-sm">
                Circuit breaker state per source.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-4">
              <div className="grid gap-3">
                {(connectorHealth ?? []).map((row) => (
                  <div key={row.source} className="rounded-lg border border-foreground/10 p-3">
                    <div className="flex items-center justify-between gap-3">
                      <Badge className="border-foreground/15 bg-foreground/5">
                        {row.source}
                      </Badge>
                      <Badge className={row.circuit_breaker_disabled ? "border-red-200 bg-red-50 text-red-700" : "border-foreground/15 bg-foreground/5"}>
                        {row.circuit_breaker_disabled ? "Disabled" : "Active"}
                      </Badge>
                    </div>
                    <div className="mt-2 text-xs text-foreground/70">
                      failures: {row.failures} • env_enabled: {String(row.env_enabled)}
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card className="shadow-none">
            <CardHeader className="p-4">
              <CardTitle className="text-base">Job queue</CardTitle>
              <CardDescription className="text-sm">
                Pending analyses and dead-letter queue.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-4">
              {jobQueue ? (
                <div className="space-y-3">
                  <div className="rounded-lg border border-foreground/10 p-3">
                    <div className="text-xs font-semibold text-foreground/70">Queue</div>
                    <div className="mt-1 text-sm font-semibold">{jobQueue.queue_name}</div>
                    <div className="mt-1 text-xs text-foreground/70">
                      length: {jobQueue.queue_length}
                    </div>
                  </div>
                  <div className="rounded-lg border border-foreground/10 p-3">
                    <div className="text-xs font-semibold text-foreground/70">Dead-letter</div>
                    <div className="mt-1 text-sm font-semibold">{jobQueue.dead_letter_queue_name}</div>
                    <div className="mt-1 text-xs text-foreground/70">
                      length: {jobQueue.dead_letter_queue_length}
                    </div>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-foreground/70">No data.</p>
              )}
            </CardContent>
          </Card>

          <Card className="shadow-none md:col-span-2">
            <CardHeader className="p-4">
              <CardTitle className="text-base">Recent analysis runs</CardTitle>
              <CardDescription className="text-sm">
                Last runs ordered by creation time.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-4">
              {(recentRuns ?? []).length ? (
                <div className="grid gap-3 md:grid-cols-2">
                  {(recentRuns ?? []).map((run) => (
                    <div key={run.id} className="rounded-lg border border-foreground/10 p-3">
                      <div className="flex items-center justify-between gap-3">
                        <Badge className="border-foreground/15 bg-foreground/5">
                          {run.status.replaceAll("_", " ")}
                        </Badge>
                        {run.included_count !== undefined ? (
                          <Badge className="border-foreground/15 bg-foreground/0">
                            In: {run.included_count}
                          </Badge>
                        ) : null}
                      </div>
                      <div className="mt-2 text-xs text-foreground/70">
                        {new Date(run.created_at).toLocaleString()}
                      </div>
                      {run.result ? (
                        <div className="mt-2 grid gap-1">
                          <div className="text-sm font-semibold">
                            Market: TRY {run.result.market_price}
                          </div>
                        </div>
                      ) : (
                        <div className="mt-2 text-sm text-foreground/70">No result yet.</div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-foreground/70">No analyses yet.</p>
              )}
            </CardContent>
          </Card>

          <Card className="shadow-none md:col-span-2">
            <CardHeader className="p-4">
              <CardTitle className="text-base">Error logs</CardTitle>
              <CardDescription className="text-sm">
                Failed job attempts and dead-letter entries.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-4">
              {(errorLogs ?? []).length ? (
                <div className="grid gap-3">
                  {(errorLogs ?? []).map((row) => (
                    <div key={row.id} className="rounded-lg border border-foreground/10 p-3">
                      <div className="flex items-center justify-between gap-3">
                        <Badge className={row.type === "dead_letter" ? "border-red-200 bg-red-50 text-red-700" : "border-foreground/15 bg-foreground/5"}>
                          {row.type.replaceAll("_", " ")}
                        </Badge>
                        <Badge className="border-foreground/15 bg-foreground/0">
                          attempt {row.job_attempt}
                        </Badge>
                      </div>
                      <div className="mt-2 text-xs text-foreground/70">
                        analysis_id: {row.analysis_id}
                        {row.stage ? ` • stage: ${row.stage}` : ""}
                      </div>
                      <div className="mt-2 text-sm font-medium">{row.error_message}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-foreground/70">No errors recorded.</p>
              )}
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}

