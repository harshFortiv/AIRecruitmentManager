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
- [Current scope and limitations](#current-scope-and-limitations)
- [Further documentation](#further-documentation)

## Overview

The system provides a central workspace for recruiters to maintain job openings and candidate records, connect candidates to jobs through applications, follow application stages, store interview feedback, and prepare candidate communications. A React single-page application communicates with a FastAPI REST API. The API uses SQLAlchemy to persist structured records in SQLite and stores uploaded candidate files in a local upload directory or a Docker volume.

Gemini is an optional external AI provider used for selected tasks: extracting structured candidate information from resume text, comparing a resume with a job's requirements, generating interview questions, generating email draft content, and answering general recruitment prompts. Resume parsing itself is local for supported PDF and DOCX files. A recruiter must explicitly consent before a resume is sent to Gemini for screening.

## Capabilities

| Area | Implemented behaviour |
|---|---|
| Recruiter access | First-run workspace setup, login, bearer-token authentication, current-user endpoint |
| Dashboard | Database-backed counts and recruitment pipeline overview |
| Jobs | Create, list/search, view, update, and delete job records |
| Candidates | Create, search, view, update, and delete candidate profiles |
| Resume handling | Upload PDF/DOCX, extract text locally, parse profile fields, review/edit details, store the source file |
| Candidate documents | Upload, download, and delete supporting candidate documents |
| Applications | Associate a candidate with a job, track status and notes, view/update/delete applications, preserve status history |
| AI screening | Compare resume evidence with selected job requirements; persist score, matched/missing skills, explanation, and recommendation |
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
| ORM/database | SQLAlchemy 2 + SQLite | Relational persistence and entity relationships |
| Authentication | PyJWT + PBKDF2-HMAC-SHA256 | Signed bearer tokens and salted password hashing |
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
    DB[(SQLite database\nSQLAlchemy models)]
    Files[(Upload directory\nResume and candidate documents)]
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
3. Protected routers validate the bearer token and resolve the current user.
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
      string status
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

Set a strong unique `JWT_SECRET`. Add `GEMINI_API_KEY` only if you intend to use Gemini features. Keep `.env` out of source control.

### 3. Start the backend

From the repository root:

```powershell
uvicorn backend.app.main:app --reload
```

The API is available at `http://localhost:8000`. Interactive API documentation is at `http://localhost:8000/docs`. The backend initialises the SQLite database and upload directory when it starts.

### 4. Start the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). The frontend defaults to `http://localhost:8000/api`; set `VITE_API_URL` at build/dev time to override it.

### 5. First login

On a new database, use the sign-in page's first-run setup flow to create the initial recruiter/admin account. Do not rely on demo credentials for a real environment.

## Run with Docker Compose

Docker runs locally; publishing an image to Docker Hub is not required.

1. Install and start Docker Desktop.
2. From the project root, create `.env` using the configuration section below. At minimum, replace the default JWT secret.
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

Stop the services with `docker compose down`. Named volumes `fortiv-data` and `fortiv-uploads` retain the SQLite database and uploaded files when containers are recreated. `docker compose down -v` removes those volumes and therefore deletes persisted data; use it only when you intentionally want to reset the local deployment.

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

The application reads environment variables through `backend/app/core/config.py` and `python-dotenv`.

| Variable | Purpose | Default / example |
|---|---|---|
| `JWT_SECRET` | Secret used to sign access tokens; set a long random value | `change-this-secret-before-deployment` in code; Compose has a placeholder fallback |
| `GEMINI_API_KEY` | Enables calls to Google Gemini | Empty (AI calls requiring Gemini will not work) |
| `DATABASE_URL` | SQLAlchemy database connection URL | `sqlite:///./fortiv.db` locally; Compose uses `/app/data/fortiv.db` |
| `UPLOAD_DIR` | Directory for uploaded resumes and supporting files | `uploads` locally; `/app/uploads` in Compose |
| `DEMO_SEED` | Enables sample/demo data on startup | `false` unless explicitly set to `true` |
| `CORS_ORIGINS` | Comma-separated browser origins permitted by FastAPI CORS | Local Vite origins; Compose includes localhost UI origins |
| `VITE_API_URL` | Frontend API base URL, supplied at Vite build time | `http://localhost:8000/api` |

Generate a suitable JWT secret locally, for example:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Paste the generated value into `.env`. Never commit real secrets.

## API overview

All application endpoints are mounted under `/api`. Resource endpoints other than the public setup/login routes require a valid bearer token.

| Resource | Main routes | Purpose |
|---|---|---|
| Authentication | `GET /auth/setup-status`, `POST /auth/setup`, `POST /auth/login`, `GET /auth/me` | First-run setup, login, current recruiter |
| Dashboard | `GET /dashboard` | Summary metrics and pipeline data |
| Candidates | `GET/POST /candidates`, `GET/PATCH/DELETE /candidates/{id}` | Candidate records and search |
| Resume | `POST /candidates/parse-resume`, `POST /candidates/from-resume`, `POST /candidates/{id}/resume` | Parse and store resumes |
| Candidate documents | Candidate document upload/download/delete routes | Supporting files |
| Jobs | `GET/POST /jobs`, `GET/PATCH/DELETE /jobs/{id}` | Job opening management |
| Applications | `GET/POST /applications`, `GET/PATCH/DELETE /applications/{id}` | Job applications and status tracking |
| Screening | `GET /screenings`, job resume screening route | AI-assisted job/resume comparison |
| Questions | `/questions` CRUD and batch routes; job question generation route | Interview question bank and generation |
| Interviews | `/interviews` CRUD and feedback route | Interview scheduling and evaluation |
| Email workspace | `/email-templates`, `/email-drafts` | Templates and editable drafts; no delivery |
| AI assistant | `POST /ai/ask` | Recruitment queries and selected AI generation |

For exact request/response schemas and complete route documentation, run the backend and open `http://localhost:8000/docs`.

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

## Security, privacy, and operational notes

- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes; plaintext passwords are not stored.
- Login returns a signed JWT bearer token with a 12-hour expiry. The frontend stores it in browser `localStorage` and attaches it to API requests.
- Protected resource routers use the current-user dependency. Review authorization roles and permissions before introducing additional user roles or exposing the system outside a trusted internal environment.
- Resume and document files may contain personal data. Restrict access to the upload directory/volumes, protect backups, and define retention/deletion practices before production use.
- PDF/DOCX parsing is local. AI screening sends resume text and job requirement data to Gemini only after the recruiter confirms consent in the screening request.
- Resume content is treated as untrusted input in the screening prompt. The model response is validated against the expected schema and job skill list before it is stored.
- Ask AI does not automatically send candidate profiles or resume contents to Gemini for ordinary database-backed lookup. Selected general prompts and generation tasks may call Gemini.
- Email drafts are stored, but SMTP/provider delivery is not configured. The UI/API must not be interpreted as having sent an email.
- Replace the development JWT secret, use HTTPS/reverse proxy controls for deployment, restrict CORS to trusted origins, and establish database/upload backups.
- Demo data is opt-in. Demo-mode sample credentials are for local development only and must never be used in production.

## Current scope and limitations

The source snapshot is an internal recruitment tracker with recruiter-driven data entry and document upload. The following are not implemented in this snapshot unless separately added later:

- Automatic monitoring or synchronisation of a Fortiv mailbox/inbox.
- Automatic ingestion of email attachments or candidate enquiries from email.
- Sending email through SMTP, Gmail, Microsoft 365, or another provider.
- Background job queues or asynchronous AI processing.
- A dedicated multi-tenant organisation/workspace model.
- Production-grade role/permission administration, audit logging, and enterprise deployment controls.

The database currently uses SQLite. For a larger multi-user production deployment, assess a managed relational database, stronger authorisation boundaries, file storage strategy, operational monitoring, and migration tooling.

## Further documentation

- [System architecture](docs/architecture.md)
- [Workflows](docs/workflows.md)
- [Data model](docs/data-model.md)
- [Deployment and operations](docs/deployment.md)
- [Security and privacy](docs/security-privacy.md)
