import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .geo import geometry_contains
from .models import Attachment, Location, Notification, Report, StatusHistory, User, now

ALLOWED = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def notify(db: Session, user_id, title, body="", report_id=None):
    if user_id:
        db.add(Notification(user_id=user_id, title=title, body=body, report_id=report_id))


def notify_staff(db: Session, title, body, report_id, department_id=None):
    q = select(User).where(User.is_active == True, User.role.in_(["admin", "dept_manager"]))  # noqa
    for u in db.scalars(q):
        if u.role == "admin" or u.department_id in (None, department_id):
            notify(db, u.id, title, body, report_id)


async def save_image(db: Session, report: Report, f: UploadFile, kind: str, user: User | None) -> Attachment:
    """Validate by actual content (Pillow), re-encode to strip metadata/EXIF, store under random name."""
    if f.content_type not in ALLOWED:
        raise HTTPException(415, "Only JPEG, PNG or WebP images are accepted")
    data = await f.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"Image larger than {settings.max_upload_mb} MB")
    import io
    try:
        im = Image.open(io.BytesIO(data))
        im.verify()
        im = Image.open(io.BytesIO(data))
        im.thumbnail((1920, 1920))
        fmt = "PNG" if f.content_type == "image/png" else "WEBP" if f.content_type == "image/webp" else "JPEG"
        if fmt == "JPEG" and im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        out = io.BytesIO()
        im.save(out, fmt)
    except Exception:
        raise HTTPException(400, "File is not a valid image")
    name = uuid.uuid4().hex + ALLOWED[f.content_type]
    blob = None
    if settings.storage == "db":
        blob = out.getvalue()
    else:
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        Path(settings.upload_dir, name).write_bytes(out.getvalue())
    a = Attachment(data=blob, report_id=report.id, kind=kind, filename=(f.filename or "image")[:200], stored_name=name,
                   mime=f.content_type, size=len(out.getvalue()), uploaded_by=user.id if user else None)
    db.add(a)
    return a


def locate(db: Session, lat, lon):
    for loc in db.scalars(select(Location)):
        if loc.geojson and geometry_contains(loc.geojson, lat, lon):
            return loc
    return None


def set_status(db: Session, report: Report, new, user, note=""):
    old = report.status
    if old == new:
        return
    report.status = new
    if new in ("resolved", "closed") and not report.resolved_at:
        report.resolved_at = now()
    if new not in ("resolved", "closed"):
        report.resolved_at = None
    db.add(StatusHistory(report_id=report.id, old_status=old, new_status=new, changed_by=user.id if user else None, note=note))
    notify(db, report.reporter_id, f"Report #{report.id} is now: {new.replace('_', ' ')}", note, report.id)


def report_out(r: Report, detail=False, viewer: User | None = None):
    staff = viewer and viewer.role in ("admin", "dept_manager", "field_worker")
    d = {
        "id": r.id, "title": r.title, "description": r.description, "status": r.status, "priority": r.priority,
        "urgency_score": r.urgency_score, "lat": r.lat, "lon": r.lon, "address": r.address,
        "category": {"id": r.category.id, "slug": r.category.slug, "name": r.category.name} if r.category else None,
        "department": r.department.name if r.department else None,
        "neighborhood": r.location.name if r.location else None,
        "created_at": r.created_at.isoformat(), "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        "resolved_at": r.resolved_at.isoformat() if r.resolved_at else None,
        "is_demo": r.is_demo, "rating": r.rating,
        "photos": [{"id": a.id, "kind": a.kind, "url": f"/api/files/{a.stored_name}"} for a in r.attachments],
    }
    if detail:
        d["urgency_explanation"] = r.urgency_explanation
        d["rating_comment"] = r.rating_comment
        d["duplicate_of_id"] = r.duplicate_of_id
        d["duplicate_score"] = r.duplicate_score
        d["ai"] = {"suggested_category": r.ai_category_slug, "method": r.ai_method, "review": r.ai_review,
                   "note": "AI output is advisory and must be reviewed by authorized staff."}
    if staff:
        d["reporter"] = {"id": r.reporter.id, "name": r.reporter.name} if r.reporter else None
    return d
