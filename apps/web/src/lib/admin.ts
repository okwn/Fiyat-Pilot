import { getApiBaseUrl } from "./api";

export type ConnectorHealthRow = {
  source: string;
  env_enabled: boolean;
  failures: number;
  disabled_until: number | null;
  circuit_breaker_disabled: boolean;
};

export type JobQueueStatus = {
  queue_name: string;
  queue_length: number;
  dead_letter_queue_name: string;
  dead_letter_queue_length: number;
};

export type AdminRecentAnalysisRuns = {
  id: string;
  created_at: string;
  status: string;
  error_message?: string | null;
  result?: unknown;
  included_count?: number | null;
  excluded_count?: number | null;
};

export type AdminErrorLogRow = {
  type: "job_error" | "dead_letter";
  id: string;
  created_at: string;
  analysis_id: string;
  job_attempt: number;
  stage?: string | null;
  error_message: string;
  payload?: unknown;
};

async function adminFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1${path}`, {
    method: "GET",
    headers: { "Content-Type": "application/json" },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Admin request failed (${res.status}). ${text}`);
  }
  return (await res.json()) as T;
}

export const adminApi = {
  connectorHealth: () => adminFetch<ConnectorHealthRow[]>("/admin/connector-health"),
  jobQueue: () => adminFetch<JobQueueStatus>("/admin/job-queue"),
  recentAnalysisRuns: (limit = 20) =>
    adminFetch<AdminRecentAnalysisRuns[]>(
      `/admin/recent-analysis-runs?limit=${encodeURIComponent(String(limit))}`
    ),
  errorLogs: (limit = 30) =>
    adminFetch<AdminErrorLogRow[]>(`/admin/error-logs?limit=${encodeURIComponent(String(limit))}`),
};

