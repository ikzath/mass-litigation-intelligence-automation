import { useEffect, useState } from "react";

export function fmtEur(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  return new Intl.NumberFormat("de-DE", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
  }).format(n);
}

export function ScoreBadge({ score }: { score: number | null }) {
  if (score === null) return <span className="muted">—</span>;
  const cls = score >= 65 ? "score-hi" : score >= 42 ? "score-mid" : "score-lo";
  return <span className={`badge ${cls}`}>{score}</span>;
}

export function RecBadge({ rec }: { rec: string | null }) {
  if (!rec) return <span className="muted">—</span>;
  return <span className={`badge ${rec}`}>{rec}</span>;
}

const REVIEW_LABEL: Record<string, string> = {
  pending: "awaiting review",
  accepted: "accepted",
  rejected: "rejected",
  escalated: "escalated",
};

export function ReviewBadge({ status }: { status: string }) {
  const s = status || "pending";
  return <span className={`badge rev-${s}`}>{REVIEW_LABEL[s] || s}</span>;
}

export function Flags({ flags }: { flags: string[] }) {
  if (!flags?.length) return <span className="muted">—</span>;
  return (
    <>
      {flags.map((f) => (
        <span
          key={f}
          className={`chip flag ${f.includes("lapsed") || f.includes("duplicate") ? "danger" : ""}`}
        >
          {f.replace(/_/g, " ")}
        </span>
      ))}
    </>
  );
}

export function Chips({ items }: { items: string[] }) {
  if (!items?.length) return <span className="muted">—</span>;
  return (
    <>
      {items.map((it) => (
        <span key={it} className="chip">
          {it}
        </span>
      ))}
    </>
  );
}

/** Tiny data-fetching hook with loading/error state. */
export function useApi<T>(fn: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    fn()
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError(String(e)))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return { data, error, loading, reload: () => setTick((t) => t + 1) };
}
