from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import Base, SessionLocal, engine
from .routers import admin, ai_routes, auth, map as map_router, reports, worker


@asynccontextmanager
async def lifespan(app):
    # Tables are created by Alembic migrations in production; create_all is a safety net for first run.
    Base.metadata.create_all(engine)
    from .cli import ensure_reference_data
    with SessionLocal() as db:
        ensure_reference_data(db)
    yield


app = FastAPI(title="CITYMIND API", version="1.0.0", lifespan=lifespan,
              description="Smart-city reporting and management API. Interactive docs at /docs (Swagger) and /redoc.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def security_headers(request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return resp


for r in (auth.router, reports.router, map_router.router, ai_routes.router, worker.router, admin.router):
    app.include_router(r)


@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok", "database": engine.dialect.name, "storage": settings.storage}
