import time
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from fastapi import Cookie, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import AuditLog, User

ph = PasswordHasher()  # Argon2id
COOKIE = "citymind_session"


def hash_password(p: str) -> str:
    return ph.hash(p)


def verify_password(h: str, p: str) -> bool:
    try:
        return ph.verify(h, p)
    except (VerifyMismatchError, InvalidHashError):
        return False


def make_token(user: User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=settings.token_hours)
    return jwt.encode({"sub": str(user.id), "exp": exp}, settings.secret_key, algorithm="HS256")


def current_user_optional(request: Request, db: Session = Depends(get_db)) -> User | None:
    tok = request.cookies.get(COOKIE)
    if not tok:
        return None
    try:
        data = jwt.decode(tok, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    u = db.get(User, int(data["sub"]))
    return u if u and u.is_active else None


def current_user(u: User | None = Depends(current_user_optional)) -> User:
    if not u:
        raise HTTPException(401, "Not authenticated")
    return u


def require_roles(*roles):
    def dep(u: User = Depends(current_user)) -> User:
        if u.role not in roles:
            raise HTTPException(403, "Not allowed for your role")
        return u
    return dep


STAFF = ("admin", "dept_manager")
staff_user = require_roles("admin", "dept_manager")
admin_user = require_roles("admin")
worker_user = require_roles("field_worker", "admin", "dept_manager")


def audit(db: Session, user, action, entity="", entity_id=None, detail=None, request: Request | None = None):
    ip = request.client.host if request and request.client else ""
    db.add(AuditLog(user_id=user.id if user else None, action=action, entity=entity,
                    entity_id=entity_id, detail=detail or {}, ip=ip))


# --- tiny in-memory sliding window rate limiter (per IP + bucket) ---
_hits: dict[tuple, list] = {}


def rate_limit(request: Request, bucket="api", limit=None):
    if settings.testing and bucket != "auth-test":
        return
    limit = limit or settings.rate_limit_per_min
    key = (request.client.host if request.client else "?", bucket)
    now = time.time()
    arr = [t for t in _hits.get(key, []) if now - t < 60]
    if len(arr) >= limit:
        raise HTTPException(429, "Too many requests, slow down")
    arr.append(now)
    _hits[key] = arr


def auth_rate_limit(request: Request):
    rate_limit(request, "auth", settings.auth_rate_limit_per_min)
