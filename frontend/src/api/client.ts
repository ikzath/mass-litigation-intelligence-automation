import type {
  AskResponse,
  CaseDetail,
  CaseSummary,
  DashboardStats,
  GraphData,
  Meta,
} from "../types";

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

/* ------------------------------------------------------------------ *
 * Cold-start tracking.
 *
 * The backend runs on Render's free tier, which sleeps after ~15 min idle
 * and takes up to ~50 s to wake. We track in-flight requests and whether
 * the server has answered recently, so the UI can show a wake-up notice
 * only when a slow request is likely a cold start (not just a slow LLM call).
 * ------------------------------------------------------------------ */

/** Render sleeps after 15 min idle; treat the server as awake for a bit less. */
const AWAKE_WINDOW_MS = 12 * 60 * 1000;
/** Retries while the server is waking (gateway errors / network failures). */
const WAKE_RETRIES = 8;
const WAKE_RETRY_DELAY_MS = 5000;

let lastOkAt = 0;
let inFlight = 0;
let oldestStart: number | null = null;
const starts = new Set<number>();
const listeners = new Set<() => void>();

function notify() {
  listeners.forEach((l) => l());
}

export function subscribeServerStatus(fn: () => void): () => void {
  listeners.add(fn);
  return () => {
    listeners.delete(fn);
  };
}

/** Start time of the oldest pending request, if the server isn't known to be awake. */
export function pendingColdStartSince(): number | null {
  if (inFlight === 0) return null;
  if (Date.now() - lastOkAt < AWAKE_WINDOW_MS) return null;
  return oldestStart;
}

function begin(): number {
  const t = Date.now() + Math.random(); // unique key per request
  starts.add(t);
  inFlight++;
  oldestStart = Math.min(...starts);
  notify();
  return t;
}

function end(t: number, ok: boolean) {
  starts.delete(t);
  inFlight--;
  oldestStart = starts.size ? Math.min(...starts) : null;
  if (ok) lastOkAt = Date.now();
  notify();
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** fetch with retries while the server is waking up. */
async function tracked(path: string, init?: RequestInit): Promise<Response> {
  const t = begin();
  let ok = false;
  // Only retry safe reads; never resend uploads, seeds, reviews or deletes.
  const method = (init?.method || "GET").toUpperCase();
  const retries = method === "GET" ? WAKE_RETRIES : 0;
  try {
    for (let attempt = 0; ; attempt++) {
      try {
        const res = await fetch(`${BASE}${path}`, init);
        const waking = [502, 503, 504].includes(res.status);
        if (!waking || attempt >= retries) {
          ok = res.status < 500;
          return res;
        }
      } catch (e) {
        if (attempt >= retries) throw e;
      }
      await sleep(WAKE_RETRY_DELAY_MS);
    }
  } finally {
    end(t, ok);
  }
}

/** Fire-and-forget ping so the server starts waking as soon as the app loads. */
export function warmUp() {
  tracked("/api/meta").catch(() => undefined);
}

async function j<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await tracked(path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json() as Promise<T>;
}

export const api = {
  meta: () => j<Meta>("/api/meta"),
  cases: () => j<CaseSummary[]>("/api/cases"),
  case: (id: string) => j<CaseDetail>(`/api/cases/${id}`),
  deleteCase: (id: string) => j<{ deleted: boolean }>(`/api/cases/${id}`, { method: "DELETE" }),
  review: (id: string, status: string, note: string, reviewer: string) =>
    j<CaseDetail>(`/api/cases/${id}/review`, {
      method: "POST",
      body: JSON.stringify({ status, note: note || null, reviewer }),
    }),
  dashboard: () => j<DashboardStats>("/api/dashboard"),
  graph: (caseId?: string) =>
    j<GraphData>(`/api/graph${caseId ? `?case_id=${caseId}` : ""}`),
  ask: (question: string, top_k = 8) =>
    j<AskResponse>("/api/ask", {
      method: "POST",
      body: JSON.stringify({ question, top_k }),
    }),
  seed: () => j<CaseSummary[]>("/api/seed", { method: "POST" }),
  upload: async (files: FileList): Promise<CaseSummary[]> => {
    const form = new FormData();
    Array.from(files).forEach((f) => form.append("files", f));
    const res = await tracked("/api/upload", { method: "POST", body: form });
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
    return res.json();
  },
};
