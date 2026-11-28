"""Command line: python -m app.cli create-admin | seed-demo | clear-demo"""
import getpass
import random
import secrets
import sys
from datetime import timedelta

from sqlalchemy import delete, select

from . import ai
from .config import settings
from .db import Base, SessionLocal, engine
from .models import (Assignment, Category, Comment, Department, Location, Notification, Report, StatusHistory, User, now)
from .security import hash_password

DEPARTMENTS = {
    "Roads & Transport": "Potholes, road damage, traffic signs and signals",
    "Sanitation": "Garbage collection and street cleaning",
    "Water & Sewage": "Water leaks, drainage and sewage",
    "Electricity & Lighting": "Streetlights and public electrical hazards",
    "Parks & Environment": "Public parks, trees and green spaces",
    "General Services": "Anything else that needs the municipality",
}
# keywords include English and Arabic words; admins can edit them in the dashboard
CATEGORIES = [
    ("garbage", "Garbage / waste", "Sanitation", 2, ["garbage", "trash", "waste", "rubbish", "litter", "dump", "bin", "قمامة", "زبالة", "مخلفات", "نفايات"]),
    ("road_damage", "Damaged road / pothole", "Roads & Transport", 3, ["pothole", "road", "crack", "asphalt", "sidewalk", "hole", "حفرة", "طريق", "رصيف", "كسر"]),
    ("streetlight", "Broken streetlight", "Electricity & Lighting", 3, ["streetlight", "street light", "lamp", "dark", "light", "pole", "عمود", "إنارة", "انارة", "كشاف"]),
    ("water_leak", "Water leak", "Water & Sewage", 4, ["leak", "pipe", "water", "burst", "flood", "تسريب", "مياه", "ماسورة", "كسر مياه"]),
    ("sewage", "Sewage / drainage", "Water & Sewage", 4, ["sewage", "drain", "manhole", "overflow", "sewer", "صرف", "بالوعة", "مجاري"]),
    ("traffic_sign", "Traffic sign / signal", "Roads & Transport", 3, ["traffic", "signal", "sign", "stop sign", "إشارة", "اشارة", "لافتة"]),
    ("park", "Park / tree issue", "Parks & Environment", 1, ["park", "tree", "branch", "bench", "playground", "garden", "شجرة", "حديقة", "ملعب"]),
    ("other", "Other infrastructure issue", "General Services", 2, ["other"]),
]


def ensure_reference_data(db):
    deps = {}
    for n, d in DEPARTMENTS.items():
        dep = db.scalar(select(Department).where(Department.name == n))
        if not dep:
            dep = Department(name=n, description=d)
            db.add(dep)
            db.flush()
        deps[n] = dep
    for slug, name, dep, urg, kw in CATEGORIES:
        if not db.scalar(select(Category).where(Category.slug == slug)):
            db.add(Category(slug=slug, name=name, department_id=deps[dep].id, base_urgency=urg, keywords=kw))
    if settings.admin_email and settings.admin_password and not db.scalar(select(User).where(User.email == settings.admin_email.lower())):
        db.add(User(email=settings.admin_email.lower(), name="Administrator", password_hash=hash_password(settings.admin_password), role="admin", email_verified=True))
    db.commit()


def create_admin():
    email = input("Admin email: ").strip().lower()
    name = input("Name: ").strip() or "Administrator"
    pw = getpass.getpass("Password (min 8): ")
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.email == email))
        if u:
            u.role, u.password_hash = "admin", hash_password(pw)
        else:
            db.add(User(email=email, name=name, password_hash=hash_password(pw), role="admin", email_verified=True))
        db.commit()
    print("Admin saved:", email)


# DEMO DATA: invented, clearly flagged is_demo=True, hidden from live views by default.
DEMO_CENTER = (31.2001, 29.9187)  # demo area only; not real neighborhood boundaries
DEMO_TEXT = {
    "garbage": ["Overflowing bins on the corner", "Trash piled up beside the market", "Illegal dumping on empty lot"],
    "road_damage": ["Deep pothole damaging cars", "Cracked sidewalk near the school", "Road surface collapsing at junction"],
    "streetlight": ["Streetlight out for a week", "Dark street, lamp pole broken", "Flickering lights near the park"],
    "water_leak": ["Water leaking from a burst pipe", "Pipe leak flooding the pavement"],
    "sewage": ["Manhole overflow smells and floods road", "Blocked drain after rain"],
    "traffic_sign": ["Stop sign knocked down", "Traffic signal not working at crossing"],
    "park": ["Fallen tree branch blocks the path", "Broken bench in the park"],
}


def seed_demo(pw: str | None = None):
    """Creates fictional demo records. Returns the demo password (None if demo data already existed)."""
    rnd = random.Random(42)
    pw = pw or __import__("os").environ.get("DEMO_PASSWORD") or secrets.token_urlsafe(9) + "9a"
    with SessionLocal() as db:
        ensure_reference_data(db)
        if db.scalar(select(Report).where(Report.is_demo == True)):  # noqa
            print("Demo data already present. Run clear-demo first.")
            return None
        cats = {c.slug: c for c in db.scalars(select(Category))}
        deps = {d.name: d for d in db.scalars(select(Department))}
        la, lo = DEMO_CENTER
        for i, (nm, dy, dx) in enumerate([("Demo North", .006, 0), ("Demo South", -.006, 0), ("Demo East", 0, .007), ("Demo West", 0, -.007)]):
            s, n, w, e = la + dy - .006, la + dy + .006, lo + dx - .007, lo + dx + .007
            db.add(Location(name=nm + " (demo area)", is_demo=True, geojson={"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}))
        db.flush()

        def user(email, name, role, dep=None):
            u = db.scalar(select(User).where(User.email == email))
            if not u:
                u = User(email=email, name=name, role=role, password_hash=hash_password(pw), department_id=deps[dep].id if dep else None, email_verified=True)
                db.add(u)
                db.flush()
            else:
                u.is_active, u.password_hash = True, hash_password(pw)
            return u
        citizens = [user(f"citizen{i}@demo.citymind.local", f"Demo Citizen {i}", "citizen") for i in range(1, 4)]
        workers = [user(f"worker{i}@demo.citymind.local", f"Demo Worker {i}", "field_worker", d) for i, d in enumerate(["Roads & Transport", "Sanitation", "Water & Sewage"], 1)]
        user("manager@demo.citymind.local", "Demo Department Manager", "dept_manager", "Roads & Transport")
        db.flush()
        locs = db.scalars(select(Location).where(Location.is_demo == True)).all()  # noqa
        from .geo import geometry_contains
        hot = [(la + .002, lo + .003), (la - .004, lo - .002)]
        slugs = list(DEMO_TEXT)
        for k in range(70):
            slug = rnd.choice(slugs)
            c = cats[slug]
            if rnd.random() < .45:
                h = rnd.choice(hot)
                lat, lon = h[0] + rnd.gauss(0, .0007), h[1] + rnd.gauss(0, .0008)
                slug = rnd.choice(["garbage", "road_damage"])
                c = cats[slug]
            else:
                lat, lon = la + rnd.uniform(-.012, .012), lo + rnd.uniform(-.014, .014)
            title = rnd.choice(DEMO_TEXT[slug])
            age = rnd.randint(0, 80)
            created = now() - timedelta(days=age, hours=rnd.randint(0, 20))
            score, prio, crit = ai.estimate_urgency(c, title, "", 0, 0)
            status = rnd.choices(["submitted", "under_review", "assigned", "in_progress", "resolved", "closed"], [3, 2, 2, 2, 4, 2])[0] if age > 3 else "submitted"
            loc = next((l for l in locs if geometry_contains(l.geojson, lat, lon)), None)
            r = Report(title=title, description="Demo record", category_id=c.id, department_id=c.department_id, lat=lat, lon=lon, address="Demo location",
                       location_id=loc.id if loc else None, reporter_id=rnd.choice(citizens).id, is_demo=True, urgency_score=score, priority=prio,
                       urgency_explanation=crit, status=status, created_at=created, updated_at=created, ai_category_slug=slug, ai_method="keyword-rules")
            if status in ("resolved", "closed"):
                r.resolved_at = created + timedelta(hours=rnd.randint(6, 240))
                if rnd.random() < .6:
                    r.rating = rnd.choice([3, 4, 4, 5, 5, 2])
            db.add(r)
            db.flush()
            db.add(StatusHistory(report_id=r.id, new_status="submitted", note="Demo record", created_at=created))
            if status in ("assigned", "in_progress", "resolved", "closed"):
                w = rnd.choice(workers)
                a = Assignment(report_id=r.id, worker_id=w.id, status="completed" if r.resolved_at else "assigned", created_at=created + timedelta(hours=2),
                               completed_at=r.resolved_at)
                db.add(a)
        db.commit()
    print("Demo data created (flagged is_demo). Demo accounts: citizen1..3@, worker1..3@, manager@demo.citymind.local")
    print("Demo password:", pw)
    return pw


def clear_demo():
    with SessionLocal() as db:
        ids = [r.id for r in db.scalars(select(Report).where(Report.is_demo == True))]  # noqa
        if ids:
            db.execute(delete(Assignment).where(Assignment.report_id.in_(ids)))
            db.execute(delete(StatusHistory).where(StatusHistory.report_id.in_(ids)))
            db.execute(delete(Comment).where(Comment.report_id.in_(ids)))
            db.execute(delete(Notification).where(Notification.report_id.in_(ids)))
            db.execute(delete(Report).where(Report.id.in_(ids)))
        db.execute(delete(Location).where(Location.is_demo == True))  # noqa
        db.commit()
    with SessionLocal() as db:
        for u in db.scalars(select(User).where(User.email.like("%@demo.citymind.local"))):
            u.is_active = False
        db.commit()
    print("Demo reports/areas removed and demo users deactivated.")


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"create-admin": create_admin, "seed-demo": lambda: seed_demo(), "clear-demo": clear_demo}.get(cmd, lambda: print(__doc__))()
