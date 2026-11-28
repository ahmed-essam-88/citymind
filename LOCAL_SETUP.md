# Run CITYMIND locally with no paid service

Requirements (all free): Python 3.10+, Node.js 20+ (22 recommended). Optional: Docker, Ollama.

## 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then edit SECRET_KEY, ADMIN_EMAILS
export $(grep -v '^#' .env | sed 's/ *#.*//' | xargs)   # or set the variables your way
alembic upgrade head            # creates every table (SQLite file by default)
uvicorn app.main:app --reload --port 8000
```

* Interactive API docs: http://localhost:8000/docs
* **First administrator:** register in the web app with an email listed in `ADMIN_EMAILS` (register it yourself first, anyone who registers a listed email becomes admin). Or run `python -m app.cli create-admin` (asks for a password, nothing is stored in the repo).
* Optional demo data: `python -m app.cli seed-demo` (prints a one-time demo password) and `python -m app.cli clear-demo`.

## 2. Frontend

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000, proxies /api to http://localhost:8000
```

Set `API_URL` if the backend is elsewhere. Production: `npm run build && npm start`.

## 3. PostgreSQL instead of SQLite (still free)

```bash
docker compose up --build           # db + api + web on ports 5432/8000/3000
```

Or point `DATABASE_URL` at your own server: `postgresql+psycopg://user:pass@host:5432/dbname`, then `alembic upgrade head`.

## 4. Optional local AI

1. Install Ollama (free): https://ollama.com
2. `ollama pull llama3.2:3b` (text summaries, about 2 GB) and `ollama pull moondream` (photo analysis, about 1.7 GB).
3. Check status in the app (`GET /api/ai/status`). CPU works but is slow; a GPU is used automatically by Ollama if present. Change models with `OLLAMA_TEXT_MODEL` / `OLLAMA_VISION_MODEL`.
4. Without Ollama everything else works. Photo analysis and LLM summaries report "unavailable".

## 5. Tests

```bash
cd backend && pytest -q                                   # SQLite, in memory
TEST_DATABASE_URL=postgresql+psycopg://... pytest -q      # same suite on PostgreSQL
```

## 6. Map key requirements

None. Tiles come from OpenStreetMap, address search from OpenStreetMap Nominatim, no API key. See FREE_SERVICES.md for the usage policies (important for heavy traffic).
