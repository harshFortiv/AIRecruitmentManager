# Fortiv Solutions Recruitment

An internal, database-backed applicant-tracking system built with React, Vite, TypeScript, FastAPI, SQLAlchemy, and SQLite. Python dependencies are installed in the project `.venv`.

## Run locally

Requirements: Python 3.11+ and Node.js 20.19+.

1. Create and activate the backend environment, then install dependencies:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r backend\requirements.txt
   ```

2. (Optional) Copy `backend\.env.example` to a root `.env`. Set a long, unique `JWT_SECRET`. Add `GEMINI_API_KEY` to enable Gemini features.

3. From the project root, start the API:

   ```powershell
   uvicorn backend.app.main:app --reload
   ```

   The API creates `fortiv.db` and the `uploads` directory as needed. API documentation is at http://localhost:8000/docs.

4. In a separate terminal, install and start the frontend:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

   The app uses `http://localhost:8000/api` by default. Set `VITE_API_URL` to override it. On an empty database, create the first recruiter account on the sign-in page.

Existing databases retain their accounts and records. Previously seeded sample candidates, jobs, applications, interviews, questions, templates, and the sample admin account are marked as demo data and hidden during normal operation; they are not deleted. If an existing database has only the sample account, the app will prompt you to create a real recruiter account. Set `DEMO_SEED=true` to opt into showing demo records and seeding examples for a fresh database. Demo mode includes a local-only sample admin (`admin@fortivsolutions.com` / `Fortiv123!`); do not use it outside development.

## User-driven features

- Candidate and job records, applications, notes, application-stage history, interviews, ratings, questions, reusable email templates, and email drafts persist in SQLite.
- PDF and DOCX resumes are parsed locally. Candidate profile details can be reviewed and corrected before saving. Supporting files are stored under `UPLOAD_DIR`.
- CV screening and AI-generated interview questions use Gemini and the selected job’s actual requirements. Screening requires explicit consent before resume text is sent to Gemini. If Gemini is unavailable or returns invalid data, the API reports an error and does not create screening results.
- Candidate search, summaries, comparison, interview-awaiting searches, and pipeline summaries retrieve actual database records. Candidate profiles and resume contents are not automatically sent to Gemini for Ask AI.
- Email drafts can be written, edited, generated, and saved. External email delivery is not configured; sending is disabled and the API will not claim delivery.
- Dashboard counts and pipeline stages are calculated from non-demo database records and refresh after changes.

SQLite schema additions are migrated on API startup. Back up `fortiv.db` before upgrading an existing deployment.

## Code organization

- `backend/app/main.py` configures the FastAPI app and mounts the resource routers in `routes/`.
- `backend/app/core/` contains environment configuration, authentication dependencies, and token/password helpers.
- `backend/app/database/` owns the shared SQLAlchemy connection and startup migrations/seeding; `models/` and `schemas/` define persistence and API contracts.
- `backend/app/routes/` groups the existing endpoints by resource; `services/` contains recruitment workflows and persistence rules. `ai/` contains resume parsing, Gemini integration, and prompt builders; `utils/` contains shared serialization and date helpers.
- `frontend/src/App.tsx` composes the existing application shell. `pages/` and `components/` hold the login/workspace UI and reusable views/dialogs. `services/` owns authenticated API communication, while `types/` contains shared TypeScript contracts.

## Tests and build

Run backend API workflow tests from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

The backend tests are modularized under `backend/tests/`, with shared fixtures and helpers in `conftest.py`. Run one test file independently, for example:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests\test_ai_screening.py -q
```

Type-check and build the frontend:

```powershell
cd frontend
npm run build
```

## Docker Compose

Create a root `.env` file with a unique `JWT_SECRET` and optionally `GEMINI_API_KEY`, then run:

```powershell
docker compose up --build
```

The frontend is served at http://localhost:5173 and the API at http://localhost:8000. Compose persists the SQLite database and uploaded files in named volumes.
