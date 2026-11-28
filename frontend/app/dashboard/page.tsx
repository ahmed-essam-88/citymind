"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Empty, Err, PriorityBadge, Stat, StatusBadge } from "@/components/ui";

export default function Citizen() {
  const { user, loading, refresh } = useAuth();
  const [items, setItems] = useState<any[] | null>(null);
  const [p, setP] = useState({ name: "", phone: "", password: "" });
  const [msg, setMsg] = useState<string | null>(null); const [err, setErr] = useState<string | null>(null);
  useEffect(() => { if (user) { api("/api/reports?mine=true&demo=include&limit=200").then((r) => setItems(r.items)); setP({ name: user.name, phone: user.phone || "", password: "" }); } }, [user]);
  if (loading) return null;
  if (!user) return <div className="p-8 text-center"><Link className="btn btn-primary" href="/login">Log in</Link></div>;
  const save = async (e: React.FormEvent) => { e.preventDefault(); setErr(null); setMsg(null); try { await api("/api/auth/me", { method: "PATCH", json: { name: p.name, phone: p.phone, ...(p.password ? { password: p.password } : {}) } }); await refresh(); setMsg("Saved"); setP({ ...p, password: "" }); } catch (x: any) { setErr(x.message); } };
  const open = items?.filter((i) => !["resolved", "closed", "rejected"].includes(i.status)).length;
  return (
    <div className="mx-auto max-w-6xl space-y-6 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><h1 className="text-2xl font-extrabold text-ink">My reports</h1><Link href="/report/new" className="btn btn-primary">New report</Link></div>
      <div className="grid gap-3 sm:grid-cols-3"><Stat label="Total reports" value={items?.length ?? "-"} /><Stat label="Open" value={open ?? "-"} /><Stat label="Completed" value={items ? items.length - (open || 0) : "-"} /></div>
      {items && items.length === 0 && <Empty>You have not reported anything yet. <Link href="/report/new" className="font-semibold text-brand-700">Report a problem</Link></Empty>}
      <div className="grid gap-3 md:grid-cols-2">{items?.map((r) => (
        <Link key={r.id} href={`/reports/${r.id}`} className="card block hover:border-brand-400"><div className="mb-1 flex items-center gap-2"><span className="text-xs text-slate-400">#{r.id}</span><StatusBadge s={r.status} /><PriorityBadge p={r.priority} /></div><div className="font-semibold">{r.title}</div><div className="text-xs text-slate-500">{r.category?.name} · {new Date(r.created_at).toLocaleDateString()}</div>
          {["resolved", "closed"].includes(r.status) && !r.rating && <div className="mt-1 text-xs font-semibold text-amber-700">Completed. Tap to rate the service.</div>}</Link>))}</div>
      <form onSubmit={save} className="card max-w-md space-y-3"><h2 className="font-bold">Profile</h2><Err e={err} />{msg && <p className="text-sm text-emerald-700">{msg}</p>}
        <div><label className="label">Name</label><input className="input" value={p.name} onChange={(e) => setP({ ...p, name: e.target.value })} /></div>
        <div><label className="label">Phone</label><input className="input" value={p.phone} onChange={(e) => setP({ ...p, phone: e.target.value })} /></div>
        <div><label className="label">New password (optional)</label><input type="password" className="input" value={p.password} onChange={(e) => setP({ ...p, password: e.target.value })} minLength={8} /></div>
        <p className="text-xs text-slate-500">Email: {user.email}</p><button className="btn btn-primary">Save profile</button></form>
    </div>
  );
}
