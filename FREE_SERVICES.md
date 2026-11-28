# Free services and dependencies

Checked on 28 Nov 2026. Prices and limits change, so re-check the linked pages before relying on them. Nothing here needs a credit card.

## Runtime dependencies (all open source, no account)

| Dependency | Use | Licence | Notes |
|---|---|---|---|
| Next.js, React, Tailwind CSS, Lucide, Recharts | Frontend | MIT | Free for commercial use |
| Leaflet, leaflet.markercluster, leaflet.heat | Map | BSD-2 / MIT | No API key |
| FastAPI, SQLAlchemy, Alembic, Pydantic, Uvicorn | Backend | MIT / BSD | |
| argon2-cffi, PyJWT, Pillow, httpx | Security, images, HTTP | MIT / MIT-CMU(HPND) | |
| PostgreSQL / SQLite | Database | PostgreSQL licence / public domain | Self-hosted |
| Ollama + open models (Llama 3.2, Moondream) | Optional AI | MIT (Ollama); each model has its own licence, read it before commercial use | Runs on your machine. If missing, the app says AI unavailable |

## External network services the app calls

| Service | Used for | Cost / limits | Can stop working? | Replacement |
|---|---|---|---|---|
| OpenStreetMap tile server (tile.openstreetmap.org) | Map tiles | Free, no key. The tile usage policy forbids heavy or commercial-scale use: https://operations.osmfoundation.org/policies/tiles/ | Yes, may block heavy traffic | Self-host tiles (OpenMapTiles / tileserver-gl) or any free tile provider; change one URL in `frontend/components/MapView.tsx` |
| OpenStreetMap Nominatim | Address search and reverse geocoding | Free, max 1 request per second, must send a real User-Agent: https://operations.osmfoundation.org/policies/nominatim/ . Results are cached by the backend. | Yes, may block heavy use | Self-host Nominatim, set `NOMINATIM_URL`; or turn off with `GEOCODING_ENABLED=false` (map click still works) |
| Ollama (your own machine) | Optional AI | Free | No external dependency | n/a |

No Firebase, Supabase, OpenAI, Claude, Gemini, paid map, paid auth, paid email, paid storage or analytics service is used. `scripts/audit.sh` re-checks this automatically.

## Hosting this project for free (optional)

* **Vercel Hobby (frontend + API as serverless functions):** free, no card. **Hobby is for personal, non-commercial use only** (Vercel terms). If CITYMIND is used commercially, move to your own server or a paid plan. Limits to know: request bodies up to 4.5 MB (so photo uploads are limited to about 4 MB), function time limits, no persistent disk. https://vercel.com/docs/plans/hobby , https://vercel.com/docs/functions/limitations
* **Neon Postgres Free plan (database for the Vercel deployment):** no card required, 1 GB storage and 100 compute-hours per project, scales to zero after 5 minutes idle (first request after idle is slower). https://neon.com/pricing . Because Vercel has no disk, the deployment uses `STORAGE=db`, which stores photos inside this 1 GB database. Heavy photo use will fill it.
* **Self-hosting** (a home server, a spare PC or any VPS you already own) with `docker compose up` has no vendor limits.

## Email

No free email provider is configured, so there is no email verification or email notification. Notifications are in-app. To add email later, implement an SMTP adapter against your own mail server or a free tier you choose and verify.

## Payments and revenue

CITYMIND has no purchases, bookings, orders, ads or subscriptions, so there is no customer revenue and no payment code. Nothing in the project can direct money to a third party.
