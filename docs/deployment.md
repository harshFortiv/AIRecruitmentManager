# Deployment and Operations

## Local development topology

- Frontend Vite development server: usually `http://localhost:5173`.
- FastAPI/Uvicorn backend: `http://localhost:8000`.
- OpenAPI/Swagger UI: `http://localhost:8000/docs`.
- SQLite database: `fortiv.db` relative to the backend process working directory/configured URL.
- Uploaded files: `uploads/` unless `UPLOAD_DIR` is overridden.

## Docker Compose topology

| Service | Build source | Container port | Host port | Purpose |
|---|---|---:|---:|---|
| `backend` | `backend/Dockerfile` | 8000 | 8000 | FastAPI API and persistence operations |
| `frontend` | `frontend/Dockerfile` | 80 | 5173 | Nginx serving compiled React app |

Named volumes:

- `fortiv-data` → `/app/data` (SQLite database)
- `fortiv-uploads` → `/app/uploads` (uploaded resumes and documents)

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
- Configure HTTPS and trusted origins; narrow CORS to the deployed frontend origin.
- Do not enable demo seed mode in production.
- Replace SQLite with an appropriate managed database if concurrency/availability requirements justify it.
- Define secure file storage, backup, retention, and deletion policies.
- Establish monitoring, structured logs, health checks, and incident response procedures.
- Review authentication/authorization roles and add audit trails as required.
- Review Gemini data-processing terms and obtain appropriate candidate/recruiter consent before transmitting resume text.
- Configure a real email provider only if email delivery becomes an explicit product requirement; current code saves drafts only.
