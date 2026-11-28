export class ApiError extends Error { status: number; constructor(m: string, s: number) { super(m); this.status = s; } }

export async function api<T = any>(path: string, opts: RequestInit & { json?: any } = {}): Promise<T> {
  const init: RequestInit = { credentials: "same-origin", ...opts, headers: { ...(opts.headers || {}) } };
  if (opts.json !== undefined) {
    (init.headers as any)["Content-Type"] = "application/json";
    init.body = JSON.stringify(opts.json);
  }
  const res = await fetch(path, init);
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      msg = typeof j.detail === "string" ? j.detail : Array.isArray(j.detail) ? j.detail.map((d: any) => `${(d.loc || []).slice(-1)}: ${d.msg}`).join("; ") : msg;
    } catch {}
    throw new ApiError(msg, res.status);
  }
  const ct = res.headers.get("content-type") || "";
  return (ct.includes("json") ? res.json() : res.text()) as any;
}

export type User = { id: number; email: string; name: string; phone: string; role: "citizen" | "field_worker" | "dept_manager" | "admin"; department?: string | null; department_id?: number | null };
export type Category = { id: number; slug: string; name: string; base_urgency: number };
export type Report = any;

export const STATUS_LABEL: Record<string, string> = { submitted: "Submitted", under_review: "Under review", assigned: "Assigned", in_progress: "In progress", resolved: "Resolved", closed: "Closed", rejected: "Rejected" };
export const STATUSES = Object.keys(STATUS_LABEL);
export const PRIORITIES = ["low", "medium", "high", "critical"];
export const PRIORITY_COLOR: Record<string, string> = { low: "#64748b", medium: "#0891b2", high: "#f59e0b", critical: "#dc2626" };
export const CAT_COLOR: Record<string, string> = { garbage: "#16a34a", road_damage: "#b45309", streetlight: "#eab308", water_leak: "#2563eb", sewage: "#7c3aed", traffic_sign: "#db2777", park: "#059669", other: "#64748b" };
export function roleHome(r: string) { return r === "admin" ? "/admin" : r === "dept_manager" ? "/manager" : r === "field_worker" ? "/worker" : "/dashboard"; }
