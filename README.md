# CITYMIND: Intelligent Smart City Management Platform

![icon](frontend/public/icon-192.png)

A full-stack platform that connects residents, municipal administrators, department managers and field workers through an interactive map, an intelligent reporting system and management dashboards. Everything is free and open source. No paid API, no Firebase, no card needed.

**Stack:** Next.js 15 + React 19 + TypeScript + Tailwind CSS (frontend) / FastAPI + SQLAlchemy + Alembic (backend) / PostgreSQL or SQLite / Leaflet + OpenStreetMap / Recharts / optional local AI with Ollama.

## What it does

| Area | Features |
|---|---|
| Citizens | Register, log in, edit profile. Report garbage, road damage, streetlights, water leaks, sewage, signs, parks and other issues with up to 5 photos. GPS (after permission), address search or map click. Real-time status timeline and notifications, nearby problems, comments, 1 to 5 star rating of completed work. |
| AI (advisory) | Category suggestion from text (keyword rules, English and Arabic), optional photo classification with a local Ollama vision model, duplicate and similar-report detection (distance + TF-IDF), urgency score with every criterion listed, recurring-problem areas, trend analysis, administrative summaries. Staff must approve AI category suggestions. |
| Map | Report markers by category and priority, clustering, heatmap, issue density cells, neighborhood boundaries (GeoJSON you import), address search, user location, filters by date, status, priority and category. |
| Field workers | Task list, notes, start work, upload completion photos (required to finish), mark completed. |
| Department managers | Scoped dashboard for their department: queue, assignment, staff performance, AI review. |
| Administrators | Totals, open vs completed, average resolution time, reports by category and area, staff performance, priority queue, departments, categories, users and roles, CSV export, audit logs, GeoJSON import, demo data loader. |
| Security | Argon2id passwords, HTTP-only SameSite cookies, role-based access, input validation (Pydantic), image content validation and re-encoding, rate limiting, audit log, CSV formula-injection protection. |

Swagger API docs: `http://localhost:8000/docs`.

## Quick start

See [LOCAL_SETUP.md](LOCAL_SETUP.md). Free-service review: [FREE_SERVICES.md](FREE_SERVICES.md). Deployment, backup and restore: [DEPLOYMENT.md](DEPLOYMENT.md). User guide: [docs/USER_GUIDE.md](docs/USER_GUIDE.md). Database schema: [docs/DATABASE.md](docs/DATABASE.md).

```bash
# backend
cd backend && pip install -r requirements.txt && cp .env.example .env
alembic upgrade head && uvicorn app.main:app --port 8000
# frontend (new terminal)
cd frontend && npm install && npm run dev      # http://localhost:3000
```

## Honest scope notes

* **No fake data.** Live records come only from real users. A separate, clearly flagged fictional demo dataset can be loaded and removed from Admin > Demo data. Demo records never appear in live statistics unless you tick "Include demo data".
* **No fake AI.** Image analysis and LLM summaries need local Ollama models. If they are not running the app says "unavailable". The text classifier, duplicate detector and urgency scorer run locally without any model download.
* **Neighborhood boundaries are not invented.** Import real GeoJSON (for example from OpenStreetMap) in Admin > Areas.
* **No payments.** This product has no purchases, bookings, orders or subscriptions, so there is no revenue to route. The platform contains no payment code, and no card data is handled.
* **Email notifications / verification:** not enabled, because no free email provider is configured. Notifications are in-app. Email verification is optional by design.
* AI recommendations never decide anything on their own. Staff approve them.
