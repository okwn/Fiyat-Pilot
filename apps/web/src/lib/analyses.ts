import { getApiBaseUrl } from "./api";

export type StorageType = "ssd" | "hdd" | "other";

export type AnalysisStatus =
  | "queued"
  | "collecting_listings"
  | "normalizing"
  | "scoring"
  | "completed"
  | "failed";

export type AnalysisCreateRequest = {
  category: string;
  brand: string;
  model: string;
  cpu: string;
  gpu: string;
  ram_gb: number;
  storage_gb: number;
  storage_type: StorageType;
  cosmetic_score: number;
  battery_health: number;

  warranty: boolean;
  invoice: boolean;
  box: boolean;

  city: string;
  issue_notes?: string;
  free_text_description?: string;
};

export type AnalysisCreateResponse = {
  id: string;
  status: AnalysisStatus;
};

export type AnalysisResult = {
  quick_sale_price: string;
  market_price: string;
  premium_price: string;
  suggested_net_price: string;
  confidence_score: number;
  explanation: string;
};

export type MatchTier = "exact_match" | "near_match" | "weak_match" | "rejected";

export type ListingRelevanceExplanation = {
  why_matched: string[];
  what_mismatched: string[];
};

export type ListingRelevance = {
  normalized_listing_id: string;
  source: string;
  source_url: string;
  title: string;
  price_try?: string | null;
  relevance_score: number;
  match_tier: MatchTier;
  explanation: ListingRelevanceExplanation;
};

export type AnalysisRelevance = {
  included: ListingRelevance[];
  excluded: ListingRelevance[];
};

export type AnalysisGetResponse = {
  id: string;
  status: AnalysisStatus;
  created_at?: string | null;
  error_message?: string | null;
  result?: AnalysisResult | null;
  relevance?: AnalysisRelevance | null;
  request?: AnalysisCreateRequest | null;
};

export type AnalysisListItem = {
  id: string;
  created_at: string;
  status: AnalysisStatus;
  error_message?: string | null;
  result?: AnalysisResult | null;
  included_count?: number | null;
  excluded_count?: number | null;
};

export async function createAnalysis(
  payload: AnalysisCreateRequest
): Promise<AnalysisCreateResponse> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/analyses`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const text = await res.text().catch(() => "");
    const msg =
      body?.detail?.[0]?.msg ??
      body?.detail ??
      (typeof body === "string" ? body : null) ??
      (text ? text : null) ??
      "Unknown error";
    throw new Error(`Create analysis failed (${res.status}). ${Array.isArray(msg) ? msg.join(", ") : msg}`);
  }

  return (await res.json()) as AnalysisCreateResponse;
}

export async function getAnalysis(id: string): Promise<AnalysisGetResponse> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/analyses/${id}`);
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const text = await res.text().catch(() => "");
    const msg =
      body?.detail?.[0]?.msg ??
      body?.detail ??
      (typeof body === "string" ? body : null) ??
      (text ? text : null) ??
      "Unknown error";
    throw new Error(`Get analysis failed (${res.status}). ${Array.isArray(msg) ? msg.join(", ") : msg}`);
  }
  return (await res.json()) as AnalysisGetResponse;
}

export async function listAnalyses(params?: {
  limit?: number;
  offset?: number;
}): Promise<AnalysisListItem[]> {
  const limit = params?.limit ?? 20;
  const offset = params?.offset ?? 0;
  const url = new URL(`${getApiBaseUrl()}/api/v1/analyses`);
  url.searchParams.set("limit", String(limit));
  url.searchParams.set("offset", String(offset));

  const res = await fetch(url.toString());
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`List analyses failed (${res.status}). ${text}`);
  }
  return (await res.json()) as AnalysisListItem[];
}

export function formatTryAmount(amount: string) {
  // amounts are decimal strings from the backend serializer.
  return `TRY ${amount}`;
}

