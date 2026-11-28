import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from .. import ai
from ..common import locate, notify, notify_staff, report_out, save_image, set_status
from ..config import settings
from ..db import get_db
from ..geo import haversine_m, valid_coords
from ..models import (STATUSES, Assignment, Attachment, Category, Comment, Report, StatusHistory, User)
from ..schemas import AIReviewIn, AssignIn, CommentIn, RateIn, StatusIn
from ..security import audit, current_user, current_user_optional, rate_limit, staff_user

router = APIRouter(prefix="/api", tags=["reports"], dependencies=[Depends(rate_limit)])


def _opts():
    return [selectinload(Report.category), selectinload(Report.department), selectinload(Report.location),
            selectinload(Report.attachments), selectinload(Report.reporter)]


def apply_filters(q, status=None, category=None, priority=None, date_from=None, date_to=None, bbox=None, text=None, demo="exclude"):
    if status:
        q = q.where(Report.status.in_(status.split(",")))
    if category:
        q = q.join(Category, Category.id == Report.category_id).where(Category.slug.in_(category.split(",")))
    if priority:
        q = q.where(Report.priority.in_(priority.split(",")))
    if date_from:
        q = q.where(Report.created_at >= date_from)
    if date_to:
        q = q.where(Report.created_at < date_to + timedelta(days=1))
    if bbox:
        try:
            s, w, n, e = [float(x) for x in bbox.split(",")]
        except ValueError:
            raise HTTPException(422, "bbox must be south,west,north,east")
        q = q.where(Report.lat.between(s, n), Report.lon.between(w, e))
    if text:
        like = f"%{text.lower()}%"
        q = q.where(or_(func.lower(Report.title).like(like), func.lower(Report.description).like(like), func.lower(Report.address).like(like)))
    if demo == "exclude":
        q = q.where(Report.is_demo == False)  # noqa
    elif demo == "only":
        q = q.where(Report.is_demo == True)  # noqa
    return q


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    return [{"id": c.id, "slug": c.slug, "name": c.name, "department_id": c.department_id, "base_urgency": c.base_urgency}
            for c in db.scalars(select(Category).order_by(Category.name))]


@router.get("/reports")
def list_reports(status: str | None = None, category: str | None = None, priority: str | None = None,
                 date_from: datetime | None = None, date_to: datetime | None = None, bbox: str | None = None,
                 q: str | None = None, mine: bool = False, near_lat: float | None = None, near_lon: float | None = None,
                 radius_m: int = Query(1000, le=20000), demo: str = Query("exclude", pattern="^(exclude|include|only)$"),
                 limit: int = Query(100, le=500), offset: int = 0,
                 user: User | None = Depends(current_user_optional), db: Session = Depends(get_db)):
    qq = apply_filters(select(Report).options(*_opts()), status, category, priority, date_from, date_to, bbox, q, demo)
    if mine:
        if not user:
            raise HTTPException(401, "Login required")
        qq = qq.where(Report.reporter_id == user.id)
    if near_lat is not None and near_lon is not None:
        deg = radius_m / 111000
        qq = qq.where(Report.lat.between(near_lat - deg, near_lat + deg), Report.lon.between(near_lon - deg * 1.3, near_lon + deg * 1.3))
    total = db.scalar(select(func.count()).select_from(qq.order_by(None).subquery()))
    rows = db.scalars(qq.order_by(Report.created_at.desc()).limit(limit).offset(offset)).unique().all()
    items = [report_out(r, viewer=user) for r in rows]
    if near_lat is not None and near_lon is not None:
        for it in items:
            it["distance_m"] = round(haversine_m(near_lat, near_lon, it["lat"], it["lon"]))
        items = [i for i in items if i["distance_m"] <= radius_m]
        items.sort(key=lambda i: i["distance_m"])
    return {"total": total, "items": items}


@router.post("/reports", status_code=201)
async def create_report(request: Request, title: str = Form(..., min_length=3, max_length=200), description: str = Form("", max_length=5000),
                        category_id: int | None = Form(None), lat: float = Form(...), lon: float = Form(...), address: str = Form("", max_length=300),
                        photos: list[UploadFile] = File(default=[]), user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not valid_coords(lat, lon):
        raise HTTPException(422, "Invalid coordinates")
    if len(photos) > 5:
        raise HTTPException(422, "At most 5 photos")
    cats = db.scalars(select(Category)).all()
    suggestion = ai.classify_text(title, description, cats)
    cat = next((c for c in cats if c.id == category_id), None) if category_id else None
    if category_id and not cat:
        raise HTTPException(422, "Unknown category")
    if not cat:
        if not suggestion:
            raise HTTPException(422, "Please choose a category (automatic classification found no match)")
        cat = next(c for c in cats if c.slug == suggestion["slug"])
    recent = db.scalars(select(Report).where(Report.lat.between(lat - 0.003, lat + 0.003), Report.lon.between(lon - 0.004, lon + 0.004))).all()
    dups = ai.find_duplicates(title, description, cat.id, lat, lon, recent)
    score, prio, crit = ai.estimate_urgency(cat, title, description, len(dups), len(photos))
    loc = locate(db, lat, lon)
    r = Report(title=title.strip(), description=description.strip(), category_id=cat.id, lat=lat, lon=lon, address=address,
               reporter_id=user.id, department_id=cat.department_id, location_id=loc.id if loc else None,
               urgency_score=score, urgency_explanation=crit, priority=prio,
               ai_category_slug=suggestion["slug"] if suggestion else None, ai_method=suggestion["method"] if suggestion else None,
               duplicate_of_id=dups[0]["report_id"] if dups else None, duplicate_score=dups[0]["score"] if dups else None)
    db.add(r)
    db.flush()
    for p in photos:
        await save_image(db, r, p, "report", user)
    db.add(StatusHistory(report_id=r.id, old_status=None, new_status="submitted", changed_by=user.id, note="Report created"))
    notify(db, user.id, f"Report #{r.id} received", "We will notify you when its status changes.", r.id)
    notify_staff(db, f"New {prio} report: {r.title}", f"{cat.name} (#{r.id})", r.id, r.department_id)
    audit(db, user, "report.create", "report", r.id, {"category": cat.slug, "priority": prio}, request)
    db.commit()
    r = db.scalars(select(Report).options(*_opts()).where(Report.id == r.id)).one()
    out = report_out(r, True, user)
    out["possible_duplicates"] = dups
    return out


@router.get("/reports/{rid}")
def get_report(rid: int, user: User | None = Depends(current_user_optional), db: Session = Depends(get_db)):
    r = db.scalars(select(Report).options(*_opts()).where(Report.id == rid)).first()
    if not r:
        raise HTTPException(404, "Report not found")
    out = report_out(r, True, user)
    out["history"] = [{"old": h.old_status, "new": h.new_status, "note": h.note, "at": h.created_at.isoformat()}
                      for h in db.scalars(select(StatusHistory).where(StatusHistory.report_id == rid).order_by(StatusHistory.created_at, StatusHistory.id))]
    out["comments"] = [{"id": c.id, "user": c.user.name, "role": c.user.role, "body": c.body, "at": c.created_at.isoformat()}
                       for c in db.scalars(select(Comment).options(selectinload(Comment.user)).where(Comment.report_id == rid).order_by(Comment.created_at))]
    if user and user.role in ("admin", "dept_manager", "field_worker"):
        out["assignments"] = [{"id": a.id, "worker": a.worker.name, "worker_id": a.worker_id, "status": a.status, "notes": a.work_notes,
                               "created_at": a.created_at.isoformat()} for a in db.scalars(select(Assignment).options(selectinload(Assignment.worker)).where(Assignment.report_id == rid))]
    return out


@router.post("/reports/{rid}/comments", status_code=201)
def add_comment(rid: int, body: CommentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = db.get(Report, rid)
    if not r:
        raise HTTPException(404, "Report not found")
    db.add(Comment(report_id=rid, user_id=user.id, body=body.body.strip()))
    if user.id != r.reporter_id:
        notify(db, r.reporter_id, f"New comment on report #{rid}", body.body[:120], rid)
    db.commit()
    return {"ok": True}


@router.post("/reports/{rid}/rating")
def rate(rid: int, body: RateIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = db.get(Report, rid)
    if not r or r.reporter_id != user.id:
        raise HTTPException(404, "Report not found")
    if r.status not in ("resolved", "closed"):
        raise HTTPException(409, "You can rate a service once it is completed")
    if r.rating:
        raise HTTPException(409, "Already rated")
    r.rating, r.rating_comment = body.rating, body.comment
    audit(db, user, "report.rate", "report", rid, {"rating": body.rating}, request)
    db.commit()
    return {"ok": True}


def _can_manage(user: User, r: Report):
    if user.role == "dept_manager" and user.department_id and r.department_id != user.department_id:
        raise HTTPException(403, "This report belongs to another department")


@router.patch("/reports/{rid}/status")
def change_status(rid: int, body: StatusIn, request: Request, user: User = Depends(staff_user), db: Session = Depends(get_db)):
    if body.status not in STATUSES:
        raise HTTPException(422, "Unknown status")
    r = db.get(Report, rid)
    if not r:
        raise HTTPException(404, "Report not found")
    _can_manage(user, r)
    old = r.status
    set_status(db, r, body.status, user, body.note)
    audit(db, user, "report.status", "report", rid, {"from": old, "to": body.status}, request)
    db.commit()
    return {"ok": True, "status": r.status}


@router.post("/reports/{rid}/assign")
def assign(rid: int, body: AssignIn, request: Request, user: User = Depends(staff_user), db: Session = Depends(get_db)):
    r = db.get(Report, rid)
    w = db.get(User, body.worker_id)
    if not r or not w or w.role != "field_worker" or not w.is_active:
        raise HTTPException(404, "Report or active field worker not found")
    _can_manage(user, r)
    db.add(Assignment(report_id=rid, worker_id=w.id, assigned_by=user.id, work_notes=body.note))
    set_status(db, r, "assigned", user, f"Assigned to {w.name}")
    notify(db, w.id, f"New task: report #{rid}", r.title, rid)
    audit(db, user, "report.assign", "report", rid, {"worker_id": w.id}, request)
    db.commit()
    return {"ok": True}


@router.post("/reports/{rid}/ai-review")
def ai_review(rid: int, body: AIReviewIn, request: Request, user: User = Depends(staff_user), db: Session = Depends(get_db)):
    r = db.get(Report, rid)
    if not r:
        raise HTTPException(404, "Report not found")
    _can_manage(user, r)
    if body.decision not in ("approved", "rejected"):
        raise HTTPException(422, "decision must be approved or rejected")
    r.ai_review, r.ai_reviewed_by = body.decision, user.id
    if body.decision == "approved" and r.ai_category_slug:
        c = db.scalar(select(Category).where(Category.slug == (body.category_slug or r.ai_category_slug)))
        if c:
            r.category_id, r.department_id = c.id, c.department_id
    audit(db, user, "report.ai_review", "report", rid, {"decision": body.decision}, request)
    db.commit()
    return {"ok": True}


@router.get("/files/{name}")
def get_file(name: str, db: Session = Depends(get_db)):
    if not re.fullmatch(r"[0-9a-f]{32}\.(jpg|png|webp)", name):
        raise HTTPException(404)
    a = db.scalar(select(Attachment).where(Attachment.stored_name == name))
    if a and a.data:
        return Response(a.data, media_type=a.mime, headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})
    p = Path(settings.upload_dir, name)
    if not p.exists():
        raise HTTPException(404)
    return FileResponse(p, headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})
