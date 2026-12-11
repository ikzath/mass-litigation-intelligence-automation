import type {
  AskResponse,
  CaseDetail,
  CaseSummary,
  DashboardStats,
  GraphData,
  Meta,
} from "../types";

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function j<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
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
    const res = await fetch(`${BASE}/api/upload`, { method: "POST", body: form });
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
    return res.json();
  },
};
