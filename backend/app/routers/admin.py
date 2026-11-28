import csv
import io
from collections import Counter, defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..common import report_out
from ..db import get_db
from ..models import (ROLES, Assignment, AuditLog, Category, Department, Location, Report, User)
from ..schemas import CategoryIn, DepartmentIn, StaffCreateIn, UserAdminIn
from ..security import admin_user, audit, hash_password, rate_limit, staff_user
from .reports import apply_filters

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(rate_limit)])
OPEN = ("submitted", "under_review", "assigned", "in_progress")


def _scope(q, user: User):
    if user.role == "dept_manager" and user.department_id:
        q = q.where(Report.department_id == user.department_id)
    return q


@router.get("/stats")
def stats(demo: str = Query("exclude", pattern="^(exclude|include|only)$"), user: User = Depends(staff_user), db: Session = Depends(get_db)):
    q = _scope(apply_filters(select(Report).options(selectinload(Report.category), selectinload(Report.location)), demo=demo), user)
    rows = db.scalars(q).all()
    done = [r for r in rows if r.resolved_at]
    hrs = [(r.resolved_at - r.created_at).total_seconds() / 3600 for r in done if r.resolved_at.tzinfo or True]
    by_cat = Counter(r.category.name for r in rows)
    by_area = Counter((r.location.name if r.location else "Unassigned area") for r in rows)
    by_status = Counter(r.status for r in rows)
    rated = [r.rating for r in rows if r.rating]
    return {"total": len(rows), "open": sum(1 for r in rows if r.status in OPEN), "completed": len(done),
            "avg_resolution_hours": round(sum(hrs) / len(hrs), 1) if hrs else None,
            "avg_rating": round(sum(rated) / len(rated), 2) if rated else None,
            "by_category": [{"name": k, "count": v} for k, v in by_cat.most_common()],
            "by_area": [{"name": k, "count": v} for k, v in by_area.most_common()],
            "by_status": [{"name": k, "count": v} for k, v in by_status.items()],
            "by_priority": [{"name": k, "count": v} for k, v in Counter(r.priority for r in rows).items()]}


@router.get("/priority-queue")
def priority_queue(limit: int = 50, demo: str = Query("exclude", pattern="^(exclude|include|only)$"), user: User = Depends(staff_user), db: Session = Depends(get_db)):
    q = _scope(apply_filters(select(Report), status=",".join(OPEN), demo=demo), user)
    q = q.options(selectinload(Report.category), selectinload(Report.department), selectinload(Report.location), selectinload(Report.attachments), selectinload(Report.reporter))
    rows = db.scalars(q.order_by(Report.urgency_score.desc(), Report.created_at).limit(limit)).all()
    out = []
    for r in rows:
        d = report_out(r, True, user)
        out.append(d)
    return out


@router.get("/ai-review-queue")
def ai_queue(user: User = Depends(staff_user), db: Session = Depends(get_db)):
    q = _scope(select(Report).options(selectinload(Report.category), selectinload(Report.department), selectinload(Report.location),
                                      selectinload(Report.attachments), selectinload(Report.reporter)).where(Report.ai_review == "pending", Report.ai_category_slug.is_not(None)), user)
    return [report_out(r, True, user) for r in db.scalars(q.order_by(Report.created_at.desc()).limit(100))]


@router.get("/staff-performance")
def performance(user: User = Depends(staff_user), db: Session = Depends(get_db)):
    q = select(User).where(User.role == "field_worker")
    if user.role == "dept_manager" and user.department_id:
        q = q.where(User.department_id == user.department_id)
    out = []
    for w in db.scalars(q):
        a = db.scalars(select(Assignment).options(selectinload(Assignment.report)).where(Assignment.worker_id == w.id)).all()
        comp = [x for x in a if x.completed_at]
        hrs = [(x.completed_at - x.created_at).total_seconds() / 3600 for x in comp]
        ratings = [x.report.rating for x in comp if x.report.rating]
        out.append({"id": w.id, "name": w.name, "assigned": len(a), "completed": len(comp),
                    "open": len(a) - len(comp), "avg_hours": round(sum(hrs) / len(hrs), 1) if hrs else None,
                    "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None})
    return out


@router.get("/workers")
def workers(user: User = Depends(staff_user), db: Session = Depends(get_db)):
    q = select(User).where(User.role == "field_worker", User.is_active == True)  # noqa
    if user.role == "dept_manager" and user.department_id:
        q = q.where(User.department_id == user.department_id)
    return [{"id": w.id, "name": w.name, "department_id": w.department_id} for w in db.scalars(q)]


@router.get("/export/reports.csv")
def export_csv(status: str | None = None, category: str | None = None, priority: str | None = None,
               demo: str = Query("exclude", pattern="^(exclude|include|only)$"), request: Request = None,
               user: User = Depends(staff_user), db: Session = Depends(get_db)):
    q = _scope(apply_filters(select(Report).options(selectinload(Report.category), selectinload(Report.department), selectinload(Report.location)),
                             status, category, priority, demo=demo), user)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "title", "category", "department", "neighborhood", "status", "priority", "urgency_score", "lat", "lon", "created_at", "resolved_at", "rating", "demo"])

    def safe(v):  # neutralise spreadsheet formula injection
        v = "" if v is None else str(v)
        return "'" + v if v[:1] in "=+-@\t\r" else v
    for r in db.scalars(q.order_by(Report.id)):
        w.writerow([r.id, safe(r.title), r.category.name, r.department.name if r.department else "", r.location.name if r.location else "",
                    r.status, r.priority, r.urgency_score, r.lat, r.lon, r.created_at.isoformat(), r.resolved_at.isoformat() if r.resolved_at else "", r.rating or "", r.is_demo])
    audit(db, user, "export.reports", "report", None, request=request)
    db.commit()
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=citymind-reports.csv"})


# ---- departments ----
@router.get("/departments")
def departments(user: User = Depends(staff_user), db: Session = Depends(get_db)):
    return [{"id": d.id, "name": d.name, "description": d.description} for d in db.scalars(select(Department).order_by(Department.name))]


@router.post("/departments", status_code=201)
def add_dept(body: DepartmentIn, request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    if db.scalar(select(Department).where(Department.name == body.name)):
        raise HTTPException(409, "Department exists")
    d = Department(name=body.name, description=body.description)
    db.add(d)
    db.flush()
    audit(db, user, "department.create", "department", d.id, request=request)
    db.commit()
    return {"id": d.id}


@router.put("/departments/{did}")
def edit_dept(did: int, body: DepartmentIn, request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    d = db.get(Department, did)
    if not d:
        raise HTTPException(404)
    d.name, d.description = body.name, body.description
    audit(db, user, "department.update", "department", did, request=request)
    db.commit()
    return {"ok": True}


@router.delete("/departments/{did}")
def del_dept(did: int, request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    d = db.get(Department, did)
    if not d:
        raise HTTPException(404)
    if db.scalar(select(func.count()).select_from(Report).where(Report.department_id == did)):
        raise HTTPException(409, "Department has reports; reassign them first")
    for u in db.scalars(select(User).where(User.department_id == did)):
        u.department_id = None
    for c in db.scalars(select(Category).where(Category.department_id == did)):
        c.department_id = None
    db.delete(d)
    audit(db, user, "department.delete", "department", did, request=request)
    db.commit()
    return {"ok": True}


# ---- categories ----
@router.post("/categories", status_code=201)
def add_cat(body: CategoryIn, request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    if db.scalar(select(Category).where(Category.slug == body.slug)):
        raise HTTPException(409, "Category slug exists")
    c = Category(**body.model_dump())
    db.add(c)
    db.flush()
    audit(db, user, "category.create", "category", c.id, request=request)
    db.commit()
    return {"id": c.id}


@router.put("/categories/{cid}")
def edit_cat(cid: int, body: CategoryIn, request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    c = db.get(Category, cid)
    if not c:
        raise HTTPException(404)
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    audit(db, user, "category.update", "category", cid, request=request)
    db.commit()
    return {"ok": True}


# ---- users ----
@router.get("/users")
def users(role: str | None = None, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    q = select(User).options(selectinload(User.department)).order_by(User.created_at.desc())
    if role:
        q = q.where(User.role == role)
    return [{"id": u.id, "email": u.email, "name": u.name, "role": u.role, "is_active": u.is_active,
             "department": u.department.name if u.department else None, "department_id": u.department_id,
             "created_at": u.created_at.isoformat()} for u in db.scalars(q.limit(500))]


@router.patch("/users/{uid}")
def edit_user(uid: int, body: UserAdminIn, request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    u = db.get(User, uid)
    if not u:
        raise HTTPException(404)
    if u.id == user.id and (body.role not in (None, "admin") or body.is_active is False):
        raise HTTPException(409, "You cannot demote or deactivate yourself")
    if body.role is not None:
        if body.role not in ROLES:
            raise HTTPException(422, "Unknown role")
        u.role = body.role
    if body.department_id is not None:
        u.department_id = body.department_id or None
    if body.is_active is not None:
        u.is_active = body.is_active
    audit(db, user, "user.update", "user", uid, body.model_dump(exclude_none=True), request)
    db.commit()
    return {"ok": True}


@router.post("/users", status_code=201)
def create_staff(body: StaffCreateIn, request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    if body.role not in ROLES:
        raise HTTPException(422, "Unknown role")
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, "Email already registered")
    u = User(email=body.email.lower(), name=body.name, password_hash=hash_password(body.password), role=body.role, department_id=body.department_id)
    db.add(u)
    db.flush()
    audit(db, user, "user.create", "user", u.id, {"role": body.role}, request)
    db.commit()
    return {"id": u.id}


# ---- neighborhoods (real boundaries are imported by the owner as GeoJSON) ----
@router.post("/neighborhoods/import", status_code=201)
def import_geojson(fc: dict, request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    feats = fc.get("features") if fc.get("type") == "FeatureCollection" else None
    if not feats:
        raise HTTPException(422, "Send a GeoJSON FeatureCollection")
    n = 0
    for f in feats:
        g = f.get("geometry") or {}
        if g.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        name = (f.get("properties") or {}).get("name") or (f.get("properties") or {}).get("name:en") or f"Area {n + 1}"
        db.add(Location(name=str(name)[:160], geojson=g, is_demo=False))
        n += 1
    audit(db, user, "neighborhood.import", "location", None, {"count": n}, request)
    db.commit()
    return {"imported": n}


@router.get("/audit-logs")
def audit_logs(action: str | None = None, limit: int = Query(100, le=500), user: User = Depends(admin_user), db: Session = Depends(get_db)):
    q = select(AuditLog).options(selectinload(AuditLog.user)).order_by(AuditLog.id.desc()).limit(limit)
    if action:
        q = q.where(AuditLog.action.like(f"{action}%"))
    return [{"id": a.id, "user": a.user.email if a.user else None, "action": a.action, "entity": a.entity, "entity_id": a.entity_id,
             "detail": a.detail, "ip": a.ip, "at": a.created_at.isoformat()} for a in db.scalars(q)]


# ---- demo data (fictional, flagged is_demo, hidden from live views unless "include demo" is ticked) ----
@router.post("/demo/seed")
def demo_seed(request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    from ..cli import seed_demo
    pw = seed_demo()
    audit(db, user, "demo.seed", request=request)
    db.commit()
    if pw is None:
        raise HTTPException(409, "Demo data already loaded")
    return {"password": pw, "accounts": ["citizen1@demo.citymind.local", "worker1@demo.citymind.local", "manager@demo.citymind.local"],
            "note": "Shown once. Demo accounts are fictional; clear the demo data to deactivate them."}


@router.post("/demo/clear")
def demo_clear(request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    from ..cli import clear_demo
    clear_demo()
    audit(db, user, "demo.clear", request=request)
    db.commit()
    return {"ok": True}
