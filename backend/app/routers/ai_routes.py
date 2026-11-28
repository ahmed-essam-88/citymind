import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import ai
from ..db import get_db
from ..models import Category, Report
from ..security import current_user, rate_limit, staff_user

router = APIRouter(prefix="/api/ai", tags=["ai"], dependencies=[Depends(rate_limit)])


@router.get("/status")
def status():
    st = ai.ollama_status()
    return {"text_classifier": {"available": True, "method": "keyword-rules (local, no model needed)"},
            "duplicate_detection": {"available": True, "method": "geo-distance + TF-IDF cosine (local)"},
            "urgency": {"available": True, "method": "transparent additive criteria"},
            "ollama": st,
            "note": "Image analysis and LLM summaries need local Ollama models. When unavailable they return available=false instead of fake output."}


@router.post("/suggest")
async def suggest(title: str = Form(""), description: str = Form(""), lat: float | None = Form(None), lon: float | None = Form(None),
                  photo: UploadFile | None = File(None), user=Depends(current_user), db: Session = Depends(get_db)):
    cats = db.scalars(select(Category)).all()
    out = {"text": ai.classify_text(title, description, cats), "image": None, "duplicates": []}
    if photo is not None and photo.filename:
        data = await photo.read()
        with tempfile.NamedTemporaryFile(suffix=".img") as t:
            t.write(data)
            t.flush()
            out["image"] = ai.classify_image(t.name, cats)
    if lat is not None and lon is not None and (title or description):
        recent = db.scalars(select(Report).where(Report.lat.between(lat - .003, lat + .003), Report.lon.between(lon - .004, lon + .004))).all()
        cat = next((c for c in cats if out["text"] and c.slug == out["text"]["slug"]), None)
        out["duplicates"] = ai.find_duplicates(title, description, cat.id if cat else 0, lat, lon, recent)
    return out


def _since(days):
    return datetime.now(timezone.utc) - timedelta(days=days)


@router.get("/recurring")
def recurring(days: int = 90, min_count: int = 3, demo: str = "exclude", user=Depends(staff_user), db: Session = Depends(get_db)):
    """Recurring problems: same category within the same ~300 m grid cell, repeated min_count+ times."""
    q = select(Report).options(selectinload(Report.category)).where(Report.created_at >= _since(days))
    if demo == "exclude":
        q = q.where(Report.is_demo == False)  # noqa
    elif demo == "only":
        q = q.where(Report.is_demo == True)  # noqa
    cells = defaultdict(list)
    for r in db.scalars(q):
        cells[(r.category.name, round(r.lat / 0.0027), round(r.lon / 0.0031))].append(r)
    out = []
    for (cat, _, _), rs in cells.items():
        if len(rs) >= min_count:
            out.append({"category": cat, "count": len(rs), "lat": sum(r.lat for r in rs) / len(rs), "lon": sum(r.lon for r in rs) / len(rs),
                        "report_ids": [r.id for r in rs], "first": min(r.created_at for r in rs).isoformat(),
                        "explanation": f"{len(rs)} '{cat}' reports within roughly 300 m in the last {days} days"})
    return sorted(out, key=lambda x: -x["count"])


@router.get("/trends")
def trends(weeks: int = 12, demo: str = "exclude", user=Depends(staff_user), db: Session = Depends(get_db)):
    q = select(Report).options(selectinload(Report.category)).where(Report.created_at >= _since(weeks * 7))
    if demo == "exclude":
        q = q.where(Report.is_demo == False)  # noqa
    elif demo == "only":
        q = q.where(Report.is_demo == True)  # noqa
    weekly = Counter()
    bycat = defaultdict(Counter)
    for r in db.scalars(q):
        wk = (r.created_at - timedelta(days=r.created_at.weekday())).date().isoformat()
        weekly[wk] += 1
        bycat[r.category.name][wk] += 1
    ws = sorted(weekly)
    half = len(ws) // 2
    movers = []
    for c, cnt in bycat.items():
        a = sum(cnt[w] for w in ws[:half])
        b = sum(cnt[w] for w in ws[half:])
        if a + b >= 3:
            movers.append({"category": c, "earlier": a, "recent": b, "change": b - a})
    return {"weekly": [{"week": w, "count": weekly[w]} for w in ws], "category_changes": sorted(movers, key=lambda m: -m["change"])}


@router.post("/summary")
def summary(days: int = 30, demo: str = "exclude", user=Depends(staff_user), db: Session = Depends(get_db)):
    """Administrative summary. Statistics are always computed from data; an LLM paragraph is added only if Ollama is available."""
    q = select(Report).options(selectinload(Report.category)).where(Report.created_at >= _since(days))
    if demo == "exclude":
        q = q.where(Report.is_demo == False)  # noqa
    elif demo == "only":
        q = q.where(Report.is_demo == True)  # noqa
    rows = db.scalars(q).all()
    total = len(rows)
    by_cat = Counter(r.category.name for r in rows)
    by_status = Counter(r.status for r in rows)
    crit = sum(1 for r in rows if r.priority in ("critical", "high") and r.status not in ("resolved", "closed", "rejected"))
    facts = [f"{total} reports in the last {days} days."]
    if total:
        facts.append("Top categories: " + ", ".join(f"{k} ({v})" for k, v in by_cat.most_common(3)) + ".")
        facts.append("Status: " + ", ".join(f"{k} {v}" for k, v in by_status.items()) + ".")
        facts.append(f"{crit} high or critical priority reports are still open.")
    res = {"method": "statistics", "facts": facts, "text": " ".join(facts), "llm": None,
           "note": "Generated from database counts. Review before acting."}
    st = ai.ollama_status()
    if total and st["available"] and st["text_ready"]:
        try:
            res["llm"] = {"model": ai.settings.ollama_text_model, "text": ai.ollama_generate(
                "Write a short neutral administrative summary for a city service manager using only these facts:\n" + "\n".join(facts), ai.settings.ollama_text_model)}
        except Exception as e:  # noqa
            res["llm"] = {"error": type(e).__name__}
    return res
