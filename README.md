# Fortiv Solutions — AI Recruitment Management System

An internal applicant-tracking and recruitment workspace for managing jobs, candidate profiles, applications, resume documents, AI-assisted CV screening, interview planning, question banks, recruiter notes, and email drafts.

> **Project status:** This README documents the codebase supplied as `AIRecruitmentManager-main.zip`. It describes implemented behaviour in that source snapshot. It does not claim automated inbox ingestion or external email sending: the current application accepts recruiter-entered records and uploaded files, and email delivery is explicitly disabled.

## Contents

- [Overview](#overview)
- [Capabilities](#capabilities)
- [Technology stack](#technology-stack)
- [System architecture](#system-architecture)
- [Recruitment lifecycle](#recruitment-lifecycle)
- [Data model](#data-model)
- [Repository layout](#repository-layout)
- [Run locally](#run-locally)
- [Run with Docker Compose](#run-with-docker-compose)
- [Configuration](#configuration)
- [API overview](#api-overview)
- [Testing](#testing)
- [Security, privacy, and operational notes](#security-privacy-and-operational-notes)
- [Further documentation](#further-documentation)

## Overview

The system provides a central workspace for recruiters to maintain job openings and candidate records, connect candidates to jobs through applications, follow application stages, store interview feedback, and prepare candidate communications. A React single-page application communicates with a FastAPI REST API. SQLAlchemy persists records in SQLite for local development or PostgreSQL when configured. Resume files use private Supabase Storage when configured, with the existing restricted local upload fallback.

Gemini is an optional external AI provider used for selected tasks: extracting structured candidate information from resume text, comparing a resume with a job's requirements, generating interview questions, generating email draft content, and answering general recruitment prompts. Resume parsing itself is local for supported PDF and DOCX files. A recruiter must explicitly consent before a resume is sent to Gemini for screening.

## Capabilities

| Area | Implemented behaviour |
|---|---|
| Recruiter access | First-run workspace setup, login, bearer-token authentication, current-user endpoint |
| Dashboard | Database-backed counts and recruitment pipeline overview |
| Jobs | Create, list/search, view, update, deactivate, and delete job openings with skills, experience, vacancies, and status |
| Candidates | Create, search, view, update, and delete candidate profiles |
| Resume handling | Upload PDF/DOCX, extract text locally, parse profile fields, review/edit details, store the source file |
| Candidate documents | Upload, download, and delete supporting candidate documents |
| Applications | Associate a candidate with a job, track status and notes, view/update/delete applications, preserve status history |
| AI screening | Explainable weighted matching for saved applicants plus consent-based Gemini resume screening; persist scores, evidence, and explanations |
| Interviews | Schedule and update interviews; save interviewer feedback and recommendation |
| Interview questions | Maintain a question bank and generate job-specific questions with Gemini |
| Email workspace | Maintain reusable templates and create/edit/delete drafts; external delivery is not configured |
| Ask AI | Database-backed candidate lookup/profile and recruitment pipeline queries, plus selected Gemini-assisted prompts |
| Demo data | Optional demo seed mode; demo records are marked and hidden during normal operation |

## Technology stack

| Layer | Technology | Role in this project |
|---|---|---|
| Frontend | React 19 | Component-based recruiter interface |
| Language | TypeScript | Typed UI models, component props, and API contracts |
| Build/dev server | Vite 8 | Frontend development server and production build |
| Styling | Tailwind CSS 4 + project CSS | UI styling and layout |
| HTTP client | Axios | REST calls and bearer-token request interceptor |
| Charts | Recharts | Dashboard visualisations |
| Icons | Lucide React | Interface icons |
| Backend API | FastAPI | REST endpoints, request handling, validation integration, and OpenAPI docs |
| Backend language | Python 3.11+ (Docker image uses Python 3.12) | Server-side application logic |
| Data validation | Pydantic 2 | Typed request/response contracts |
| ORM/database | SQLAlchemy 2 + SQLite/PostgreSQL | Relational persistence and entity relationships |
| Authentication | Custom FastAPI auth, PyJWT + PBKDF2-HMAC-SHA256 | App-issued bearer tokens, API-enforced roles, and salted password hashing; Supabase Auth is not used |
| Resume extraction | PyMuPDF + python-docx | Local PDF and DOCX text extraction |
| AI provider | Google Gemini via HTTPX | Optional structured AI outputs for screening and content generation |
| Runtime/config | python-dotenv, Uvicorn | Environment configuration and ASGI server |
| Containers | Docker, Docker Compose, Nginx | Containerised API/UI; Nginx serves the compiled SPA |
| Tests | Pytest | Backend API/workflow tests |

## System architecture

```mermaid
flowchart TB
    Recruiter[Recruiter / Hiring Team]
    subgraph Client[Frontend — React + TypeScript + Vite]
      UI[Workspace UI\nDashboard · Candidates · Jobs\nApplications · Screening · Interviews\nQuestions · Email drafts · Ask AI]
      ApiClient[Axios API client\nBearer token interceptor]
    end
    subgraph Server[Backend — FastAPI]
      Routers[API routers\nAuth · Dashboard · Candidates · Jobs\nApplications · Screening · Interviews\nQuestions · Emails · AI]
      Services[Service layer\nRecruitment workflows and persistence rules]
      AI[AI and document modules\nResume parser · Prompt builders · Gemini client]
      Auth[Auth/config utilities\nJWT · Password hashing · CORS]
    end
    DB[(SQLite or PostgreSQL\nSQLAlchemy models)]
    Files[(Private Supabase Storage\nor restricted local upload directory)]
    Gemini[Google Gemini API\nOptional external service]
    Recruiter --> UI --> ApiClient -->|HTTP / JSON / multipart| Routers
    Routers --> Auth
    Routers --> Services
    Services --> DB
    Routers --> AI
    AI -->|PDF/DOCX text extraction| Files
    AI <-->|AI requests / structured responses| Gemini
    Services --> Files
```

### Request path

1. The recruiter uses the React workspace.
2. The Axios client sends requests to the FastAPI `/api` routes and attaches the JWT stored in browser local storage when present.
3. Protected routers validate the bearer token, resolve the current database user, and enforce Admin/Recruiter/Viewer permissions.
4. Routes validate input and delegate recruitment operations to service functions or AI/document helpers.
5. SQLAlchemy reads/writes the SQLite database; uploaded documents are written to the configured upload directory.
6. Selected AI tasks call Gemini. The API validates the returned structure before persisting AI screening output or returning generated content.

## Recruitment lifecycle

```mermaid
flowchart TD
    Start([Recruiter signs in]) --> Jobs[Create or select an open job]
    Jobs --> Candidate[Create candidate manually or upload resume]
    Candidate --> Parse[Extract PDF/DOCX text locally]
    Parse --> Review[Review and correct candidate profile]
    Review --> Save[Save candidate record]
    Save --> Apply[Create application linked to job]
    Apply --> Stage[Track application stage and notes]
    Stage --> Consent{Recruiter consents to Gemini screening?}
    Consent -- Yes --> Screen[Send resume text and job requirements to Gemini]
    Screen --> Validate[Validate structured screening response]
    Validate --> Store[Save score, skill matches, gaps, explanation]
    Consent -- No --> Manual[Continue with manual review]
    Store --> Decision[Recruiter reviews evidence and decides next stage]
    Manual --> Decision
    Decision --> Interview[Schedule interview and prepare questions]
    Interview --> Feedback[Record interviewer feedback and recommendation]
    Feedback --> Outcome[Recruiter updates application status]
    Outcome --> Communication[Prepare an email draft/template]
    Communication --> End([Recruitment record remains available])
```

## Data model

```mermaid
erDiagram
    USER ||--o{ CANDIDATE : manages
    CANDIDATE ||--o{ APPLICATION : applies_through
    JOB ||--o{ APPLICATION : receives
    CANDIDATE ||--o{ CANDIDATE_DOCUMENT : has
    APPLICATION ||--o{ APPLICATION_STATUS_EVENT : records
    APPLICATION ||--o{ SCREENING_RESULT : receives
    APPLICATION ||--o{ INTERVIEW : schedules
    INTERVIEW ||--o{ INTERVIEW_FEEDBACK : receives
    EMAIL_TEMPLATE o|--o{ EMAIL_DRAFT : based_on
    USER {
      int id PK
      string name
      string email UK
      string password_hash
      string role
      boolean is_demo
    }
    CANDIDATE {
      int id PK
      string name
      string email
      string phone
      string title
      float experience
      text skills
      text resume_text
      string resume_path
    }
    CANDIDATE_DOCUMENT {
      int id PK
      int candidate_id FK
      string original_filename
      string stored_path
      string content_type
      int size_bytes
    }
    JOB {
      int id PK
      string title
      string department
      string location
      text description
      text skills
      text qualifications
      float experience_min
      int vacancies
      string status
      datetime created_at
    }
    APPLICATION {
      int id PK
      int candidate_id FK
      int job_id FK
      string status
      text notes
      datetime applied_at
    }
    APPLICATION_STATUS_EVENT {
      int id PK
      int application_id FK
      string status
      datetime changed_at
      text note
    }
    SCREENING_RESULT {
      int id PK
      int application_id FK
      int score
      text matched_skills
      text missing_skills
      text explanation
      string recommendation
    }
    INTERVIEW {
      int id PK
      int application_id FK
      string interviewer
      datetime scheduled_at
      string status
      string meeting_url
    }
    INTERVIEW_FEEDBACK {
      int id PK
      int interview_id FK
      int rating
      text comments
      string recommendation
    }
    QUESTION {
      int id PK
      text text
      string category
      string role
      string difficulty
      text evaluation_criteria
    }
    EMAIL_TEMPLATE {
      int id PK
      string name
      string subject
      text body
      string category
    }
    EMAIL_DRAFT {
      int id PK
      string recipient
      string subject
      text body
      string status
      int template_id FK
    }
```

**Relationship note:** The candidate-to-job relationship is represented by `Application`; a unique database index prevents duplicate applications for the same candidate/job pair. `ApplicationStatusEvent` preserves the application-stage timeline. Candidate documents and resume files are stored on disk; their metadata and paths are stored in SQLite.

## Repository layout

```text
.
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example
│   ├── tests/
│   │   └── test_api.py
│   └── app/
│       ├── main.py
│       ├── ai/                 # Resume extraction, Gemini client, prompts
│       ├── core/               # Config, auth dependencies, security helpers
│       ├── database/           # SQLAlchemy connection and DB initialization
│       ├── models/             # SQLAlchemy entities
│       ├── routes/             # FastAPI endpoint groups
│       ├── schemas/            # Pydantic request/response contracts
│       ├── services/           # Recruitment workflow logic
│       └── utils/              # Shared date and serialization helpers
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    └── src/
        ├── App.tsx
        ├── components/         # Workspace pages, dialogs, common UI
        ├── pages/              # Login/setup page
        ├── services/           # Axios client and endpoint wrappers
        └── types/              # TypeScript contracts
```

## Run locally

### Prerequisites

- Python 3.11 or later
- Node.js 20.19 or later (the container build uses Node 22)
- npm
- Optional: a Google Gemini API key for AI-assisted features

### 1. Backend environment

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

### 2. Configure environment

Copy the backend example file to the repository root and edit it:

```powershell
Copy-Item backend\.env.example .env
notepad .env
```

Configure Supabase Auth and the public project URL/key as described in the Supabase Auth configuration section. Add `GEMINI_API_KEY` only if you intend to use Gemini features. Keep `.env` out of source control.

### 3. Start the backend

From the repository root:

```powershell
uvicorn backend.app.main:app --reload
```

The API is available at `http://localhost:8000`. Interactive API documentation is at `http://localhost:8000/docs`. At startup, the backend runs a `SELECT 1` connectivity check before database initialization. The database status endpoint is `http://localhost:8000/api/health/database`.

### 4. Start the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). The frontend defaults to `http://localhost:8000/api`; set `VITE_API_URL` at build/dev time to override it.

### 5. First login

On a new database, use the sign-in page's first-run setup flow to create the initial admin account on a trusted network before exposing the service. Do not rely on demo credentials for a real environment.

The sign-in page uses the backend's `/api/auth/setup` and `/api/auth/login` endpoints. `/api/auth/register` is available only when `PUBLIC_REGISTRATION_ENABLED=true`; leave it disabled for an internal deployment. Login returns a Fortiv-issued HS256 JWT; the frontend stores it and sends it as `Authorization: Bearer <token>`. Supabase credentials are used for PostgreSQL and private resume Storage, not login. Tokens created before audience validation was introduced do not contain the new audience claim; deployers must have users sign in again after upgrading.

## Run with Docker Compose

Docker runs locally; publishing an image to Docker Hub is not required.

1. Install and start Docker Desktop.
2. From the project root, create `.env` using the configuration section below. Set `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, and the backend-only `SUPABASE_SERVICE_ROLE_KEY`.
3. Build and start the services:

```powershell
docker compose build
docker compose up -d
```

4. Check status and logs:

```powershell
docker compose ps
docker compose logs -f backend
```

5. Open:
   - Frontend: `http://localhost:5173`
   - Backend API: `http://localhost:8000`
   - API docs: `http://localhost:8000/docs`

Stop the services with `docker compose down`. Named volumes `fortiv-data` and `fortiv-uploads` retain the default SQLite database and local uploaded files when containers are recreated. When `DATABASE_URL` points to PostgreSQL, the database resides in PostgreSQL instead of the `fortiv-data` volume. `docker compose down -v` removes those volumes and therefore deletes persisted data; use it only when you intentionally want to reset the local deployment.

### Docker deployment flow

```mermaid
flowchart TD
    Source[Project source code] --> Compose[docker compose build]
    Compose --> ApiImage[Build Python API image]
    Compose --> UiBuild[Build React assets with Node]
    UiBuild --> NginxImage[Package static UI in Nginx image]
    ApiImage --> ApiContainer[Backend container :8000]
    NginxImage --> UiContainer[Frontend container :5173]
    ApiContainer --> Data[(fortiv-data volume\nSQLite database)]
    ApiContainer --> Uploads[(fortiv-uploads volume\nResume and documents)]
    Browser[Recruiter's browser] --> UiContainer
    UiContainer -->|API requests to localhost:8000/api| ApiContainer
```

## Configuration

The application loads the repository-root `.env` through `backend/app/core/config.py`. Existing process environment variables take precedence over `.env`. Docker Compose passes `DATABASE_URL` through when set, and otherwise uses its persistent local SQLite volume.

| Variable | Purpose | Default / example |
|---|---|---|
| `GEMINI_API_KEY` | Enables calls to Google Gemini | Empty (AI calls requiring Gemini will not work) |
| `GEMINI_TIMEOUT_SECONDS` | Maximum wait for a Gemini HTTP request | `60` |
| `DATABASE_URL` | SQLAlchemy database connection URL | `sqlite:///./fortiv.db`; PostgreSQL URLs are supported. Supabase Session Pooler connections require `sslmode=require` and use Psycopg 3. |
| `UPLOAD_DIR` | Directory for uploaded resumes and supporting files | `uploads` locally; `/app/uploads` in Compose |
| `DEMO_MODE` | Enables sample/demo records on startup; legacy `DEMO_SEED` is also accepted | `false` |
| `DEMO_ADMIN_PASSWORD` | Optional password for the demo admin account when demo mode is enabled | Empty; no built-in demo password |
| `SUPABASE_URL` | Supabase project URL for Auth, PostgreSQL and Storage | Empty |
| `SUPABASE_PUBLISHABLE_KEY` | Public project key used by frontend and backend token verification | Empty |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend-only Storage credential; never expose to the frontend | Empty |
| `SUPABASE_RESUME_BUCKET` | Private Storage bucket for resumes | `candidate-resumes` |
| `SCREENING_WEIGHT_SKILLS` | Local job-match weight for required skills | `0.50` |
| `SCREENING_WEIGHT_EXPERIENCE` | Local job-match weight for experience | `0.25` |
| `SCREENING_WEIGHT_EDUCATION` | Local job-match weight for education | `0.10` |
| `SCREENING_WEIGHT_DESCRIPTION` | Local job-match weight for description relevance | `0.15` |
| `CORS_ORIGINS` | Comma-separated browser origins permitted by FastAPI CORS | Local Vite origins; Compose includes localhost UI origins |
| `VITE_API_URL` | Frontend API base URL, supplied at Vite build time | `http://localhost:8000/api` |

Generate a suitable JWT secret locally, for example:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Paste the generated value into `.env`. Never commit real secrets.

For Supabase PostgreSQL, copy the **Session Pooler** connection parameters from the Supabase dashboard into the root `.env` `DATABASE_URL`. Use the pooler-provided username and database password; URL-encode special characters in the password. The backend checks connectivity with `SELECT 1` and reports authentication failures without logging the connection string or secrets.

For PostgreSQL, startup validates that an existing application schema contains the mapped tables and columns and does not apply automatic schema changes to it. A completely empty PostgreSQL database is initialized from the current SQLAlchemy metadata; changes to an existing PostgreSQL schema should be applied through a reviewed migration. SQLite development databases continue to initialize and receive legacy-column compatibility updates automatically.

For an existing PostgreSQL database, apply [20261214_add_job_vacancies.sql](./backend/migrations/20261214_add_job_vacancies.sql) in the Supabase SQL Editor before deploying this version. It adds `jobs.vacancies` as an integer defaulting to `1`; existing job records are retained. The migration is safe to run more than once. Existing SQLite databases add the column during normal initialization.

For an existing PostgreSQL database, also apply [20261214_add_screening_details.sql](./backend/migrations/20261214_add_screening_details.sql) before deploying this version. It adds screening summaries, score breakdowns, and cache fingerprints without deleting or rewriting existing screening results. Existing SQLite databases add these columns during normal initialization.

## API overview

All application endpoints are mounted under `/api`. Resource endpoints other than the public setup/login routes require a valid bearer token. Admin and Recruiter can write recruitment data; Viewer endpoints are read-only and do not permit resume/document downloads. Only Admin can use `/api/users`.

| Resource | Main routes | Purpose |
|---|---|---|
| Authentication | `GET /auth/setup-status`, `POST /auth/setup`, `POST /auth/login`, `GET /auth/me` | First-run setup, login, current recruiter |
| User roles | `GET/POST /users`, `PATCH /users/{id}/role` | Admin-only user listing, creation, and role assignment |
| Dashboard | `GET /dashboard` | Summary metrics and pipeline data |
| Candidates | `GET/POST /candidates`, `GET/PATCH/DELETE /candidates/{id}` | Candidate records and search |
| Resume | `POST /candidates/parse-resume`, `POST /candidates/from-resume`, `POST /candidates/{id}/resume` | Parse and store resumes |
| Candidate documents | Candidate document upload/download/delete routes | Supporting files |
| Jobs | `GET/POST /jobs`, `GET/PATCH/DELETE /jobs/{id}` | Search and manage openings; set `status` to `Closed` to deactivate and `Open` to reactivate |
| Applications | `GET/POST /applications`, `GET/PATCH/DELETE /applications/{id}` | Job applications and status tracking |
| Screening | `GET /screenings`, `GET /jobs/{id}/matches`, `POST /jobs/{id}/match-candidates`, `POST /jobs/{id}/candidates/{candidate_id}/match` | List saved matches, match all applicants for a job, or match one applicant |
| Gemini screening | `POST /jobs/{id}/screen-resumes`, `POST /applications/{id}/screen` | Consent-based screening of uploaded or saved resume text |
| Questions | `/questions` CRUD and batch routes; job question generation route | Interview question bank and generation |
| Interviews | `/interviews` CRUD and feedback route | Interview scheduling and evaluation |
| Email workspace | `/email-templates`, `/email-drafts` | Templates and editable drafts; no delivery |
| AI assistant | `POST /ai/ask` | Recruitment queries and selected AI generation |

For exact request/response schemas and complete route documentation, run the backend and open `http://localhost:8000/docs`.

### Resume screening workflow and scoring

1. Select an existing job opening and run **Match existing applicants**. Matching is limited to candidates already associated with that job through an application.
2. The backend compares the saved candidate profile/resume with the job’s required skills, minimum experience, education requirements, and description. Results are saved against the application and include score components, evidence summaries, missing/not-evidenced skills, and an explanation.
3. Sort by score, open **Screening details**, and select candidates for comparison. Matching uses the stored information locally; it does not transmit existing candidate data to Gemini.
4. Recruiters make the final decision using the explicit **Shortlist** or **Reject** controls. A score or recommendation never changes an application stage automatically.
5. To screen newly uploaded resumes with Gemini, choose the job, upload PDF/DOCX files, and check the consent box. This separate flow requires `GEMINI_API_KEY`.

The local match score is a weighted average on a 0–100 scale. Defaults are skills **50%**, experience **25%**, education **10%**, and job-description relevance **15%**. Configure them with `SCREENING_WEIGHT_SKILLS`, `SCREENING_WEIGHT_EXPERIENCE`, `SCREENING_WEIGHT_EDUCATION`, and `SCREENING_WEIGHT_DESCRIPTION`. Weights for unavailable or inapplicable evidence are excluded and the remaining weights are normalized. Missing information is reported as unavailable; if no component can be assessed, the result is 0 with an **Insufficient information** explanation, not a rejection. Skills absent from the source are described as **not evidenced**, not confirmed absent. The text matcher filters protected-characteristic terms and does not use a candidate’s name, email, or location to score.

Repeated matching reuses a saved result when the candidate evidence, job requirements, and weights have not changed. Results are recalculated and a new timestamped record is stored when those inputs change. The configurable default weights are listed in `backend/.env.example`.

## Testing

Run backend tests from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

Build/type-check the frontend:

```powershell
cd frontend
npm run build
```

Run the opt-in provider tests only when the corresponding environment credentials are configured. Supabase Storage tests create uniquely named temporary objects and remove them in `finally`; Gemini connectivity sends a minimal non-candidate prompt. Do not set these flags in routine CI unless the runner is authorized to call the real services:

```powershell
$env:RUN_SUPABASE_INTEGRATION_TESTS = "true"
$env:RUN_GEMINI_INTEGRATION_TESTS = "true"
.\.venv\Scripts\python.exe -m pytest backend\tests\test_external_integrations.py -q
```

Gemini timeout/provider-failure handling is also covered by mocked tests and does not require credentials.

## Security, privacy, and operational notes

- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes; plaintext passwords are not stored.
- Supabase Auth manages passwords, sessions, access-token issuance, and refresh. FastAPI validates each bearer token through Supabase Auth and resolves the Supabase Auth UUID to an existing local Fortiv user profile. Local PostgreSQL roles remain authoritative for Admin, Recruiter, and Viewer permissions.
- Authentication is application-managed; Supabase Auth is not used. Protected resource routers use HTTP Bearer authentication, exposed in OpenAPI/Swagger. The frontend stores the app JWT in browser `localStorage` and attaches it to API requests. This remains vulnerable to token theft through a successful XSS attack; use a strict Content Security Policy, avoid unsafe HTML/script injection, and keep dependencies current. A secure HttpOnly cookie migration should be designed end-to-end with CSRF protection rather than partially enabled.
- Roles are enforced by backend dependencies: Admin manages users and all recruitment resources; Recruiter manages recruitment resources; Viewer can read workspace data but cannot mutate it or download resume/supporting-document files. Admin user endpoints never return password hashes. Existing accounts keep their role values; role checks normalize case.
- Login failures are throttled by normalized email and source IP. Defaults are 5 email attempts and 30 IP attempts in 300 seconds, followed by a 60-second temporary block. The limiter is in-memory and per API process; use a shared store or edge/API-gateway rate limiting before scaling to multiple workers or replicas.
- Public recruiter registration is disabled by default. Enable `PUBLIC_REGISTRATION_ENABLED` only when self-service signup is deliberately allowed; all accounts currently share access to the single workspace.
- The application has one shared Fortiv workspace: candidate/job/application records have no organization or workspace ownership column. PostgreSQL RLS is disabled for the mapped app tables; API permissions apply only when requests go through FastAPI. Anyone with database credentials can access the shared database, so keep credentials server-side and restrict network/database access.
- Resume and document files may contain personal data. Restrict access to the upload directory/volumes, protect backups, and define retention/deletion practices before production use.
- PDF/DOCX parsing is local. AI screening sends resume text and job requirement data to Gemini only after the recruiter confirms consent in the screening request.
- Saved-applicant matching uses a deterministic weighted evidence rubric; its score and component notes are review aids, not an automated employment decision.
- Resume content is treated as untrusted input in the screening prompt. The model response is validated against the expected schema and job skill list before it is stored.
- Ask AI does not automatically send candidate profiles or resume contents to Gemini for ordinary database-backed lookup. Selected general prompts and generation tasks may call Gemini.
- Email drafts are stored, but SMTP/provider delivery is not configured. The UI/API must not be interpreted as having sent an email.
- Replace the development JWT secret, use HTTPS/reverse proxy controls for deployment, restrict CORS to trusted origins, and establish database/upload backups.
- Demo data is opt-in. No demo password is built into the source; set `DEMO_ADMIN_PASSWORD` explicitly if a demo admin login is required.


<<<<<<< HEAD
=======
The system remains an internal recruitment tracker with recruiter-driven data entry and document upload. The following are not implemented:

- Automatic monitoring or synchronisation of a Fortiv mailbox/inbox.
- Automatic ingestion of email attachments or candidate enquiries from email.
- Sending email through SMTP, Gmail, Microsoft 365, or another provider.
- Background job queues or asynchronous AI processing.
- A dedicated multi-tenant organisation/workspace model or per-record ownership.
- User deactivation/password reset, role-management UI, audit logging, and enterprise deployment controls.

SQLite is the default for local and Compose development; PostgreSQL/Supabase can be configured through `DATABASE_URL`. This is a shared-workspace model, not multi-tenant isolation. For internet-facing use, add a reviewed session strategy, distributed rate limiting, operational monitoring, audit controls, and a tenant boundary only if product requirements call for one.
>>>>>>> 180b940 (Complete recruitment workflow and improve security)

## Further documentation

- [System architecture](docs/architecture.md)
- [Workflows](docs/workflows.md)
- [Data model](docs/data-model.md)
- [Deployment and operations](docs/deployment.md)
- [Security and privacy](docs/security-privacy.md)


## Supabase Auth configuration

The frontend signs users in with Supabase Auth. FastAPI validates each access token against Supabase Auth and maps the Auth UUID to the existing `users.supabase_auth_id` profile. PostgreSQL recruitment records, local user roles, and the private resume Storage bucket remain in the existing Supabase project.

### Required environment variables

Backend (`.env`):

- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY` (or `SUPABASE_ANON_KEY`) for validating user sessions
- `SUPABASE_SERVICE_ROLE_KEY` for server-side Auth user provisioning and existing private Storage operations; never expose this key to the browser

Frontend (`frontend/.env`):

- `VITE_SUPABASE_URL`
- `VITE_SUPABASE_PUBLISHABLE_KEY` (or `VITE_SUPABASE_ANON_KEY`)
- `VITE_API_URL`

### Link existing Fortiv accounts (Option B)

1. Apply `backend/migrations/20261214_add_supabase_auth_id.sql` to the existing Supabase PostgreSQL database. This is additive and preserves all current users and roles.
2. Set the backend Supabase environment variables.
3. From the repository root, run `python -m backend.scripts.migrate_users_to_supabase_auth`. The script lists existing local user profiles and prompts an administrator to set a new Supabase password for each account.
4. Verify every existing `users` row has a `supabase_auth_id` before allowing those users to sign in. Existing PBKDF2 password hashes cannot be converted into Supabase passwords; each user must receive a new password. The old hash is retained temporarily but is no longer used for authentication.
5. Set the same Supabase project URL and publishable key in the frontend environment and rebuild/restart the frontend and backend.

New users created through the existing administrator-only `POST /api/users` endpoint are created in Supabase Auth and linked to a local profile while preserving the selected Fortiv role. Public self-registration and the former local password login endpoints are disabled.

**Important:** Supabase Auth must be enabled in the Supabase project. Configure the allowed redirect URLs for the frontend origin. Do not place the service-role key in any `VITE_` variable or frontend file.
