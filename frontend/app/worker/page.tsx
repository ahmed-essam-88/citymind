"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Camera, CheckCircle2, Play } from "lucide-react";
import { useLang } from "@/lib/lang";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Empty, Err, PriorityBadge, StatusBadge } from "@/components/ui";

function Task({ t, reload }: { t: any; reload: () => void }) {
  const [notes, setNotes] = useState(""); const [file, setFile] = useState<File | null>(null); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const run = async (fn: () => Promise<any>) => { setErr(null); setBusy(true); try { await fn(); setNotes(""); setFile(null); reload(); } catch (e: any) { setErr(e.message); } finally { setBusy(false); } };
  const r = t.report; const done = t.status === "completed";
  return (
    <div className="card space-y-2">
      <div className="flex flex-wrap items-center gap-2"><span className="text-xs text-slate-400">Task #{t.assignment_id} · Report #{r.id}</span><StatusBadge s={r.status} /><PriorityBadge p={r.priority} /></div>
      <Link href={`/reports/${r.id}`} className="font-bold text-ink hover:underline">{r.title}</Link>
      <div className="text-sm text-slate-600">{r.description}</div>
      <div className="text-xs text-slate-500">{r.address} · <a className="font-semibold text-brand-700" target="_blank" href={`https://www.openstreetmap.org/?mlat=${r.lat}&mlon=${r.lon}#map=18/${r.lat}/${r.lon}`}>Open on map</a></div>
      {t.notes && <pre className="whitespace-pre-wrap rounded bg-slate-50 p-2 text-xs">{t.notes}</pre>}
      <div className="flex gap-1">{r.photos.map((p: any) => <img key={p.id} src={p.url} alt="" className="h-16 w-16 rounded object-cover" />)}</div>
      {!done && (<>
        <Err e={err} />
        <textarea className="input" rows={2} placeholder="Work notes" value={notes} onChange={(e) => setNotes(e.target.value)} />
        <div className="flex flex-wrap items-center gap-2">
          <input type="file" accept="image/*" capture="environment" className="text-xs" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          <button className="btn btn-ghost !py-1" disabled={!file || busy} onClick={() => run(async () => { const fd = new FormData(); fd.append("photo", file!); fd.append("note", notes); await api(`/api/worker/tasks/${t.assignment_id}/evidence`, { method: "POST", body: fd }); })}><Camera size={14} />Upload evidence</button>
        </div>
        <div className="flex gap-2">
          <button className="btn btn-ghost" disabled={busy} onClick={() => run(() => api(`/api/worker/tasks/${t.assignment_id}/progress`, { method: "POST", json: { status: "in_progress", notes } }))}><Play size={14} />Start / save notes</button>
          <button className="btn btn-primary" disabled={busy} onClick={() => run(() => api(`/api/worker/tasks/${t.assignment_id}/progress`, { method: "POST", json: { status: "completed", notes } }))}><CheckCircle2 size={14} />Mark completed</button>
        </div>
        <p className="text-xs text-slate-500">Completion needs at least one evidence photo.</p></>)}
    </div>
  );
}

export default function Worker() {
  const { t: tr } = useLang();
  const { user, loading } = useAuth();
  const [tasks, setTasks] = useState<any[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = useCallback(() => api("/api/worker/tasks").then(setTasks).catch((e) => setErr(e.message)), []);
  useEffect(() => { if (user) load(); }, [user, load]);
  if (loading) return null;
  if (!user) return <div className="p-8 text-center"><Link className="btn btn-primary" href="/login">{tr("Log in", "دخول")}</Link></div>;
  if (user.role !== "field_worker") return <div className="p-8"><Err e={tr("This dashboard is for field workers.", "لوحة التحكم دي لعمال الميدان.")} /></div>;
  const open = tasks?.filter((t) => t.status !== "completed") || []; const done = tasks?.filter((t) => t.status === "completed") || [];
  return (
    <div className="mx-auto max-w-4xl space-y-4 p-4"><h1 className="text-2xl font-extrabold text-ink">{tr("My tasks", "مهامي")}</h1><Err e={err} />
      {tasks && open.length === 0 && <Empty>{tr("No open tasks. New assignments appear here and in your notifications.", "مفيش مهام مفتوحة. المهام الجديدة بتظهر هنا وفي الإشعارات.")}</Empty>}
      {open.map((t) => <Task key={t.assignment_id} t={t} reload={load} />)}
      {done.length > 0 && <><h2 className="pt-4 font-bold text-slate-600">{tr("Completed", "مكتملة")}</h2>{done.map((t) => <Task key={t.assignment_id} t={t} reload={load} />)}</>}
    </div>
  );
}
