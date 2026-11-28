"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Download } from "lucide-react";
import { api, PRIORITY_COLOR, STATUS_LABEL, STATUSES } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Empty, Err, PriorityBadge, Stat, StatusBadge } from "@/components/ui";

const COLORS = ["#0891b2", "#f59e0b", "#16a34a", "#7c3aed", "#db2777", "#2563eb", "#b45309", "#64748b"];

function useData<T>(path: string | null, deps: any[] = []) {
  const [d, setD] = useState<T | null>(null); const [e, setE] = useState<string | null>(null);
  const load = useCallback(() => { if (path) api<T>(path).then(setD).catch((x) => setE(x.message)); }, [path]);
  useEffect(() => { load(); /* eslint-disable-next-line */ }, [path, ...deps]);
  return { d, e, reload: load };
}

function Overview({ demo }: { demo: string }) {
  const { d: s, e } = useData<any>(`/api/admin/stats?demo=${demo}`);
  if (e) return <Err e={e} />; if (!s) return <p className="text-slate-500">Loading...</p>;
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-5"><Stat label="Total reports" value={s.total} /><Stat label="Open" value={s.open} /><Stat label="Completed" value={s.completed} /><Stat label="Avg resolution" value={s.avg_resolution_hours != null ? `${s.avg_resolution_hours} h` : "-"} /><Stat label="Avg rating" value={s.avg_rating ?? "-"} hint="of 5" /></div>
      {s.total === 0 ? <Empty>No reports yet. Real charts appear as citizens submit reports. (Use Include demo data to preview with fictional records.)</Empty> : (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="card h-72"><h3 className="mb-2 font-bold">Reports by category</h3><ResponsiveContainer><BarChart data={s.by_category}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" tick={{ fontSize: 10 }} interval={0} angle={-15} height={50} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" fill="#0891b2" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div>
          <div className="card h-72"><h3 className="mb-2 font-bold">By status</h3><ResponsiveContainer><PieChart><Pie data={s.by_status.map((x: any) => ({ ...x, name: STATUS_LABEL[x.name] || x.name }))} dataKey="count" nameKey="name" outerRadius={90} label>{s.by_status.map((_: any, i: number) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}</Pie><Legend /><Tooltip /></PieChart></ResponsiveContainer></div>
          <div className="card h-72"><h3 className="mb-2 font-bold">Reports by area</h3><ResponsiveContainer><BarChart data={s.by_area} layout="vertical"><CartesianGrid strokeDasharray="3 3" /><XAxis type="number" allowDecimals={false} /><YAxis type="category" dataKey="name" width={130} tick={{ fontSize: 10 }} /><Tooltip /><Bar dataKey="count" fill="#7c3aed" radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer></div>
          <div className="card h-72"><h3 className="mb-2 font-bold">By priority</h3><ResponsiveContainer><BarChart data={s.by_priority}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" radius={[6, 6, 0, 0]}>{s.by_priority.map((x: any, i: number) => <Cell key={i} fill={PRIORITY_COLOR[x.name]} />)}</Bar></BarChart></ResponsiveContainer></div>
        </div>)}
    </div>
  );
}

function Queue({ demo }: { demo: string }) {
  const { d, e } = useData<any[]>(`/api/admin/priority-queue?demo=${demo}`);
  if (e) return <Err e={e} />; if (!d) return <p>Loading...</p>;
  if (!d.length) return <Empty>No open reports in the queue.</Empty>;
  return <div className="space-y-2">{d.map((r) => <Link key={r.id} href={`/reports/${r.id}`} className="card flex flex-wrap items-center gap-3 hover:border-brand-400"><div className="w-14 text-center"><div className="text-2xl font-extrabold">{r.urgency_score}</div><div className="text-[10px] text-slate-400">score</div></div><div className="min-w-0 flex-1"><div className="font-semibold">#{r.id} {r.title}</div><div className="text-xs text-slate-500">{r.category?.name} · {r.neighborhood || r.address} · {new Date(r.created_at).toLocaleDateString()}</div></div><PriorityBadge p={r.priority} /><StatusBadge s={r.status} /></Link>)}</div>;
}

function AiReview() {
  const { d, e, reload } = useData<any[]>("/api/admin/ai-review-queue");
  const [err, setErr] = useState<string | null>(null);
  const decide = async (id: number, decision: string) => { try { await api(`/api/reports/${id}/ai-review`, { method: "POST", json: { decision } }); reload(); } catch (x: any) { setErr(x.message); } };
  if (e) return <Err e={e} />; if (!d) return <p>Loading...</p>;
  return <div className="space-y-2"><p className="text-sm text-slate-600">AI suggestions are advisory. Approving moves the report to the suggested category and department; rejecting keeps the citizen's choice.</p><Err e={err} />{!d.length && <Empty>Nothing awaiting review.</Empty>}
    {d.map((r) => <div key={r.id} className="card flex flex-wrap items-center gap-3"><div className="min-w-0 flex-1"><Link href={`/reports/${r.id}`} className="font-semibold hover:underline">#{r.id} {r.title}</Link><div className="text-xs text-slate-500">Current: {r.category?.name} · AI suggests: <b>{r.ai.suggested_category}</b> ({r.ai.method})</div></div><button className="btn btn-primary !py-1" onClick={() => decide(r.id, "approved")}>Approve</button><button className="btn btn-ghost !py-1" onClick={() => decide(r.id, "rejected")}>Reject</button></div>)}</div>;
}

function AllReports({ demo }: { demo: string }) {
  const [f, setF] = useState({ status: "", priority: "", q: "" });
  const qs = new URLSearchParams({ demo, limit: "200", ...Object.fromEntries(Object.entries(f).filter(([, v]) => v)) }).toString();
  const { d, e } = useData<any>(`/api/reports?${qs}`);
  return <div className="space-y-3"><div className="flex flex-wrap items-end gap-2">
    <div><label className="label">Search</label><input className="input" value={f.q} onChange={(x) => setF({ ...f, q: x.target.value })} /></div>
    <div><label className="label">Status</label><select className="input" value={f.status} onChange={(x) => setF({ ...f, status: x.target.value })}><option value="">All</option>{STATUSES.map((s) => <option key={s} value={s}>{STATUS_LABEL[s]}</option>)}</select></div>
    <div><label className="label">Priority</label><select className="input" value={f.priority} onChange={(x) => setF({ ...f, priority: x.target.value })}><option value="">All</option>{["low", "medium", "high", "critical"].map((s) => <option key={s}>{s}</option>)}</select></div>
    <a className="btn btn-ghost" href={`/api/admin/export/reports.csv?demo=${demo}${f.status ? `&status=${f.status}` : ""}${f.priority ? `&priority=${f.priority}` : ""}`}><Download size={14} />Export CSV</a></div>
    <Err e={e} />{d && <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="p-2">#</th><th>Title</th><th>Category</th><th>Status</th><th>Priority</th><th>Created</th></tr></thead><tbody>{d.items.map((r: any) => <tr key={r.id} className="border-t"><td className="p-2">{r.id}</td><td><Link href={`/reports/${r.id}`} className="font-semibold hover:underline">{r.title}</Link></td><td>{r.category?.name}</td><td><StatusBadge s={r.status} /></td><td><PriorityBadge p={r.priority} /></td><td>{new Date(r.created_at).toLocaleDateString()}</td></tr>)}</tbody></table>{!d.items.length && <Empty>No reports match.</Empty>}</div>}</div>;
}

function Performance() {
  const { d, e } = useData<any[]>("/api/admin/staff-performance");
  if (e) return <Err e={e} />; if (!d) return <p>Loading...</p>; if (!d.length) return <Empty>No field workers yet. Admins can create them under Users.</Empty>;
  return <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="p-2">Worker</th><th>Assigned</th><th>Completed</th><th>Open</th><th>Avg hours</th><th>Avg rating</th></tr></thead><tbody>{d.map((w) => <tr key={w.id} className="border-t"><td className="p-2 font-semibold">{w.name}</td><td>{w.assigned}</td><td>{w.completed}</td><td>{w.open}</td><td>{w.avg_hours ?? "-"}</td><td>{w.avg_rating ?? "-"}</td></tr>)}</tbody></table></div>;
}

function Insights({ demo }: { demo: string }) {
  const rec = useData<any[]>(`/api/ai/recurring?demo=${demo}`); const tr = useData<any>(`/api/ai/trends?demo=${demo}`);
  const [sum, setSum] = useState<any>(null); const [err, setErr] = useState<string | null>(null);
  const gen = async () => { setErr(null); try { setSum(await api(`/api/ai/summary?demo=${demo}`, { method: "POST" })); } catch (x: any) { setErr(x.message); } };
  return <div className="space-y-4">
    <div className="card space-y-2"><div className="flex items-center justify-between"><h3 className="font-bold">Administrative summary (last 30 days)</h3><button className="btn btn-primary !py-1" onClick={gen}>Generate</button></div><Err e={err} />
      {sum && <><p className="text-sm">{sum.text}</p>{sum.llm?.text && <p className="rounded bg-brand-50 p-2 text-sm"><b>Local LLM ({sum.llm.model}):</b> {sum.llm.text}</p>}{!sum.llm && <p className="text-xs text-slate-500">No local LLM available, showing the statistical summary only.</p>}<p className="text-xs text-slate-400">{sum.note}</p></>}</div>
    <div className="card"><h3 className="mb-2 font-bold">Recurring problem areas</h3>{rec.d && !rec.d.length && <p className="text-sm text-slate-500">No area has 3 or more reports of the same type within about 300 m in the last 90 days.</p>}
      {rec.d?.map((r, i) => <div key={i} className="border-t py-2 text-sm"><b>{r.category}</b>: {r.explanation}. Reports: {r.report_ids.map((id: number) => <Link key={id} href={`/reports/${id}`} className="mr-1 text-brand-700 underline">#{id}</Link>)}</div>)}</div>
    <div className="card h-72"><h3 className="mb-2 font-bold">Weekly volume</h3>{tr.d && tr.d.weekly.length ? <ResponsiveContainer><LineChart data={tr.d.weekly}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="week" tick={{ fontSize: 10 }} /><YAxis allowDecimals={false} /><Tooltip /><Line dataKey="count" stroke="#0891b2" strokeWidth={3} /></LineChart></ResponsiveContainer> : <p className="text-sm text-slate-500">Not enough data yet.</p>}</div>
    {tr.d?.category_changes?.length > 0 && <div className="card"><h3 className="mb-2 font-bold">Category trend (earlier half vs recent half)</h3>{tr.d.category_changes.map((c: any) => <div key={c.category} className="flex justify-between border-t py-1 text-sm"><span>{c.category}</span><span>{c.earlier} to {c.recent} <b className={c.change > 0 ? "text-red-600" : "text-emerald-600"}>({c.change > 0 ? "+" : ""}{c.change})</b></span></div>)}</div>}
  </div>;
}

function Departments() {
  const { d, e, reload } = useData<any[]>("/api/admin/departments");
  const [n, setN] = useState(""); const [desc, setDesc] = useState(""); const [err, setErr] = useState<string | null>(null);
  const add = async (ev: React.FormEvent) => { ev.preventDefault(); try { await api("/api/admin/departments", { method: "POST", json: { name: n, description: desc } }); setN(""); setDesc(""); reload(); } catch (x: any) { setErr(x.message); } };
  const del = async (id: number) => { if (!confirm("Delete this department?")) return; try { await api(`/api/admin/departments/${id}`, { method: "DELETE" }); reload(); } catch (x: any) { setErr(x.message); } };
  return <div className="space-y-3"><Err e={e || err} /><form onSubmit={add} className="card flex flex-wrap items-end gap-2"><div><label className="label">Name</label><input className="input" required minLength={2} value={n} onChange={(x) => setN(x.target.value)} /></div><div className="flex-1"><label className="label">Description</label><input className="input" value={desc} onChange={(x) => setDesc(x.target.value)} /></div><button className="btn btn-primary">Add department</button></form>
    {d?.map((x) => <div key={x.id} className="card flex items-center justify-between"><div><b>{x.name}</b><div className="text-xs text-slate-500">{x.description}</div></div><button className="btn btn-ghost !py-1 text-red-600" onClick={() => del(x.id)}>Delete</button></div>)}</div>;
}

function Users() {
  const { d, e, reload } = useData<any[]>("/api/admin/users"); const deps = useData<any[]>("/api/admin/departments");
  const [err, setErr] = useState<string | null>(null);
  const [nu, setNu] = useState({ email: "", name: "", password: "", role: "field_worker", department_id: "" });
  const patch = async (id: number, body: any) => { try { await api(`/api/admin/users/${id}`, { method: "PATCH", json: body }); reload(); } catch (x: any) { setErr(x.message); } };
  const create = async (ev: React.FormEvent) => { ev.preventDefault(); setErr(null); try { await api("/api/admin/users", { method: "POST", json: { ...nu, department_id: nu.department_id ? Number(nu.department_id) : null } }); setNu({ ...nu, email: "", name: "", password: "" }); reload(); } catch (x: any) { setErr(x.message); } };
  return <div className="space-y-3"><Err e={e || err} />
    <form onSubmit={create} className="card grid gap-2 md:grid-cols-6"><input className="input md:col-span-1" placeholder="Name" required value={nu.name} onChange={(x) => setNu({ ...nu, name: x.target.value })} /><input className="input md:col-span-2" type="email" placeholder="Email" required value={nu.email} onChange={(x) => setNu({ ...nu, email: x.target.value })} /><input className="input" type="password" placeholder="Password" required minLength={8} value={nu.password} onChange={(x) => setNu({ ...nu, password: x.target.value })} />
      <select className="input" value={nu.role} onChange={(x) => setNu({ ...nu, role: x.target.value })}>{["field_worker", "dept_manager", "admin", "citizen"].map((r) => <option key={r}>{r}</option>)}</select>
      <select className="input" value={nu.department_id} onChange={(x) => setNu({ ...nu, department_id: x.target.value })}><option value="">No department</option>{deps.d?.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select><button className="btn btn-primary md:col-span-6">Create staff account</button></form>
    <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="p-2">User</th><th>Role</th><th>Department</th><th>Active</th></tr></thead><tbody>{d?.map((u) => <tr key={u.id} className="border-t"><td className="p-2"><b>{u.name}</b><div className="text-xs text-slate-500">{u.email}</div></td>
      <td><select className="input !w-36" value={u.role} onChange={(x) => patch(u.id, { role: x.target.value })}>{["citizen", "field_worker", "dept_manager", "admin"].map((r) => <option key={r}>{r}</option>)}</select></td>
      <td><select className="input !w-44" value={u.department_id || ""} onChange={(x) => patch(u.id, { department_id: Number(x.target.value) || 0 })}><option value="">None</option>{deps.d?.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></td>
      <td><input type="checkbox" checked={u.is_active} onChange={(x) => patch(u.id, { is_active: x.target.checked })} /></td></tr>)}</tbody></table></div></div>;
}

function Areas() {
  const [txt, setTxt] = useState(""); const [msg, setMsg] = useState<string | null>(null); const [err, setErr] = useState<string | null>(null);
  const imp = async () => { setErr(null); setMsg(null); try { const j = JSON.parse(txt); const r = await api("/api/admin/neighborhoods/import", { method: "POST", json: j }); setMsg(`Imported ${r.imported} area(s)`); } catch (x: any) { setErr(x.message); } };
  return <div className="card space-y-2"><h3 className="font-bold">Neighborhood boundaries</h3><p className="text-sm text-slate-600">Boundaries are never invented. Paste a GeoJSON FeatureCollection of Polygon/MultiPolygon features with a "name" property (for example exported from OpenStreetMap via overpass-turbo.eu or from your municipality's open data). New reports are matched to an area automatically.</p><textarea className="input font-mono text-xs" rows={8} value={txt} onChange={(e) => setTxt(e.target.value)} placeholder='{"type":"FeatureCollection","features":[...]}' /><Err e={err} />{msg && <p className="text-sm text-emerald-700">{msg}</p>}<button className="btn btn-primary" onClick={imp}>Import</button></div>;
}

function DemoData() {
  const [msg, setMsg] = useState<any>(null); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const run = async (what: "seed" | "clear") => { setErr(null); setMsg(null); setBusy(true); try { setMsg(await api(`/api/admin/demo/${what}`, { method: "POST" })); } catch (x: any) { setErr(x.message); } finally { setBusy(false); } };
  return <div className="card max-w-xl space-y-3"><h3 className="font-bold">Demo dataset (fictional)</h3><p className="text-sm text-slate-600">Loads 70 invented reports, 4 invented demo areas and demo staff accounts so you can preview dashboards. Demo records are flagged and hidden from live views unless "Include demo data" is ticked. They are never mixed into real statistics by default.</p><Err e={err} />
    {msg?.password && <div className="rounded-lg bg-amber-50 p-3 text-sm">Demo password (shown once): <code className="font-bold">{msg.password}</code><br />Accounts: {msg.accounts.join(", ")}</div>}{msg?.ok && <p className="text-sm text-emerald-700">Demo data removed.</p>}
    <div className="flex gap-2"><button className="btn btn-primary" disabled={busy} onClick={() => run("seed")}>Load demo data</button><button className="btn btn-ghost" disabled={busy} onClick={() => run("clear")}>Remove demo data</button></div></div>;
}

function Audit() {
  const { d, e } = useData<any[]>("/api/admin/audit-logs?limit=200");
  if (e) return <Err e={e} />; if (!d) return <p>Loading...</p>;
  return <div className="overflow-x-auto"><table className="w-full text-left text-xs"><thead className="uppercase text-slate-500"><tr><th className="p-2">Time</th><th>User</th><th>Action</th><th>Entity</th><th>Detail</th><th>IP</th></tr></thead><tbody>{d.map((a) => <tr key={a.id} className="border-t"><td className="p-2 whitespace-nowrap">{new Date(a.at).toLocaleString()}</td><td>{a.user || "-"}</td><td className="font-semibold">{a.action}</td><td>{a.entity} {a.entity_id}</td><td className="max-w-xs truncate">{JSON.stringify(a.detail)}</td><td>{a.ip}</td></tr>)}</tbody></table></div>;
}

export default function StaffConsole({ mode }: { mode: "admin" | "dept_manager" }) {
  const { user, loading } = useAuth();
  const [tab, setTab] = useState("overview"); const [demo, setDemo] = useState("exclude");
  if (loading) return null;
  if (!user) return <div className="p-8 text-center"><Link className="btn btn-primary" href="/login">Log in</Link></div>;
  if (user.role !== mode && !(mode === "dept_manager" && user.role === "admin")) return <div className="p-8"><Err e={mode === "admin" ? "Administrators only." : "Department managers only."} /></div>;
  const tabs: [string, string][] = [["overview", "Overview"], ["queue", "Priority queue"], ["ai", "AI review"], ["reports", "All reports"], ["staff", "Staff performance"], ["insights", "AI insights"]];
  if (mode === "admin") tabs.push(["departments", "Departments"], ["users", "Users"], ["areas", "Areas"], ["demo", "Demo data"], ["audit", "Audit logs"]);
  return (
    <div className="mx-auto max-w-7xl space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><h1 className="text-2xl font-extrabold text-ink">{mode === "admin" ? "Municipal administration" : `Department dashboard${user.department ? `: ${user.department}` : ""}`}</h1>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={demo === "include"} onChange={(e) => setDemo(e.target.checked ? "include" : "exclude")} />Include demo data (fictional)</label></div>
      <div className="flex gap-1 overflow-x-auto border-b">{tabs.map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={`whitespace-nowrap px-3 py-2 text-sm font-semibold ${tab === k ? "border-b-2 border-brand-600 text-brand-700" : "text-slate-500"}`}>{l}</button>)}</div>
      <div key={tab + demo}>
        {tab === "overview" && <Overview demo={demo} />}{tab === "queue" && <Queue demo={demo} />}{tab === "ai" && <AiReview />}{tab === "reports" && <AllReports demo={demo} />}
        {tab === "staff" && <Performance />}{tab === "insights" && <Insights demo={demo} />}{tab === "departments" && <Departments />}{tab === "users" && <Users />}{tab === "areas" && <Areas />}{tab === "demo" && <DemoData />}{tab === "audit" && <Audit />}
      </div>
    </div>
  );
}
