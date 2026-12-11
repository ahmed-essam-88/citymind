"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Camera, Crosshair, Search, Sparkles } from "lucide-react";
import { api, Category } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Err } from "@/components/ui";
import { useLang } from "@/lib/lang";

const MapView = dynamic(() => import("@/components/MapView"), { ssr: false });

export default function NewReport() {
  const { t } = useLang();
  const { user, loading } = useAuth();
  const [cats, setCats] = useState<Category[]>([]);
  const [f, setF] = useState({ title: "", description: "", category_id: "", address: "" });
  const [pos, setPos] = useState<{ lat: number; lon: number } | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [sugg, setSugg] = useState<any>(null);
  const [q, setQ] = useState(""); const [res, setRes] = useState<any[]>([]); const [fly, setFly] = useState<any>(null);
  const [done, setDone] = useState<any>(null);
  const tm = useRef<any>(null);
  useEffect(() => { api("/api/categories").then(setCats); }, []);

  // advisory AI suggestion (keyword rules + duplicate check); never auto-submits
  useEffect(() => {
    if (!user || (f.title.length < 4 && f.description.length < 8)) return;
    clearTimeout(tm.current);
    tm.current = setTimeout(async () => {
      const fd = new FormData(); fd.append("title", f.title); fd.append("description", f.description);
      if (pos) { fd.append("lat", String(pos.lat)); fd.append("lon", String(pos.lon)); }
      try { setSugg(await api("/api/ai/suggest", { method: "POST", body: fd })); } catch {}
    }, 700);
  }, [f.title, f.description, pos, user]);

  const pick = async (lat: number, lon: number) => {
    setPos({ lat, lon });
    try { const r = await api(`/api/map/reverse?lat=${lat}&lon=${lon}`); if (r.name) setF((x) => ({ ...x, address: r.name.slice(0, 290) })); } catch {}
  };
  const gps = () => navigator.geolocation?.getCurrentPosition((p) => { pick(p.coords.latitude, p.coords.longitude); setFly({ lat: p.coords.latitude, lon: p.coords.longitude, z: 17, key: Date.now() }); }, () => setErr(t("Location permission denied. Click the map or search an address instead.", "الإذن بالموقع اترفض. دوس على الخريطة أو ابحث بعنوان.")), { enableHighAccuracy: true });
  const search = async () => { try { setRes(await api(`/api/map/geocode?q=${encodeURIComponent(q)}`)); } catch (e: any) { setErr(e.message); } };
  const analyse = async () => {
    if (!files[0]) return;
    const fd = new FormData(); fd.append("title", f.title); fd.append("description", f.description); fd.append("photo", files[0]);
    try { setSugg(await api("/api/ai/suggest", { method: "POST", body: fd })); } catch (e: any) { setErr(e.message); }
  };
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(null);
    if (!pos) return setErr(t("Please choose the location: use GPS, search an address, or click the map.", "اختار المكان: استخدم GPS، أو ابحث بعنوان، أو دوس على الخريطة."));
    setBusy(true);
    const fd = new FormData();
    fd.append("title", f.title); fd.append("description", f.description); fd.append("address", f.address);
    fd.append("lat", String(pos.lat)); fd.append("lon", String(pos.lon));
    if (f.category_id) fd.append("category_id", f.category_id);
    files.forEach((x) => fd.append("photos", x));
    try { setDone(await api("/api/reports", { method: "POST", body: fd })); } catch (x: any) { setErr(x.message); } finally { setBusy(false); }
  };

  if (loading) return null;
  if (!user) return <div className="mx-auto max-w-md p-8 text-center"><p className="mb-4">{t("Please log in to report a problem.", "سجّل دخول عشان تبلّغ عن مشكلة.")}</p><Link href="/login" className="btn btn-primary">{t("Log in", "دخول")}</Link> <Link href="/register" className="btn btn-ghost">{t("Sign up", "حساب جديد")}</Link></div>;
  if (done) return (
    <div className="mx-auto max-w-xl p-8"><div className="card space-y-3">
      <h1 className="text-2xl font-extrabold text-ink">{t("Report", "بلاغ")} #{done.id} {t("received", "وصلنا")}</h1>
      <p>{t("Category", "القسم")}: <b>{done.category?.name}</b>. {t("Priority", "الأولوية")}: <b>{done.priority}</b> ({t("score", "الدرجة")} {done.urgency_score}). {t("Staff will review it.", "الفريق هيراجع البلاغ.")}</p>
      {done.possible_duplicates?.length > 0 && <div className="rounded-lg bg-amber-50 p-3 text-sm">{t("Similar open reports exist nearby: ", "فيه بلاغات مفتوحة قريبة شبهه: ")}{done.possible_duplicates.map((d: any) => <Link key={d.report_id} href={`/reports/${d.report_id}`} className="font-semibold text-brand-700">#{d.report_id} </Link>)}. Staff will check whether they are the same issue.</div>}
      <Link href={`/reports/${done.id}`} className="btn btn-primary">{t("Track this report", "تابع البلاغ")}</Link>
    </div></div>
  );
  return (
    <div className="mx-auto grid max-w-6xl gap-6 p-4 lg:grid-cols-2">
      <form onSubmit={submit} className="card space-y-4">
        <h1 className="text-2xl font-extrabold text-ink">{t("Report a problem", "بلّغ عن مشكلة")}</h1>
        <Err e={err} />
        <div><label className="label" htmlFor="t">{t("Title", "العنوان")}</label><input id="t" required minLength={3} maxLength={200} className="input" value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder={t("e.g. Deep pothole in front of the school", "مثال: حفرة كبيرة قدام المدرسة")} /></div>
        <div><label className="label" htmlFor="d">{t("Description", "الوصف")}</label><textarea id="d" rows={4} className="input" value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} /></div>
        <div><label className="label" htmlFor="c">{t("Category", "القسم")}</label>
          <select id="c" className="input" value={f.category_id} onChange={(e) => setF({ ...f, category_id: e.target.value })}><option value="">{t("Auto-detect from my text", "حددها تلقائي من كلامي")}</option>{cats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
        {sugg && (
          <div className="rounded-lg bg-brand-50 p-3 text-sm"><div className="mb-1 flex items-center gap-1 font-semibold text-brand-700"><Sparkles size={14} />{t("Suggestions (advisory)", "اقتراحات (استرشادية)")}</div>
            {sugg.text ? <p>Category: <b>{sugg.text.name}</b> (matched: {sugg.text.matched_keywords.join(", ")}). <button type="button" className="font-semibold text-brand-700 underline" onClick={() => setF({ ...f, category_id: String(cats.find((c) => c.slug === sugg.text.slug)?.id || "") })}>{t("Use it", "استخدمه")}</button></p> : <p className="text-slate-500">{t("No category matched your words. Please choose one.", "مفيش قسم طابق كلامك. اختار قسم بنفسك.")}</p>}
            {sugg.image && (sugg.image.available ? <p>Photo analysis: <b>{sugg.image.slug || "no match"}</b> ({sugg.image.method})</p> : <p className="text-slate-500">Photo analysis unavailable: no local vision model running on this server.</p>)}
            {sugg.duplicates?.length > 0 && <p className="mt-1 text-amber-800">Possible duplicates nearby: {sugg.duplicates.map((d: any) => <Link key={d.report_id} href={`/reports/${d.report_id}`} target="_blank" className="font-semibold underline">#{d.report_id}</Link>).reduce((a: any, b: any) => [a, ", ", b])}</p>}
          </div>)}
        <div><label className="label" htmlFor="a">{t("Address (optional)", "العنوان (اختياري)")}</label><input id="a" className="input" value={f.address} onChange={(e) => setF({ ...f, address: e.target.value })} /></div>
        <div><label className="label" htmlFor="ph">{t("Photos (up to 5, JPEG/PNG/WebP)", "صور (لحد 5، JPEG/PNG/WebP)")}</label>
          <input id="ph" type="file" accept="image/jpeg,image/png,image/webp" multiple className="input" onChange={(e) => setFiles(Array.from(e.target.files || []).slice(0, 5))} />
          {files.length > 0 && <button type="button" className="btn btn-ghost mt-2 !py-1 text-xs" onClick={analyse}><Camera size={14} />{t("Analyse the first photo", "حلّل أول صورة")}</button>}
        </div>
        <p className="text-sm">{pos ? <>{t("Location", "المكان")}: <b>{pos.lat.toFixed(5)}, {pos.lon.toFixed(5)}</b></> : <span className="text-amber-700">{t("No location chosen yet.", "لسه مختارتش المكان.")}</span>}</p>
        <button className="btn btn-primary w-full" disabled={busy}>{busy ? t("Submitting...", "بيبعت...") : t("Submit report", "ابعت البلاغ")}</button>
      </form>
      <div className="card flex min-h-[420px] flex-col gap-2 lg:sticky lg:top-20 lg:h-[calc(100vh-110px)]">
        <div className="flex gap-2"><input className="input" placeholder={t("Search address", "ابحث بعنوان")} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); search(); } }} />
          <button type="button" className="btn btn-ghost !px-3" onClick={search} aria-label="Search"><Search size={16} /></button>
          <button type="button" className="btn btn-primary !px-3" onClick={gps} title="Use my GPS (asks permission)"><Crosshair size={16} /></button></div>
        {res.length > 0 && <div className="max-h-32 overflow-auto rounded-lg border">{res.map((r, i) => <button type="button" key={i} className="block w-full p-2 text-left text-xs hover:bg-slate-100" onClick={() => { pick(r.lat, r.lon); setFly({ lat: r.lat, lon: r.lon, z: 17, key: Date.now() }); setRes([]); }}>{r.name}</button>)}</div>}
        <div className="min-h-0 flex-1"><MapView picker={pos} onPick={pick} flyTo={fly} /></div>
        <p className="text-xs text-slate-500">{t("Click the map to place the pin.", "دوس على الخريطة تحط العلامة.")}</p>
      </div>
    </div>
  );
}
