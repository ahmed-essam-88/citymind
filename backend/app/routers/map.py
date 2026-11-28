import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config import settings
from ..db import get_db
from ..models import Location, Report
from ..security import rate_limit, staff_user
from .reports import apply_filters

router = APIRouter(prefix="/api/map", tags=["map"], dependencies=[Depends(rate_limit)])
_geo_cache: dict = {}


@router.get("/points")
def points(status: str | None = None, category: str | None = None, priority: str | None = None, date_from=None, date_to=None,
           bbox: str | None = None, demo: str = Query("exclude", pattern="^(exclude|include|only)$"), db: Session = Depends(get_db)):
    from datetime import datetime
    df = datetime.fromisoformat(date_from) if date_from else None
    dt = datetime.fromisoformat(date_to) if date_to else None
    q = apply_filters(select(Report).options(selectinload(Report.category)), status, category, priority, df, dt, bbox, None, demo)
    rows = db.scalars(q.limit(5000)).all()
    return [{"id": r.id, "lat": r.lat, "lon": r.lon, "title": r.title, "status": r.status, "priority": r.priority,
             "category": r.category.slug, "category_name": r.category.name, "weight": {"low": 0.3, "medium": 0.5, "high": 0.8, "critical": 1.0}[r.priority]}
            for r in rows]


@router.get("/density")
def density(cell_m: int = Query(300, ge=100, le=3000), demo: str = Query("exclude", pattern="^(exclude|include|only)$"),
            status: str | None = None, db: Session = Depends(get_db)):
    """Infrastructure issue density: counts per grid cell, computed from real report rows."""
    q = apply_filters(select(Report), status, None, None, None, None, None, None, demo)
    deg = cell_m / 111000
    cells = {}
    for r in db.scalars(q.limit(10000)):
        key = (int(r.lat // deg), int(r.lon // (deg * 1.15)))
        c = cells.setdefault(key, {"lat": (key[0] + .5) * deg, "lon": (key[1] + .5) * deg * 1.15, "count": 0})
        c["count"] += 1
    return sorted(cells.values(), key=lambda c: -c["count"])


@router.get("/neighborhoods")
def neighborhoods(db: Session = Depends(get_db)):
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"id": l.id, "name": l.name, "is_demo": l.is_demo}, "geometry": l.geojson}
        for l in db.scalars(select(Location)) if l.geojson]}


@router.get("/geocode")
def geocode(q: str = Query(min_length=3, max_length=200), db: Session = Depends(get_db)):
    """Address search through public OpenStreetMap Nominatim (free; usage policy: max 1 request/second, identify the app)."""
    if not settings.geocoding_enabled:
        raise HTTPException(503, "Geocoding disabled by the administrator")
    if q in _geo_cache:
        return _geo_cache[q]
    try:
        r = httpx.get(f"{settings.nominatim_url}/search", params={"q": q, "format": "jsonv2", "limit": 5},
                      headers={"User-Agent": settings.nominatim_user_agent}, timeout=8)
        r.raise_for_status()
    except Exception:
        raise HTTPException(502, "Address search service unavailable. Click the map to choose a location instead.")
    res = [{"name": x["display_name"], "lat": float(x["lat"]), "lon": float(x["lon"])} for x in r.json()]
    if len(_geo_cache) < 500:
        _geo_cache[q] = res
    return res


@router.get("/reverse")
def reverse(lat: float, lon: float):
    if not settings.geocoding_enabled:
        return {"name": ""}
    try:
        r = httpx.get(f"{settings.nominatim_url}/reverse", params={"lat": lat, "lon": lon, "format": "jsonv2"},
                      headers={"User-Agent": settings.nominatim_user_agent}, timeout=8)
        return {"name": r.json().get("display_name", "")}
    except Exception:
        return {"name": ""}
