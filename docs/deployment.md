# Deployment and Operations

## Local development topology

- Frontend Vite development server: usually `http://localhost:5173`.
- FastAPI/Uvicorn backend: `http://localhost:8000`.
- OpenAPI/Swagger UI: `http://localhost:8000/docs`.
- SQLite is the local default; set `DATABASE_URL` to use PostgreSQL/Supabase.
- Uploaded files use `uploads/` unless `UPLOAD_DIR` is overridden; when Supabase Storage is configured, resume files use the private configured bucket.

## Docker Compose topology

| Service | Build source | Container port | Host port | Purpose |
|---|---|---:|---:|---|
| `backend` | `backend/Dockerfile` | 8000 | 8000 | FastAPI API and persistence operations |
| `frontend` | `frontend/Dockerfile` | 80 | 5173 | Nginx serving compiled React app |

Named volumes:

- `fortiv-data` → `/app/data` (SQLite database when `DATABASE_URL` is unset or points to SQLite)
- `fortiv-uploads` → `/app/uploads` (local resumes/supporting documents)

Set `JWT_AUDIENCE`, `AUTH_LOGIN_MAX_ATTEMPTS`, `AUTH_LOGIN_IP_MAX_ATTEMPTS`, `AUTH_LOGIN_WINDOW_SECONDS`, and `AUTH_LOGIN_BLOCK_SECONDS` through the root `.env` to tune token validation and login throttling. The built-in limiter is process-local; use shared rate limiting before running multiple API workers or replicas.

## Common commands (PowerShell)

```powershell
# Check Docker engine
docker version

# Build images
docker compose build

# Start containers in background
docker compose up -d

# Check service state
docker compose ps

# Follow backend logs
docker compose logs -f backend

# Follow all service logs
docker compose logs -f

# Stop containers (preserve named volumes)
docker compose down
```

Do not use `docker compose down -v` unless you intend to delete the named volumes and their persisted data.

## Backup guidance

Before upgrading or changing persistent data, stop writes or take a consistent backup of the SQLite database and the upload volume together. A database-only backup is incomplete because candidate/document rows refer to uploaded files by path. Restrict backup access because resumes contain personal information.

## Production readiness checklist

- Set a strong, unique JWT secret outside source control.
- Complete the one-time Admin setup on a trusted network before exposing the service; keep public registration disabled unless intentionally required.
- Configure HTTPS and trusted origins; narrow CORS to the deployed frontend origin.
- Do not enable demo seed mode in production.
- Replace SQLite with an appropriate managed database if concurrency/availability requirements justify it.
- Define secure file storage, backup, retention, and deletion policies.
- Establish monitoring, structured logs, health checks, and incident response procedures.
- Keep account/role assignment restricted to Admin users; permissions are enforced by the API, not only the UI.
- Treat the current data model as one shared workspace. It has no tenant IDs and PostgreSQL RLS is disabled for application tables.
- Use a shared rate limiter if deploying more than one API process.
- Review Gemini data-processing terms and obtain appropriate candidate/recruiter consent before transmitting resume text.
- Configure a real email provider only if email delivery becomes an explicit product requirement; current code saves drafts only.
