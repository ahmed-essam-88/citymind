from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Notification, User
from ..schemas import LoginIn, ProfileIn, RegisterIn
from ..security import COOKIE, audit, auth_rate_limit, current_user, hash_password, make_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def user_out(u: User):
    return {"id": u.id, "email": u.email, "name": u.name, "phone": u.phone, "role": u.role,
            "department_id": u.department_id, "department": u.department.name if u.department else None}


def _set_cookie(resp: Response, u: User):
    resp.set_cookie(COOKIE, make_token(u), httponly=True, samesite="lax", secure=settings.cookie_secure,
                    max_age=settings.token_hours * 3600, path="/")


@router.post("/register", status_code=201, dependencies=[Depends(auth_rate_limit)])
def register(body: RegisterIn, request: Request, resp: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    u = User(email=email, name=body.name.strip(), phone=body.phone, password_hash=hash_password(body.password),
             role="admin" if email in settings.admin_emails else "citizen")
    db.add(u)
    db.flush()
    audit(db, u, "user.register", "user", u.id, request=request)
    db.commit()
    _set_cookie(resp, u)
    return user_out(u)


@router.post("/login", dependencies=[Depends(auth_rate_limit)])
def login(body: LoginIn, request: Request, resp: Response, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    if not u or not u.is_active or not verify_password(u.password_hash, body.password):
        audit(db, None, "auth.login_failed", "user", None, {"email": body.email.lower()}, request)
        db.commit()
        raise HTTPException(401, "Wrong email or password")
    audit(db, u, "auth.login", "user", u.id, request=request)
    db.commit()
    _set_cookie(resp, u)
    return user_out(u)


@router.post("/logout")
def logout(resp: Response):
    resp.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(u: User = Depends(current_user)):
    return user_out(u)


@router.patch("/me")
def update_me(body: ProfileIn, request: Request, u: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.name:
        u.name = body.name.strip()
    if body.phone is not None:
        u.phone = body.phone
    if body.password:
        u.password_hash = hash_password(body.password)
        audit(db, u, "user.password_change", "user", u.id, request=request)
    db.commit()
    return user_out(u)


@router.get("/notifications")
def notifications(u: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Notification).where(Notification.user_id == u.id).order_by(Notification.created_at.desc()).limit(50)).all()
    return [{"id": n.id, "title": n.title, "body": n.body, "report_id": n.report_id, "read": n.read,
             "created_at": n.created_at.isoformat()} for n in rows]


@router.post("/notifications/read")
def read_all(u: User = Depends(current_user), db: Session = Depends(get_db)):
    for n in db.scalars(select(Notification).where(Notification.user_id == u.id, Notification.read == False)):  # noqa
        n.read = True
    db.commit()
    return {"ok": True}
