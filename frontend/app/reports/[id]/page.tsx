"use client";
import dynamic from "next/dynamic";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Star } from "lucide-react";
import { api, STATUSES, STATUS_LABEL } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Err, PriorityBadge, StatusBadge } from "@/components/ui";
import { useLang } from "@/lib/lang";

const MapView = dynamic(() => import("@/components/MapView"), { ssr: false });

export default function ReportPage() {
  const { t } = useLang();
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [r, setR] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [comment, setComment] = useState("");
  const [rating, setRating] = useState(5); const [rcomment, setRc] = useState("");
  const [workers, setWorkers] = useState<any[]>([]);
  const load = useCallback(() => api(`/api/reports/${id}`).then(setR).catch((e) => setErr(e.message)), [id]);
  useEffect(() => { load(); }, [load]);
  const staff = user && (user.role === "admin" || user.role === "dept_manager");
  useEffect(() => { if (staff) api("/api/admin/workers").then(setWorkers).catch(() => {}); }, [staff]);
  const act = async (fn: () => Promise<any>) => { setErr(null); try { await fn(); await load(); } catch (e: any) { setErr(e.message); } };

  if (err && !r) return <div className="p-8"><Err e={err} /></div>;
  if (!r) return <div className="p-8 text-slate-500">{t("Loading...", "بيحمّل...")}</div>;
  const mine = user && r.reporter?.id === user.id;
  return (
    <div className="mx-auto grid max-w-6xl gap-6 p-4 lg:grid-cols-3">
      <div className="space-y-4 lg:col-span-2">
        <div className="card space-y-3">
          <div className="flex flex-wrap items-center gap-2"><span className="text-sm text-slate-500">{t("Report", "بلاغ")} #{r.id}</span><StatusBadge s={r.status} /><PriorityBadge p={r.priority} />{r.is_demo && <span className="rounded bg-violet-100 px-2 text-xs font-semibold text-violet-700">{t("DEMO DATA", "بيانات تجريبية")}</span>}</div>
          <h1 className="text-2xl font-extrabold text-ink">{r.title}</h1>
          <p className="whitespace-pre-wrap text-slate-700">{r.description || <i className="text-slate-400">{t("No description", "مفيش وصف")}</i>}</p>
          <div className="text-sm text-slate-500">{r.category?.name} · {r.department || t("No department", "مفيش إدارة")} · {r.neighborhood || t("Area not mapped", "المنطقة مش مرسومة")} · {r.address}</div>
          {r.photos.length > 0 && <div className="flex flex-wrap gap-2">{r.photos.map((p: any) => <a key={p.id} href={p.url} target="_blank"><img src={p.url} alt={p.kind} className="h-28 w-28 rounded-lg object-cover" /><span className="block text-center text-[10px] text-slate-500">{p.kind === "completion" ? t("Completion evidence", "إثبات التنفيذ") : t("Report photo", "صورة البلاغ")}</span></a>)}</div>}
        </div>
        <div className="card"><h2 className="mb-2 font-bold">{t("Timeline", "سجل الحالة")}</h2>
          <ol className="space-y-2 border-l-2 border-brand-100 pl-4">{r.history.map((h: any, i: number) => <li key={i}><div className="text-sm font-semibold">{STATUS_LABEL[h.new] || h.new}</div><div className="text-xs text-slate-500">{new Date(h.at).toLocaleString()}{h.note ? ` · ${h.note}` : ""}</div></li>)}</ol></div>
        <div className="card"><h2 className="mb-2 font-bold">{t("Comments", "التعليقات")}</h2>
          {r.comments.length === 0 && <p className="text-sm text-slate-500">{t("No comments yet.", "مفيش تعليقات لسه.")}</p>}
          {r.comments.map((c: any) => <div key={c.id} className="mb-2 rounded-lg bg-slate-50 p-2 text-sm"><b>{c.user}</b>{c.role !== "citizen" && <span className="ml-1 text-xs text-brand-700">({c.role.replace("_", " ")})</span>}<div>{c.body}</div><div className="text-[10px] text-slate-400">{new Date(c.at).toLocaleString()}</div></div>)}
          {user ? <form className="mt-2 flex gap-2" onSubmit={(e) => { e.preventDefault(); act(async () => { await api(`/api/reports/${id}/comments`, { method: "POST", json: { body: comment } }); setComment(""); }); }}><input className="input" placeholder={t("Add a comment or feedback", "اكتب تعليق أو ملاحظة")} value={comment} onChange={(e) => setComment(e.target.value)} required /><button className="btn btn-primary">{t("Send", "ابعت")}</button></form> : <p className="text-xs text-slate-500">{t("Log in to comment.", "سجّل دخول عشان تعلّق.")}</p>}
        </div>
        {mine && ["resolved", "closed"].includes(r.status) && (
          <div className="card"><h2 className="mb-2 font-bold">{t("Rate this service", "قيّم الخدمة")}</h2>
            {r.rating ? <p className="flex items-center gap-1">{Array.from({ length: r.rating }).map((_, i) => <Star key={i} size={18} className="fill-amber-400 text-amber-400" />)} <span className="text-sm text-slate-600">{r.rating_comment}</span></p> : (
              <div className="space-y-2"><div className="flex gap-1">{[1, 2, 3, 4, 5].map((n) => <button key={n} aria-label={`${n} stars`} onClick={() => setRating(n)}><Star size={26} className={n <= rating ? "fill-amber-400 text-amber-400" : "text-slate-300"} /></button>)}</div>
                <input className="input" placeholder={t("Optional feedback", "ملاحظة اختيارية")} value={rcomment} onChange={(e) => setRc(e.target.value)} />
                <button className="btn btn-primary" onClick={() => act(() => api(`/api/reports/${id}/rating`, { method: "POST", json: { rating, comment: rcomment } }))}>{t("Submit rating", "ابعت التقييم")}</button></div>)}
          </div>)}
      </div>
      <div className="space-y-4">
        <div className="card h-64 !p-0 overflow-hidden"><MapView points={[{ id: r.id, lat: r.lat, lon: r.lon, title: r.title, status: r.status, priority: r.priority, category: r.category?.slug, category_name: r.category?.name, weight: 1 }]} center={[r.lat, r.lon]} zoom={16} /></div>
        <div className="card text-sm"><h2 className="mb-1 font-bold">{t("Why this priority?", "ليه الأولوية دي؟")}</h2><p className="mb-2 text-xs text-slate-500">{t("Score", "الدرجة")} {r.urgency_score}/100. {t("Calculated from the criteria below; staff can override.", "محسوبة من المعايير اللي تحت، والفريق يقدر يعدلها.")}</p>
          <ul className="space-y-1">{r.urgency_explanation.map((c: any, i: number) => <li key={i} className="flex justify-between gap-2"><span>{c.criterion}</span><b>+{c.points}</b></li>)}</ul></div>
        {r.duplicate_of_id && <div className="card bg-amber-50 text-sm">{t("Possibly a duplicate of ", "ممكن يكون مكرر لـ ")}<a className="font-semibold underline" href={`/reports/${r.duplicate_of_id}`}>#{r.duplicate_of_id}</a> (match score {r.duplicate_score}).</div>}
        {staff && (
          <div className="card space-y-3 text-sm"><h2 className="font-bold">{t("Staff actions", "إجراءات الفريق")}</h2><Err e={err} />
            <div><label className="label">{t("Status", "الحالة")}</label><select className="input" value={r.status} onChange={(e) => act(() => api(`/api/reports/${id}/status`, { method: "PATCH", json: { status: e.target.value, note: "" } }))}>{STATUSES.map((s) => <option key={s} value={s}>{STATUS_LABEL[s]}</option>)}</select></div>
            <div><label className="label">{t("Assign field worker", "عيّن عامل ميدان")}</label><select className="input" defaultValue="" onChange={(e) => e.target.value && act(() => api(`/api/reports/${id}/assign`, { method: "POST", json: { worker_id: Number(e.target.value), note: "" } }))}><option value="">{t("Choose...", "اختار...")}</option>{workers.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}</select></div>
            {r.assignments?.length > 0 && <div><label className="label">{t("Assignments", "التكليفات")}</label>{r.assignments.map((a: any) => <div key={a.id} className="rounded bg-slate-50 p-2 text-xs"><b>{a.worker}</b> · {a.status}<div className="whitespace-pre-wrap text-slate-500">{a.notes}</div></div>)}</div>}
            <div className="rounded-lg bg-brand-50 p-2 text-xs"><b>{t("Suggested category:", "القسم المقترح:")}</b> {r.ai.suggested_category || "none"} ({r.ai.review}). {r.ai.suggested_category && r.ai.review === "pending" && <span className="ml-1"><button className="font-semibold underline" onClick={() => act(() => api(`/api/reports/${id}/ai-review`, { method: "POST", json: { decision: "approved" } }))}>{t("Approve", "موافقة")}</button> · <button className="font-semibold underline" onClick={() => act(() => api(`/api/reports/${id}/ai-review`, { method: "POST", json: { decision: "rejected" } }))}>{t("Reject", "رفض")}</button></span>}</div>
          </div>)}
        {!staff && <Err e={err} />}
      </div>
    </div>
  );
}
