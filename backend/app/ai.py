"""Advisory AI. Everything here is explainable and free:
 - keyword rules + TF-IDF cosine similarity run locally (pure Python, no model download)
 - optional local Ollama models for image classification and text summaries
If Ollama is not running the endpoints say so. Nothing is faked, and staff must review the output."""
import base64
import math
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

import httpx

from .config import settings
from .geo import haversine_m

TOKEN = re.compile(r"[\w\u0600-\u06FF]+", re.U)
STOP = set("the a an and or of to in on at is are was were be it this that there with for from near by very".split())

DANGER = {  # phrase -> (points, reason)
    "gas": (3, "mentions gas"), "fire": (3, "mentions fire"), "live wire": (4, "mentions a live/exposed wire"),
    "exposed wire": (4, "mentions an exposed wire"), "electric": (2, "mentions electricity"),
    "flood": (3, "mentions flooding"), "sinkhole": (4, "mentions a sinkhole"), "accident": (3, "mentions an accident"),
    "collapse": (4, "mentions a collapse risk"), "child": (2, "children may be affected"), "school": (2, "near a school"),
    "hospital": (2, "near a hospital"), "injur": (3, "mentions an injury"), "danger": (2, "described as dangerous"),
    "overflow": (2, "mentions overflow"), "no water": (2, "water supply is out"), "sewage": (2, "mentions sewage"),
    "غاز": (3, "mentions gas"), "حريق": (3, "mentions fire"), "كهرباء": (2, "mentions electricity"),
    "سلك": (2, "mentions a wire"), "غرق": (3, "mentions flooding"), "حادث": (3, "mentions an accident"),
    "خطر": (2, "described as dangerous"), "انهيار": (4, "mentions a collapse risk"), "مدرسة": (2, "near a school"),
    "مستشفى": (2, "near a hospital"), "صرف": (1, "mentions sewage/drainage"),
}


def tokens(text: str):
    return [t for t in TOKEN.findall((text or "").lower()) if t not in STOP and len(t) > 1]


def classify_text(title: str, description: str, categories):
    """Keyword-rule classifier. Returns None when nothing matches (no guessing)."""
    text = f"{title} {description}".lower()
    toks = set(tokens(text))
    scored = []
    for c in categories:
        hits = [k for k in (c.keywords or []) if (k.lower() in text if " " in k or not k.isascii() else k.lower() in toks or any(t.startswith(k.lower()) for t in toks))]
        if hits:
            scored.append((len(hits), c, hits))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    n, c, hits = scored[0]
    total = sum(s[0] for s in scored)
    return {"slug": c.slug, "name": c.name, "confidence": round(n / total, 2), "matched_keywords": hits,
            "method": "keyword-rules", "note": "Suggestion only. Staff review required."}


def cosine(a: Counter, b: Counter, idf: dict):
    num = sum(a[t] * b[t] * idf.get(t, 1) ** 2 for t in a if t in b)
    da = math.sqrt(sum((a[t] * idf.get(t, 1)) ** 2 for t in a))
    db = math.sqrt(sum((b[t] * idf.get(t, 1)) ** 2 for t in b))
    return num / (da * db) if da and db else 0.0


def find_duplicates(title, description, category_id, lat, lon, candidates, radius_m=200, days=60):
    """Spatial + TF-IDF text similarity over recent open reports. Returns ranked, explained matches."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    near = []
    for r in candidates:
        if r.status in ("closed", "rejected", "resolved"):
            continue
        ca = r.created_at if r.created_at.tzinfo else r.created_at.replace(tzinfo=timezone.utc)
        if ca < cutoff:
            continue
        d = haversine_m(lat, lon, r.lat, r.lon)
        if d <= radius_m:
            near.append((r, d))
    if not near:
        return []
    docs = [Counter(tokens(f"{r.title} {r.description}")) for r, _ in near]
    q = Counter(tokens(f"{title} {description}"))
    df = Counter(t for d in docs + [q] for t in d)
    n = len(docs) + 1
    idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
    out = []
    for (r, d), doc in zip(near, docs):
        sim = cosine(q, doc, idf)
        same_cat = r.category_id == category_id
        score = round(0.5 * sim + 0.3 * (1 - d / radius_m) + (0.2 if same_cat else 0), 2)
        if (same_cat and d <= 40) or sim >= 0.45 or score >= 0.55:
            out.append({"report_id": r.id, "title": r.title, "distance_m": round(d), "text_similarity": round(sim, 2),
                        "same_category": same_cat, "score": score,
                        "reason": f"{round(d)} m away, {'same' if same_cat else 'different'} category, text similarity {round(sim, 2)}"})
    out.sort(key=lambda x: -x["score"])
    return out[:5]


def estimate_urgency(category, title, description, nearby_same_count, photo_count):
    """Transparent additive score. Every point is listed so staff can see why."""
    crit = []
    base = (category.base_urgency if category else 2) * 8
    crit.append({"criterion": f"Category base urgency ({category.name if category else 'unknown'})", "points": base})
    text = f"{title} {description}".lower()
    seen = set()
    for k, (pts, why) in DANGER.items():
        if k in text and why not in seen:
            seen.add(why)
            crit.append({"criterion": f"Safety keyword: {why}", "points": pts * 6})
    if nearby_same_count:
        crit.append({"criterion": f"{nearby_same_count} similar open report(s) within 200 m", "points": min(nearby_same_count, 4) * 5})
    if photo_count:
        crit.append({"criterion": "Photo evidence attached", "points": 3})
    score = min(100, sum(c["points"] for c in crit))
    prio = "critical" if score >= 70 else "high" if score >= 50 else "medium" if score >= 28 else "low"
    return score, prio, crit


# ---------------- optional Ollama ----------------
def ollama_status():
    try:
        r = httpx.get(f"{settings.ollama_url}/api/tags", timeout=2)
        r.raise_for_status()
        models = [m["name"] for m in r.json().get("models", [])]
        return {"available": True, "url": settings.ollama_url, "models": models,
                "text_model": settings.ollama_text_model, "vision_model": settings.ollama_vision_model,
                "text_ready": any(m.startswith(settings.ollama_text_model.split(":")[0]) for m in models),
                "vision_ready": any(m.startswith(settings.ollama_vision_model.split(":")[0]) for m in models)}
    except Exception as e:  # noqa
        return {"available": False, "url": settings.ollama_url, "error": type(e).__name__, "models": [],
                "text_ready": False, "vision_ready": False,
                "hint": "Install Ollama (ollama.com, free) and run: ollama pull %s ; ollama pull %s" % (settings.ollama_text_model, settings.ollama_vision_model)}


def ollama_generate(prompt, model, images=None, timeout=120):
    body = {"model": model, "prompt": prompt, "stream": False}
    if images:
        body["images"] = images
    r = httpx.post(f"{settings.ollama_url}/api/generate", json=body, timeout=timeout)
    r.raise_for_status()
    return r.json().get("response", "").strip()


def classify_image(path, categories):
    st = ollama_status()
    if not st["available"] or not st["vision_ready"]:
        return {"available": False, "reason": "Local vision model not available", "status": st}
    slugs = [c.slug for c in categories]
    with open(path, "rb") as f:
        img = base64.b64encode(f.read()).decode()
    ans = ollama_generate("Which city problem does this photo show? Answer with exactly one word from: %s. If none, answer none." % ", ".join(slugs),
                          settings.ollama_vision_model, [img]).lower()
    pick = next((s for s in slugs if s in ans), None)
    return {"available": True, "slug": pick, "raw_answer": ans[:200], "method": f"ollama:{settings.ollama_vision_model}",
            "note": "Suggestion only. Staff review required."}
