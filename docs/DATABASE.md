# Database schema

Created by Alembic migration `0001_initial_schema` (SQLAlchemy models in `backend/app/models.py`).

| Table | Purpose |
|---|---|
| users | Accounts: email, Argon2id hash, role (citizen, field_worker, dept_manager, admin), department, active flag |
| departments | Municipal departments |
| categories | Problem types, linked department, base urgency, keywords for classification |
| locations | Neighborhoods with optional GeoJSON boundary (imported, flagged if demo) |
| reports | The reports: coordinates, status, priority, urgency score and explanation, AI suggestion and review state, duplicate link, rating, is_demo |
| attachments | Photos (report or completion evidence), on disk or in the database |
| assignments | Report to field worker assignment, work notes, completion time |
| status_history | Every status change with who and when |
| comments | Comments and feedback on reports |
| notifications | In-app notifications |
| audit_logs | Security and administration actions with IP |

Roles and permissions are enforced in `backend/app/security.py` and the routers.
