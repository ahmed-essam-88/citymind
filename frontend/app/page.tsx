"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Crosshair, Flame, Layers, Search, SlidersHorizontal } from "lucide-react";
import { api, CAT_COLOR, Category, PRIORITIES, STATUSES, STATUS_LABEL } from "@/lib/api";
import { PriorityBadge, StatusBadge } from "@/components/ui";
import type { Pt } from "@/components/MapView";

const MapView = dynamic(() => import("@/components/MapView"), { ssr: false, loading: () => <div className="h-full animate-pulse rounded-xl bg-slate-200" /> });

export default function Home() {
  const [cats, setCats] = useState<Category[]>([]);
  const [pts, setPts] = useState<Pt[]>([]);
  const [hoods, setHoods] = useState<any>(null);
  const [density, setDensity] = useState<any[]>([]);
  const [f, setF] = useState({ status: "", category: "", priority: "", date_from: "", date_to: "", demo: "exclude" });
  const [heat, setHeat] = useState(false);
  const [cluster, setCluster] = useState(true);
  const [showHoods, setShowHoods] = useState(true);
  const [showDensity, setShowDensity] = useState(false);
  const [q, setQ] = useState("");
  const [results, setResults] = useState<any[]>([]);
  const [me, setMe] = useState<{ lat: number; lon: number } | null>(null);
  const [nearby, setNearby] = useState<any[] | null>(null);
  const [fly, setFly] = useState<any>(null);
  const [msg, setMsg] = useState("");
  const [panel, setPanel] = useState(true);

  useEffect(() => { api("/api/categories").then(setCats); api("/api/map/neighborhoods").then(setHoods); }, []);
  const qs = useMemo(() => new URLSearchParams(Object.entries(f).filter(([, v]) => v) as any).toString(), [f]);
  useEffect(() => {
    api(`/api/map/points?${qs}`).then(setPts).catch((e) => setMsg(e.message));
    api(`/api/map/density?demo=${f.demo}`).then(setDensity).catch(() => {});
  }, [qs, f.demo]);

  const search = async () => {
    setMsg(""); setResults([]);
    if (q.trim().length < 3) return;
    try { const r = await api(`/api/map/geocode?q=${encodeURIComponent(q)}`); setResults(r); if (!r.length) setMsg("No address found."); } catch (e: any) { setMsg(e.message); }
  };
  const locate = () => {
    if (!navigator.geolocation) return setMsg("Location is not supported by this browser.");
    navigator.geolocation.getCurrentPosition(async (p) => {
      const c = { lat: p.coords.latitude, lon: p.coords.longitude };
      setMe(c); setFly({ ...c, z: 15, key: Date.now() });
      const n = await api(`/api/reports?near_lat=${c.lat}&near_lon=${c.lon}&radius_m=1500&limit=20&demo=${f.demo}`);
      setNearby(n.items);
    }, () => setMsg("Location permission was denied. You can still search by address."), { enableHighAccuracy: true, timeout: 10000 });
  };

  return (
    <div className="relative h-[calc(100vh-57px)] w-full">
      <div className="absolute inset-0"><MapView points={pts} hoods={hoods} heat={heat} cluster={cluster} showHoods={showHoods} density={showDensity ? density : []} me={me} flyTo={fly} /></div>
      <button className="btn btn-primary absolute left-3 top-3 z-[500] md:hidden" onClick={() => setPanel(!panel)}><SlidersHorizontal size={16} />Filters</button>
      {panel && (
        <aside className="absolute left-3 top-14 z-[500] max-h-[calc(100%-80px)] w-[calc(100%-24px)] overflow-auto rounded-2xl bg-white/95 p-4 shadow-2xl backdrop-blur md:top-3 md:w-80">
          <h1 className="mb-3 text-lg font-extrabold text-ink">Live city map</h1>
          <div className="flex gap-2">
            <input className="input" placeholder="Search address or place" value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && search()} aria-label="Search address" />
            <button className="btn btn-primary !px-3" onClick={search} aria-label="Search"><Search size={16} /></button>
          </div>
          {results.map((r, i) => <button key={i} className="mt-1 block w-full rounded-lg p-2 text-left text-xs hover:bg-slate-100" onClick={() => { setFly({ lat: r.lat, lon: r.lon, z: 16, key: Date.now() }); setResults([]); }}>{r.name}</button>)}
          {msg && <p className="mt-2 text-xs text-amber-700">{msg}</p>}
          <button className="btn btn-ghost mt-2 w-full" onClick={locate}><Crosshair size={16} />Use my location (asks permission)</button>
          <div className="mt-3 grid grid-cols-2 gap-2">
            <div><label className="label">Status</label><select className="input" value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })}><option value="">All</option>{STATUSES.map((s) => <option key={s} value={s}>{STATUS_LABEL[s]}</option>)}</select></div>
            <div><label className="label">Priority</label><select className="input" value={f.priority} onChange={(e) => setF({ ...f, priority: e.target.value })}><option value="">All</option>{PRIORITIES.map((s) => <option key={s}>{s}</option>)}</select></div>
            <div className="col-span-2"><label className="label">Category</label><select className="input" value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}><option value="">All categories</option>{cats.map((c) => <option key={c.id} value={c.slug}>{c.name}</option>)}</select></div>
            <div><label className="label">From</label><input type="date" className="input" value={f.date_from} onChange={(e) => setF({ ...f, date_from: e.target.value })} /></div>
            <div><label className="label">To</label><input type="date" className="input" value={f.date_to} onChange={(e) => setF({ ...f, date_to: e.target.value })} /></div>
          </div>
          <div className="mt-3 space-y-1 text-sm">
            <label className="flex items-center gap-2"><input type="checkbox" checked={cluster} onChange={(e) => setCluster(e.target.checked)} /><Layers size={14} />Cluster reports</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={heat} onChange={(e) => setHeat(e.target.checked)} /><Flame size={14} />Heatmap</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={showDensity} onChange={(e) => setShowDensity(e.target.checked)} />Issue density cells</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={showHoods} onChange={(e) => setShowHoods(e.target.checked)} />Neighborhood boundaries{hoods?.features?.length ? "" : " (none imported)"}</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={f.demo === "include"} onChange={(e) => setF({ ...f, demo: e.target.checked ? "include" : "exclude" })} />Include demo data (fictional)</label>
          </div>
          <div className="mt-3 flex flex-wrap gap-2 text-[11px]">{cats.map((c) => <span key={c.id} className="flex items-center gap-1"><i className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: CAT_COLOR[c.slug] }} />{c.name}</span>)}</div>
          <p className="mt-2 text-xs text-slate-500">{pts.length} report(s) shown. Ring colour = priority.</p>
          {nearby && (
            <div className="mt-3 border-t pt-3"><h2 className="mb-1 text-sm font-bold">Near you (1.5 km)</h2>
              {nearby.length === 0 && <p className="text-xs text-slate-500">No reports near you.</p>}
              {nearby.slice(0, 8).map((r) => <Link key={r.id} href={`/reports/${r.id}`} className="block rounded-lg p-2 text-xs hover:bg-slate-100"><div className="font-semibold">{r.title}</div><div className="flex items-center gap-2 text-slate-500">{r.distance_m} m <StatusBadge s={r.status} /><PriorityBadge p={r.priority} /></div></Link>)}
            </div>
          )}
          <Link href="/report/new" className="btn btn-primary mt-3 w-full">Report a problem</Link>
        </aside>
      )}
    </div>
  );
}
