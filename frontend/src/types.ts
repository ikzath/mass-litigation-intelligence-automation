export interface CaseSummary {
  id: string;
  created_at: string;
  claimant_name: string | null;
  data_controller: string | null;
  breach_type: string | null;
  incident_date: string | null;
  claimed_damages_eur: number | null;
  merit_score: number | null;
  recommendation: string | null;
  flags: string[];
  llm_source: string;
  review_status: string;
}

export interface CaseDetail extends CaseSummary {
  claimant_email: string | null;
  data_processors: string[];
  data_categories: string[];
  notified_date: string | null;
  jurisdiction: string | null;
  legal_basis: string | null;
  representation: string | null;
  summary: string | null;
  reviewer_note: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  document_count: number;
}

export interface Named {
  name: string;
  count: number;
}

export interface DashboardStats {
  total_cases: number;
  total_exposure_eur: number;
  avg_merit_score: number;
  by_controller: Named[];
  by_breach_type: Named[];
  by_recommendation: Named[];
  score_histogram: { bucket: string; count: number }[];
  timeline: { month: string; count: number }[];
  flag_counts: Named[];
  by_review_status: Named[];
  pending_review: number;
}

export interface GraphNode {
  id: string;
  label: string;
  type: string;
}

export interface GraphEdge {
  source: string;
  target: string;
  rel_type: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface Citation {
  case_id: string;
  claimant_name: string | null;
  document: string | null;
  page: number | null;
  cited_text: string;
}

export interface AskResponse {
  answer: string;
  citations: Citation[];
  llm_source: string;
  strategy: string;
  matched_entities: string[];
}

export interface Meta {
  llm_enabled: boolean;
  embed_backend: string;
  models: { extract: string; triage: string; rag: string };
  pseudonymize_before_llm: boolean;
}
