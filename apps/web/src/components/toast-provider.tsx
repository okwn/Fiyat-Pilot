"use client";

import * as React from "react";

type ToastKind = "success" | "error" | "info";

type Toast = {
  id: string;
  kind: ToastKind;
  title: string;
  message?: string;
};

type ToastContextValue = {
  toast: (t: { kind: ToastKind; title: string; message?: string }) => void;
};

const ToastContext = React.createContext<ToastContextValue | null>(null);

function uid() {
  return Math.random().toString(16).slice(2);
}

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = React.useState<Toast[]>([]);

  const toast = React.useCallback((t: { kind: ToastKind; title: string; message?: string }) => {
    const id = uid();
    const toastItem: Toast = { id, ...t };
    setToasts((prev) => [...prev, toastItem]);

    window.setTimeout(() => {
      setToasts((prev) => prev.filter((x) => x.id !== id));
    }, 4000);
  }, []);

  return (
    <ToastContext.Provider value={{ toast }}>
      {children}
      <div className="pointer-events-none fixed right-4 top-16 z-[60] flex w-[320px] flex-col gap-2">
        {toasts.map((t) => {
          const border =
            t.kind === "success"
              ? "border-foreground/15 bg-foreground/5"
              : t.kind === "error"
                ? "border-red-200 bg-red-50"
                : "border-foreground/15 bg-foreground/5";

          const text =
            t.kind === "error"
              ? "text-red-700"
              : "text-foreground";

          return (
            <div
              key={t.id}
              className={`pointer-events-auto rounded-lg border p-3 shadow-sm ${border}`}
              role="status"
              aria-live="polite"
            >
              <div className={`text-sm font-semibold ${text}`}>{t.title}</div>
              {t.message ? (
                <div className="mt-1 text-xs text-foreground/70">{t.message}</div>
              ) : null}
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = React.useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToast must be used within ToastProvider");
  }
  return ctx;
}

