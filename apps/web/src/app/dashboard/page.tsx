import { AnalysisForm } from "@/components/analysis-form";
import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold">Price analyses</h1>
          <p className="text-sm text-foreground/70">
            Enter item details. We’ll analyze marketplaces and return a selling price recommendation.
          </p>
        </div>

        <Button asChild={true} variant="outline">
          <Link href="/dashboard/analyses">History</Link>
        </Button>
      </div>

      <AnalysisForm />
    </div>
  );
}

