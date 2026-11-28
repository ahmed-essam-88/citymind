import io
import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["CITYMIND_TESTING"] = "1"
os.environ["ADMIN_EMAILS"] = "boss@example.com"
os.environ["UPLOAD_DIR"] = "/tmp/citymind-test-uploads"

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.pool import StaticPool

from app import db as dbm

# in-memory DB shared across connections
from sqlalchemy import create_engine
if os.environ.get("TEST_DATABASE_URL"):  # run the same suite on PostgreSQL
    dbm.engine = create_engine(os.environ["TEST_DATABASE_URL"])
    from app.models import Base as _B
    _B.metadata.drop_all(dbm.engine)
else:
    dbm.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
dbm.SessionLocal.configure(bind=dbm.engine)
import app.main as main  # noqa
main.engine = dbm.engine


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as c:
        yield c


def img():
    b = io.BytesIO()
    Image.new("RGB", (40, 40), "red").save(b, "PNG")
    return b.getvalue()


def reg(client, email, name="Test User"):
    r = client.post("/api/auth/register", json={"email": email, "name": name, "password": "Passw0rd!x"})
    assert r.status_code == 201, r.text
    return r.json()


def test_health_and_categories(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert len(client.get("/api/categories").json()) >= 8


def test_auth_flow_and_validation(client):
    assert reg(client, "a@example.com")["role"] == "citizen"
    assert client.post("/api/auth/register", json={"email": "a@example.com", "name": "X Y", "password": "Passw0rd!x"}).status_code == 409
    assert client.post("/api/auth/register", json={"email": "b@example.com", "name": "X Y", "password": "short"}).status_code == 422
    assert client.get("/api/auth/me").json()["email"] == "a@example.com"
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-pass1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "Passw0rd!x"}).status_code == 200


def test_admin_email_gets_admin_role(client):
    c2 = TestClient(main.app)
    assert reg(c2, "boss@example.com")["role"] == "admin"


def test_report_lifecycle(client):
    client.post("/api/auth/login", json={"email": "a@example.com", "password": "Passw0rd!x"})
    r = client.post("/api/reports", data={"title": "Huge pothole on main road", "description": "danger near school", "lat": 31.2, "lon": 29.92},
                    files=[("photos", ("p.png", img(), "image/png"))])
    assert r.status_code == 201, r.text
    rep = r.json()
    assert rep["category"]["slug"] == "road_damage"  # auto-classified, not invented
    assert rep["priority"] in ("high", "critical", "medium") and rep["urgency_explanation"]
    assert rep["photos"] and client.get(rep["photos"][0]["url"]).status_code == 200
    # duplicate detection flags a near-identical report
    r2 = client.post("/api/reports", data={"title": "Huge pothole on main road", "description": "very dangerous", "lat": 31.20005, "lon": 29.92},
                     ).json()
    assert r2["possible_duplicates"] and r2["possible_duplicates"][0]["report_id"] == rep["id"]
    # citizen cannot change status
    assert client.patch(f"/api/reports/{rep['id']}/status", json={"status": "resolved"}).status_code == 403
    # unknown category / bad file
    assert client.post("/api/reports", data={"title": "zzz qqq", "lat": 1, "lon": 1}).status_code == 422
    assert client.post("/api/reports", data={"title": "bad file", "category_id": 1, "lat": 1, "lon": 1}, files=[("photos", ("x.png", b"notimage", "image/png"))]).status_code == 400
    assert client.get("/api/reports?mine=true").json()["total"] == 2
    # rating blocked before completion
    assert client.post(f"/api/reports/{rep['id']}/rating", json={"rating": 5}).status_code == 409


def test_staff_assign_worker_complete_rate(client):
    admin = TestClient(main.app)
    admin.post("/api/auth/login", json={"email": "boss@example.com", "password": "Passw0rd!x"})
    w = admin.post("/api/admin/users", json={"email": "w@example.com", "name": "Worker W", "password": "Passw0rd!x", "role": "field_worker"})
    assert w.status_code == 201
    wid = w.json()["id"]
    q = admin.get("/api/admin/priority-queue").json()
    rid = q[0]["id"]
    assert admin.post(f"/api/reports/{rid}/assign", json={"worker_id": wid}).status_code == 200
    wc = TestClient(main.app)
    wc.post("/api/auth/login", json={"email": "w@example.com", "password": "Passw0rd!x"})
    t = wc.get("/api/worker/tasks").json()
    assert len(t) == 1
    aid = t[0]["assignment_id"]
    assert wc.post(f"/api/worker/tasks/{aid}/progress", json={"status": "completed"}).status_code == 409  # no evidence yet
    assert wc.post(f"/api/worker/tasks/{aid}/progress", json={"status": "in_progress", "notes": "on site"}).status_code == 200
    assert wc.post(f"/api/worker/tasks/{aid}/evidence", files={"photo": ("e.png", img(), "image/png")}, data={"note": "fixed"}).status_code == 201
    assert wc.post(f"/api/worker/tasks/{aid}/progress", json={"status": "completed", "notes": "done"}).status_code == 200
    assert wc.get("/api/admin/stats").status_code == 403
    client.post("/api/auth/login", json={"email": "a@example.com", "password": "Passw0rd!x"})
    note = client.get("/api/auth/notifications").json()
    assert any("resolved" in n["title"] for n in note)
    assert client.post(f"/api/reports/{rid}/rating", json={"rating": 5, "comment": "fast"}).status_code == 200
    s = admin.get("/api/admin/stats").json()
    assert s["total"] >= 2 and s["completed"] == 1 and s["avg_resolution_hours"] is not None
    assert admin.get("/api/admin/staff-performance").json()[0]["completed"] == 1
    assert "id,title" in admin.get("/api/admin/export/reports.csv").text
    assert any(a["action"] == "report.assign" for a in admin.get("/api/admin/audit-logs").json())
    assert admin.get("/api/ai/recurring").status_code == 200 and admin.post("/api/ai/summary").json()["method"] == "statistics"
    assert client.get("/api/admin/audit-logs").status_code == 403


def test_public_map_and_demo_separation(client):
    anon = TestClient(main.app)
    pts = anon.get("/api/map/points").json()
    assert len(pts) >= 2 and "reporter" not in pts[0]
    assert anon.get("/api/map/density").status_code == 200
    assert anon.get("/api/ai/status").json()["duplicate_detection"]["available"]
    assert anon.get("/api/map/points?demo=only").json() == []


def test_ai_status_does_not_fake_ollama(client):
    st = client.get("/api/ai/status").json()
    assert st["ollama"]["available"] in (True, False)
    if not st["ollama"]["available"]:
        s = client.post("/api/ai/suggest", data={"title": "x"}, files={"photo": ("p.png", img(), "image/png")}).json()
        assert s["image"]["available"] is False


def test_demo_seed_and_clear_are_separate(client):
    admin = TestClient(main.app)
    admin.post("/api/auth/login", json={"email": "boss@example.com", "password": "Passw0rd!x"})
    live_before = admin.get("/api/admin/stats").json()["total"]
    r = admin.post("/api/admin/demo/seed")
    assert r.status_code == 200 and r.json()["password"]
    assert admin.get("/api/admin/stats").json()["total"] == live_before          # live stats untouched
    assert admin.get("/api/admin/stats?demo=only").json()["total"] == 70
    assert admin.post("/api/admin/demo/seed").status_code == 409
    assert admin.post("/api/admin/demo/clear").status_code == 200
    assert admin.get("/api/admin/stats?demo=only").json()["total"] == 0
