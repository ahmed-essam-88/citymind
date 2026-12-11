"use client";
import Link from "next/link";
import { useState } from "react";
import { useLang } from "@/lib/lang";
import { api, roleHome, User } from "@/lib/api";
import { Err } from "@/components/ui";
import { Logo } from "@/components/Nav";

export default function Register() {
  const { t } = useLang();
  const [f, setF] = useState({ name: "", email: "", phone: "", password: "" });
  const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try { const u = await api<User>("/api/auth/register", { method: "POST", json: f }); window.location.href = roleHome(u.role); }
    catch (x: any) { setErr(x.message); setBusy(false); }
  };
  return (
    <div className="mx-auto flex min-h-[80vh] max-w-md items-center px-4">
      <form onSubmit={submit} className="card w-full space-y-4 !p-8">
        <div className="flex items-center gap-2"><Logo size={36} /><h1 className="text-2xl font-extrabold text-ink">{t("Create your account", "اعمل حسابك")}</h1></div>
        <Err e={err} />
        <div><label className="label" htmlFor="n">{t("Full name", "الاسم بالكامل")}</label><input id="n" required minLength={2} className="input" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></div>
        <div><label className="label" htmlFor="e">{t("Email", "الإيميل")}</label><input id="e" type="email" required className="input" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
        <div><label className="label" htmlFor="p">{t("Phone (optional)", "الموبايل (اختياري)")}</label><input id="p" className="input" value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} /></div>
        <div><label className="label" htmlFor="pw">{t("Password", "كلمة السر")}</label><input id="pw" type="password" required minLength={8} className="input" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /><p className="mt-1 text-xs text-slate-500">{t("At least 8 characters, mixing letters with digits or symbols.", "8 حروف على الأقل، وحط أرقام أو رموز مع الحروف.")}</p></div>
        <button className="btn btn-primary w-full" disabled={busy}>{busy ? t("Creating...", "بيتعمل...") : t("Sign up", "تسجيل")}</button>
        <p className="text-center text-sm text-slate-500">{t("Already registered? ", "عندك حساب؟ ")}<Link href="/login" className="font-semibold text-brand-600">{t("Log in", "ادخل")}</Link></p>
      </form>
    </div>
  );
}
