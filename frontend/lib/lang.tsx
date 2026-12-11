"use client";
import { createContext, useContext, useEffect, useState } from "react";

export type Lang = "en" | "ar";

type Ctx = { lang: Lang; setLang: (l: Lang) => void; t: (en: string, ar: string) => string };

const LangCtx = createContext<Ctx>({ lang: "en", setLang: () => {}, t: (en) => en });

export function LangProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLang] = useState<Lang>("en");

  useEffect(() => {
    const saved = localStorage.getItem("citymind_lang");
    if (saved === "ar" || saved === "en") setLang(saved);
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    localStorage.setItem("citymind_lang", lang);
  }, [lang]);

  const t = (en: string, ar: string) => (lang === "ar" ? ar : en);

  return <LangCtx.Provider value={{ lang, setLang, t }}>{children}</LangCtx.Provider>;
}

export const useLang = () => useContext(LangCtx);
