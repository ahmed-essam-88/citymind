"use client";
import { STATUS_LABEL, PRIORITY_COLOR } from "@/lib/api";
export function StatusBadge({ s }: { s: string }) {
  const c: Record<string, string> = { submitted: "bg-slate-100 text-slate-700", under_review: "bg-indigo-100 text-indigo-700", assigned: "bg-amber-100 text-amber-800", in_progress: "bg-sky-100 text-sky-800", resolved: "bg-emerald-100 text-emerald-800", closed: "bg-emerald-50 text-emerald-700", rejected: "bg-red-100 text-red-700" };
  return <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${c[s] || ""}`}>{STATUS_LABEL[s] || s}</span>;
}
export function PriorityBadge({ p }: { p: string }) {
  return <span className="rounded-full px-2 py-0.5 text-xs font-semibold text-white" style={{ background: PRIORITY_COLOR[p] }}>{p}</span>;
}
export function Stat({ label, value, hint }: { label: string; value: any; hint?: string }) {
  return <div className="card"><div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</div><div className="mt-1 text-3xl font-extrabold text-ink">{value ?? "-"}</div>{hint && <div className="text-xs text-slate-400">{hint}</div>}</div>;
}
export function Err({ e }: { e: string | null }) { return e ? <div role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{e}</div> : null; }
export function Empty({ children }: { children: React.ReactNode }) { return <div className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">{children}</div>; }
