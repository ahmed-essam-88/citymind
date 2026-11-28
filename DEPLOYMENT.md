# Deployment, backup and restore

## A. Your own server (no vendor lock-in)

1. Copy the repository, create `.env` from `backend/.env.example`. Set a long `SECRET_KEY`, `COOKIE_SECURE=true` (HTTPS), `ADMIN_EMAILS`, `CORS_ORIGINS` (your site URL) and a PostgreSQL `DATABASE_URL`.
2. `docker compose up -d --build` (or run backend and frontend as described in LOCAL_SETUP.md behind nginx/Caddy for HTTPS, Caddy gets free certificates automatically).
3. Register the admin account, then create departments, staff and import neighborhoods in the admin console.

## B. Vercel Hobby + Neon Free (what the demo link uses)

Two Vercel projects from the same GitHub repo:

1. **API project**: Root Directory `backend`. Framework preset: Other. Environment: `DATABASE_URL` (Neon connection string; `postgres://` is accepted), `SECRET_KEY`, `STORAGE=db`, `MAX_UPLOAD_MB=4`, `COOKIE_SECURE=true`, `ADMIN_EMAILS`, `CORS_ORIGINS`.
2. **Web project**: Root Directory `frontend`. Environment: `API_URL` = the API project URL (for example `https://citymind-api.vercel.app`).
3. Tables are created automatically on the first request. For controlled upgrades run `alembic upgrade head` against the database from your computer.

Vercel Hobby is non-commercial only (see FREE_SERVICES.md).

## C. Backup and restore

PostgreSQL:
```bash
pg_dump "$DATABASE_URL_PLAIN" -Fc -f citymind.dump          # backup (use the plain postgresql:// URL)
pg_restore --clean --if-exists -d "$DATABASE_URL_PLAIN" citymind.dump   # restore
```
SQLite: copy `backend/citymind.db` while the app is stopped (or `sqlite3 citymind.db ".backup backup.db"`).
Photos: with `STORAGE=disk` back up the `UPLOAD_DIR` folder; with `STORAGE=db` they are inside the database dump.
Docker volumes: `docker run --rm -v citymind_pgdata:/d -v $PWD:/b alpine tar czf /b/pgdata.tgz -C /d .`

## D. Updating

`git pull`, `pip install -r backend/requirements.txt`, `alembic upgrade head`, `npm install && npm run build`.
