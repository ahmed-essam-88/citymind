"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Bell, LogOut, MapPinned, Menu, PlusCircle, X } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { api, roleHome } from "@/lib/api";
import { useLang } from "@/lib/lang";

export function Logo({ size = 28 }: { size?: number }) {
  return <img src="/icon.svg" width={size} height={size} alt="" className="rounded-lg" />;
}

export default function Nav() {
  const { user, logout } = useAuth();
  const { lang, setLang, t } = useLang();
  const [open, setOpen] = useState(false);
  const [notes, setNotes] = useState<any[]>([]);
  const [showNotes, setShowNotes] = useState(false);
  useEffect(() => { if (user) api("/api/auth/notifications").then(setNotes).catch(() => {}); }, [user]);
  const unread = notes.filter((n) => !n.read).length;
  const markRead = async () => { setShowNotes((s) => !s); if (unread) { await api("/api/auth/notifications/read", { method: "POST" }); setNotes(notes.map((n) => ({ ...n, read: true }))); } };
  const links = (
    <>
      <Link href="/" className="hover:text-white flex items-center gap-1"><MapPinned size={16} />{t("Map", "الخريطة")}</Link>
      {(!user || user.role === "citizen") && <Link href="/report/new" className="hover:text-white flex items-center gap-1"><PlusCircle size={16} />{t("Report a problem", "بلّغ عن مشكلة")}</Link>}
      {user && <Link href={roleHome(user.role)} className="hover:text-white">{t("Dashboard", "لوحة التحكم")}</Link>}
    </>
  );
  return (
    <header className="sticky top-0 z-[1000] bg-ink text-slate-300 shadow-lg">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <Link href="/" className="flex shrink-0 items-center gap-2 text-white"><Logo /><span className="text-base font-extrabold tracking-wide sm:text-lg">CITY<span className="text-brand-400">MIND</span></span></Link>
        <nav className="hidden items-center gap-6 text-sm font-medium md:flex">{links}</nav>
        <div className="flex items-center gap-2 text-sm sm:gap-3">
          {user ? (
            <>
              <div className="relative">
                <button aria-label="Notifications" onClick={markRead} className="relative rounded-full p-2 hover:bg-white/10"><Bell size={18} />{unread > 0 && <span className="absolute right-0 top-0 h-4 min-w-4 rounded-full bg-red-500 px-1 text-[10px] font-bold text-white">{unread}</span>}</button>
                {showNotes && (
                  <div className="absolute right-0 mt-2 max-h-96 w-80 overflow-auto rounded-xl bg-white p-2 text-slate-800 shadow-2xl">
                    {notes.length === 0 && <p className="p-3 text-sm text-slate-500">{t("No notifications yet.", "مفيش إشعارات لسه.")}</p>}
                    {notes.map((n) => (
                      <Link key={n.id} href={n.report_id ? `/reports/${n.report_id}` : "#"} onClick={() => setShowNotes(false)} className="block rounded-lg p-2 hover:bg-slate-100">
                        <div className="text-sm font-semibold">{n.title}</div>{n.body && <div className="text-xs text-slate-500">{n.body}</div>}
                        <div className="text-[10px] text-slate-400">{new Date(n.created_at).toLocaleString()}</div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
              <span className="hidden text-slate-400 sm:inline">{user.name}</span>
              <button onClick={logout} className="btn btn-ghost !py-1 text-xs"><LogOut size={14} />{t("Logout", "خروج")}</button>
            </>
          ) : (
            <><Link href="/login" className="hidden hover:text-white sm:inline">{t("Login", "دخول")}</Link><Link href="/register" className="btn btn-primary whitespace-nowrap !px-3 !py-1.5">{t("Sign up", "حساب جديد")}</Link></>
          )}
          <button onClick={() => setLang(lang === "ar" ? "en" : "ar")} className="whitespace-nowrap rounded-full border border-white/20 px-2 py-1 text-[11px] hover:bg-white/10 sm:px-3 sm:text-xs" aria-label={t("Switch to Arabic", "التبديل للإنجليزي")}>{lang === "ar" ? "English" : "العربية"}</button>
          <button className="md:hidden" onClick={() => setOpen(!open)} aria-label="Menu">{open ? <X /> : <Menu />}</button>
        </div>
      </div>
      {open && <nav className="flex flex-col gap-3 border-t border-white/10 px-4 py-3 text-sm md:hidden" onClick={() => setOpen(false)}>{links}</nav>}
    </header>
  );
}
