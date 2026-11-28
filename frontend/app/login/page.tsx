"use client";
import Link from "next/link";
import { useState } from "react";
import { api, roleHome, User } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Err } from "@/components/ui";
import { Logo } from "@/components/Nav";

export default function Login() {
  const { refresh } = useAuth();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try { const u = await api<User>("/api/auth/login", { method: "POST", json: { email, password } }); await refresh(); window.location.href = roleHome(u.role); }
    catch (x: any) { setErr(x.message); setBusy(false); }
  };
  return (
    <div className="mx-auto flex min-h-[80vh] max-w-md items-center px-4">
      <form onSubmit={submit} className="card w-full space-y-4 !p-8">
        <div className="flex items-center gap-2"><Logo size={36} /><h1 className="text-2xl font-extrabold text-ink">Welcome back</h1></div>
        <Err e={err} />
        <div><label className="label" htmlFor="email">Email</label><input id="email" type="email" required autoComplete="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div><label className="label" htmlFor="pw">Password</label><input id="pw" type="password" required autoComplete="current-password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
        <button className="btn btn-primary w-full" disabled={busy}>{busy ? "Signing in..." : "Log in"}</button>
        <p className="text-center text-sm text-slate-500">New here? <Link href="/register" className="font-semibold text-brand-600">Create an account</Link></p>
      </form>
    </div>
  );
}
