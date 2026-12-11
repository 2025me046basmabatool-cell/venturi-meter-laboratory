import type { AppConfig, FlowRange, Prediction, Result, RunBody, Shape } from "./types";

const BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ?? "";

export class ApiError extends Error {}

async function request(path: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(BASE + path, init);
  } catch (error) {
    if ((error as Error).name === "AbortError") throw error;
    throw new ApiError("Cannot reach the calculation server. Check your connection and try again.");
  }
  if (!response.ok) {
    let message = "Server error (" + response.status + ").";
    try {
      const body = await response.json();
      if (body?.detail) message = String(body.detail);
    } catch { /* keep default */ }
    throw new ApiError(message);
  }
  return response;
}

const post = (path: string, body: unknown, signal?: AbortSignal) =>
  request(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal });

export const getConfig = async (): Promise<AppConfig> => (await request("/api/config")).json();
export const getTheory = async (): Promise<{ formulas: { name: string; formula: string }[]; limits: string[] }> =>
  (await request("/api/theory")).json();
export const getRange = async (shape: Shape, fluid: string, temperature_c: number): Promise<FlowRange> =>
  (await post("/api/range", { shape, fluid, temperature_c })).json();
export const runExperiment = async (body: RunBody, signal?: AbortSignal): Promise<Result> =>
  (await post("/api/run", body, signal)).json();
export const predictFlow = async (body: RunBody & { h1_mm: number; h4_mm: number; cd: number }): Promise<Prediction> =>
  (await post("/api/predict", body)).json();
export const makeReading = async (body: RunBody) => (await post("/api/reading", body)).json();

export async function download(path: string, body: unknown, fallbackName: string): Promise<void> {
  const response = await post(path, body);
  const blob = await response.blob();
  const match = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") ?? "");
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url; link.download = match?.[1] ?? fallbackName;
  document.body.appendChild(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
