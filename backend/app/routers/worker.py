from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..common import notify, notify_staff, report_out, save_image, set_status
from ..db import get_db
from ..models import Assignment, Report, User
from ..schemas import ProgressIn
from ..security import audit, rate_limit, require_roles

router = APIRouter(prefix="/api/worker", tags=["field worker"], dependencies=[Depends(rate_limit)])
worker = require_roles("field_worker")


@router.get("/tasks")
def my_tasks(user: User = Depends(worker), db: Session = Depends(get_db)):
    rows = db.scalars(select(Assignment).options(selectinload(Assignment.report).selectinload(Report.category),
                                                  selectinload(Assignment.report).selectinload(Report.attachments),
                                                  selectinload(Assignment.report).selectinload(Report.department),
                                                  selectinload(Assignment.report).selectinload(Report.location))
                      .where(Assignment.worker_id == user.id).order_by(Assignment.created_at.desc())).all()
    return [{"assignment_id": a.id, "status": a.status, "notes": a.work_notes, "created_at": a.created_at.isoformat(),
             "completed_at": a.completed_at.isoformat() if a.completed_at else None, "report": report_out(a.report)} for a in rows]


def _mine(db, user, aid):
    a = db.get(Assignment, aid)
    if not a or a.worker_id != user.id:
        raise HTTPException(404, "Task not found")
    return a


@router.post("/tasks/{aid}/progress")
def progress(aid: int, body: ProgressIn, request: Request, user: User = Depends(worker), db: Session = Depends(get_db)):
    a = _mine(db, user, aid)
    if body.status not in ("in_progress", "completed"):
        raise HTTPException(422, "status must be in_progress or completed")
    if body.status == "completed":
        has_evidence = any(x.kind == "completion" for x in a.report.attachments)
        if not has_evidence:
            raise HTTPException(409, "Upload completion evidence (a photo) before marking the task completed")
    if body.notes:
        a.work_notes = (a.work_notes + "\n" if a.work_notes else "") + f"[{user.name}] {body.notes}"
    a.status = body.status
    if body.status == "completed":
        a.completed_at = datetime.now(timezone.utc)
        set_status(db, a.report, "resolved", user, body.notes or "Work completed by field worker")
        notify_staff(db, f"Report #{a.report_id} completed, please verify", a.report.title, a.report_id, a.report.department_id)
    else:
        set_status(db, a.report, "in_progress", user, body.notes or "Work started")
    audit(db, user, "task.progress", "assignment", aid, {"status": body.status}, request)
    db.commit()
    return {"ok": True}


@router.post("/tasks/{aid}/evidence", status_code=201)
async def evidence(aid: int, request: Request, photo: UploadFile = File(...), note: str = Form(""),
                   user: User = Depends(worker), db: Session = Depends(get_db)):
    a = _mine(db, user, aid)
    await save_image(db, a.report, photo, "completion", user)
    if note:
        a.work_notes = (a.work_notes + "\n" if a.work_notes else "") + f"[{user.name}] {note}"
    audit(db, user, "task.evidence", "assignment", aid, request=request)
    db.commit()
    return {"ok": True}
