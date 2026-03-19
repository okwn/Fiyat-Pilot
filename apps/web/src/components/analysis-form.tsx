"use client";

import * as React from "react";
import { useForm } from "react-hook-form";
import { Controller } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";

import { Button } from "./ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./ui/card";
import { Input } from "./ui/input";
import { Label } from "./ui/label";
import { Textarea } from "./ui/textarea";

import type { AnalysisCreateRequest, AnalysisCreateResponse, StorageType } from "@/lib/analyses";
import { createAnalysis } from "@/lib/analyses";
import { useToast } from "@/components/toast-provider";

const storageTypeOptions: StorageType[] = ["ssd", "hdd", "other"];

const schema = z.object({
  category: z.string().min(2).max(60),
  brand: z.string().min(2).max(80),
  model: z.string().min(1).max(80),

  cpu: z.string().min(2).max(120),
  gpu: z.string().min(2).max(120),

  ram_gb: z.number().int().min(1).max(512),
  storage_gb: z.number().int().min(1).max(8192),
  storage_type: z.enum(storageTypeOptions),

  cosmetic_score: z.number().min(0).max(10),
  battery_health: z.number().min(0).max(100),

  warranty: z.boolean(),
  invoice: z.boolean(),
  box: z.boolean(),

  city: z.string().min(2).max(80),

  issue_notes: z
    .string()
    .max(2000)
    .optional()
    .or(z.literal("")),
  free_text_description: z
    .string()
    .max(4000)
    .optional()
    .or(z.literal("")),
});

type FormValues = z.infer<typeof schema>;

function normalizeOptionalText(value: string | undefined) {
  const v = (value ?? "").trim();
  return v.length ? v : undefined;
}

export function AnalysisForm() {
  const router = useRouter();
  const { toast } = useToast();
  const [submitError, setSubmitError] = React.useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      category: "",
      brand: "",
      model: "",
      cpu: "",
      gpu: "",
      ram_gb: 16,
      storage_gb: 512,
      storage_type: "ssd",
      cosmetic_score: 7,
      battery_health: 85,
      warranty: false,
      invoice: false,
      box: false,
      city: "",
      issue_notes: "",
      free_text_description: ""
    },
  });

  async function onSubmit(values: FormValues) {
    setSubmitError(null);
    setIsSubmitting(true);
    try {
      const payload: AnalysisCreateRequest = {
        ...values,
        issue_notes: normalizeOptionalText(values.issue_notes),
        free_text_description: normalizeOptionalText(values.free_text_description),
      } as AnalysisCreateRequest;

      const created: AnalysisCreateResponse = await createAnalysis(payload);
      toast({
        kind: "success",
        title: "Analysis queued",
        message: `Request saved and worker processing started.`,
      });
      router.push(`/dashboard/analyses/${created.id}`);
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Request failed.";
      setSubmitError(msg);
      toast({ kind: "error", title: "Could not create analysis", message: msg });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Card className="shadow-sm">
      <CardHeader>
        <CardTitle>New analysis</CardTitle>
        <CardDescription>
          Provide specs + condition. We’ll enqueue your request and return a pricing recommendation.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <form className="grid gap-5" onSubmit={form.handleSubmit(onSubmit)}>
          <section className="grid gap-4 md:grid-cols-3">
            <div className="grid gap-2 md:col-span-1">
              <Label htmlFor="category">Category</Label>
              <Input id="category" placeholder="e.g., Laptop" {...form.register("category")} />
              {form.formState.errors.category ? (
                <p className="text-sm text-red-600">{form.formState.errors.category.message}</p>
              ) : null}
            </div>
            <div className="grid gap-2">
              <Label htmlFor="brand">Brand</Label>
              <Input id="brand" placeholder="e.g., Apple" {...form.register("brand")} />
              {form.formState.errors.brand ? (
                <p className="text-sm text-red-600">{form.formState.errors.brand.message}</p>
              ) : null}
            </div>
            <div className="grid gap-2">
              <Label htmlFor="model">Model</Label>
              <Input id="model" placeholder="e.g., MacBook Pro 14" {...form.register("model")} />
              {form.formState.errors.model ? (
                <p className="text-sm text-red-600">{form.formState.errors.model.message}</p>
              ) : null}
            </div>
          </section>

          <section className="grid gap-4 md:grid-cols-3">
            <div className="grid gap-2 md:col-span-1">
              <Label htmlFor="cpu">CPU</Label>
              <Input id="cpu" placeholder="e.g., i7-12700H" {...form.register("cpu")} />
              {form.formState.errors.cpu ? (
                <p className="text-sm text-red-600">{form.formState.errors.cpu.message}</p>
              ) : null}
            </div>
            <div className="grid gap-2 md:col-span-1">
              <Label htmlFor="gpu">GPU</Label>
              <Input id="gpu" placeholder="e.g., RTX 3050" {...form.register("gpu")} />
              {form.formState.errors.gpu ? (
                <p className="text-sm text-red-600">{form.formState.errors.gpu.message}</p>
              ) : null}
            </div>
            <div className="grid gap-2 md:col-span-1">
              <Label htmlFor="city">City</Label>
              <Input id="city" placeholder="e.g., Istanbul" {...form.register("city")} />
              {form.formState.errors.city ? (
                <p className="text-sm text-red-600">{form.formState.errors.city.message}</p>
              ) : null}
            </div>
          </section>

          <section className="grid gap-4 md:grid-cols-3">
            <div className="grid gap-2">
              <Label htmlFor="ram_gb">RAM (GB)</Label>
              <Input
                id="ram_gb"
                type="number"
                min={1}
                max={512}
                step={1}
                {...form.register("ram_gb", { valueAsNumber: true })}
              />
              {form.formState.errors.ram_gb ? (
                <p className="text-sm text-red-600">{form.formState.errors.ram_gb.message}</p>
              ) : null}
            </div>
            <div className="grid gap-2">
              <Label htmlFor="storage_gb">Storage (GB)</Label>
              <Input
                id="storage_gb"
                type="number"
                min={1}
                max={8192}
                step={1}
                {...form.register("storage_gb", { valueAsNumber: true })}
              />
              {form.formState.errors.storage_gb ? (
                <p className="text-sm text-red-600">{form.formState.errors.storage_gb.message}</p>
              ) : null}
            </div>
            <div className="grid gap-2">
              <Label htmlFor="storage_type">Storage type</Label>
              <select
                id="storage_type"
                className="h-10 w-full rounded-md border border-foreground/20 bg-white px-3 text-sm outline-none ring-offset-background focus-visible:ring-2 focus-visible:ring-foreground focus-visible:ring-offset-2"
                {...form.register("storage_type")}
              >
                {storageTypeOptions.map((opt) => (
                  <option key={opt} value={opt}>
                    {opt.toUpperCase()}
                  </option>
                ))}
              </select>
              {form.formState.errors.storage_type ? (
                <p className="text-sm text-red-600">{form.formState.errors.storage_type.message}</p>
              ) : null}
            </div>
          </section>

          <section className="grid gap-4 md:grid-cols-3">
            <div className="grid gap-2">
              <Label htmlFor="cosmetic_score">Cosmetic score (0-10)</Label>
              <Input
                id="cosmetic_score"
                type="number"
                min={0}
                max={10}
                step={0.1}
                {...form.register("cosmetic_score", { valueAsNumber: true })}
              />
              {form.formState.errors.cosmetic_score ? (
                <p className="text-sm text-red-600">{form.formState.errors.cosmetic_score.message}</p>
              ) : null}
            </div>
            <div className="grid gap-2 md:col-span-2">
              <Label htmlFor="battery_health">Battery health (%)</Label>
              <Input
                id="battery_health"
                type="number"
                min={0}
                max={100}
                step={1}
                {...form.register("battery_health", { valueAsNumber: true })}
              />
              {form.formState.errors.battery_health ? (
                <p className="text-sm text-red-600">{form.formState.errors.battery_health.message}</p>
              ) : null}
            </div>
          </section>

          <section className="grid gap-3 md:grid-cols-3">
            <div className="flex items-center gap-3 md:col-span-1">
              <Controller
                name="warranty"
                control={form.control}
                render={({ field }) => (
                  <input
                    type="checkbox"
                    className="h-4 w-4 rounded border-foreground/30"
                    checked={field.value}
                    onChange={(e) => field.onChange(e.target.checked)}
                  />
                )}
              />
              <div>
                <Label htmlFor="warranty">Warranty</Label>
                <p className="text-xs text-foreground/70">If applicable</p>
              </div>
            </div>
            <div className="flex items-center gap-3 md:col-span-1">
              <Controller
                name="invoice"
                control={form.control}
                render={({ field }) => (
                  <input
                    type="checkbox"
                    className="h-4 w-4 rounded border-foreground/30"
                    checked={field.value}
                    onChange={(e) => field.onChange(e.target.checked)}
                  />
                )}
              />
              <div>
                <Label htmlFor="invoice">Invoice</Label>
                <p className="text-xs text-foreground/70">Receipt available</p>
              </div>
            </div>
            <div className="flex items-center gap-3 md:col-span-1">
              <Controller
                name="box"
                control={form.control}
                render={({ field }) => (
                  <input
                    type="checkbox"
                    className="h-4 w-4 rounded border-foreground/30"
                    checked={field.value}
                    onChange={(e) => field.onChange(e.target.checked)}
                  />
                )}
              />
              <div>
                <Label htmlFor="box">Original box</Label>
                <p className="text-xs text-foreground/70">Helps with “clean” listing</p>
              </div>
            </div>
          </section>

          <section className="grid gap-4 md:grid-cols-2">
            <div className="grid gap-2">
              <Label htmlFor="issue_notes">Issue notes (optional)</Label>
              <Textarea
                id="issue_notes"
                placeholder="Known defects, missing parts, or issues..."
                {...form.register("issue_notes")}
              />
              {form.formState.errors.issue_notes ? (
                <p className="text-sm text-red-600">{form.formState.errors.issue_notes.message}</p>
              ) : null}
            </div>
            <div className="grid gap-2">
              <Label htmlFor="free_text_description">Free text (optional)</Label>
              <Textarea
                id="free_text_description"
                placeholder="Anything else buyers should know..."
                {...form.register("free_text_description")}
              />
              {form.formState.errors.free_text_description ? (
                <p className="text-sm text-red-600">{form.formState.errors.free_text_description.message}</p>
              ) : null}
            </div>
          </section>

          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" disabled={isSubmitting} className="min-w-[220px]">
              {isSubmitting ? "Creating analysis..." : "Create analysis"}
            </Button>
            {submitError ? (
              <div className="rounded-lg border border-red-200 bg-red-50 p-3">
                <p className="text-sm font-medium text-red-700">Request failed</p>
                <p className="mt-1 text-sm text-red-700/90">{submitError}</p>
              </div>
            ) : null}
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

