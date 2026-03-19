"use client";

import * as React from "react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

import type { ListingRelevance, MatchTier } from "@/lib/analyses";

function tierBadgeProps(tier: MatchTier) {
  if (tier === "exact_match") {
    return { className: "border-foreground/15 bg-foreground/5", text: "Exact" };
  }
  if (tier === "near_match") {
    return { className: "border-foreground/15 bg-foreground/5", text: "Near" };
  }
  if (tier === "weak_match") {
    return { className: "border-foreground/15 bg-foreground/5", text: "Weak" };
  }
  return { className: "border-red-200 bg-red-50 text-red-700", text: "Rejected" };
}

export function ListingCard({
  listing,
  included,
}: {
  listing: ListingRelevance;
  included: boolean;
}) {
  const badge = tierBadgeProps(listing.match_tier);

  return (
    <Card
      className={[
        "shadow-none",
        included ? "border-foreground/10 bg-white" : "border-red-200/60 bg-white",
      ].join(" ")}
    >
      <div className="p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge className={included ? "border-foreground/15 bg-foreground/5" : "border-red-200 bg-red-50 text-red-700"}>
                {listing.source}
              </Badge>
              <Badge className={badge.className}>
                {badge.text}
              </Badge>
              <Badge className="border-foreground/15 bg-foreground/0">
                {(listing.relevance_score * 100).toFixed(0)}%
              </Badge>
            </div>
            <div className="mt-3 truncate text-sm font-semibold">{listing.title}</div>
            <div className="mt-1 text-xs text-foreground/70">
              {listing.price_try ? `Price: TRY ${listing.price_try}` : "Price: n/a"}
            </div>
          </div>

          <div className="shrink-0">
            <div
              className={[
                "text-xs font-medium",
                included ? "text-foreground/80" : "text-red-700",
              ].join(" ")}
            >
              {included ? "Included" : "Excluded"}
            </div>
          </div>
        </div>

        <div className="mt-3">
          <div className="text-xs font-semibold">
            {included ? "Why it matched" : "What mismatched"}
          </div>
          <div className="mt-1 space-y-1 text-xs text-foreground/70">
            {(included ? listing.explanation.why_matched : listing.explanation.what_mismatched)
              .slice(0, 3)
              .map((line, idx) => (
                <div key={idx}>- {line}</div>
              ))}
          </div>
        </div>
      </div>
    </Card>
  );
}

