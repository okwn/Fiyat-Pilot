export function getApiBaseUrl() {
  // In scaffold mode, we only rely on NEXT_PUBLIC_API_BASE_URL.
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
}

