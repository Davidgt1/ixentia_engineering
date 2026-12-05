function csrfToken(): string {
  const part = document.cookie.split("; ").find((item) => item.startsWith("csrf_token="));
  return part ? decodeURIComponent(part.split("=")[1] ?? "") : "";
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const method = (options.method ?? "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD") {
    headers.set("X-CSRF-Token", csrfToken());
  }
  const response = await fetch(path, { ...options, headers, credentials: "include" });
  if (!response.ok) {
    throw new Error("Solicitud rechazada");
  }
  return (await response.json()) as T;
}

export type Project = {
  id: string;
  code: string;
  name: string;
  status: string;
  revision: string;
};
