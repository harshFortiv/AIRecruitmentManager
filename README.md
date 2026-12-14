# Fortiv AI Recruitment Manager

An AI-powered internal recruitment management platform developed for **Fortiv Solutions** to centralize candidate applications, resume management, job openings, AI-assisted candidate screening, and recruitment pipeline tracking.

The platform replaces fragmented recruitment processes with a centralized application that helps recruiters manage candidates, evaluate resumes against job requirements, track application progress, and collaborate through role-based access.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Project Objectives](#3-project-objectives)
4. [Key Features](#4-key-features)
5. [Technology Stack](#5-technology-stack)
6. [System Architecture](#6-system-architecture)
7. [Application Workflow](#7-application-workflow)
8. [Authentication and Authorization](#8-authentication-and-authorization)
9. [AI Resume Screening Workflow](#9-ai-resume-screening-workflow)
10. [Recruitment Pipeline Workflow](#10-recruitment-pipeline-workflow)
11. [Database Architecture](#11-database-architecture)
12. [Resume Storage Workflow](#12-resume-storage-workflow)
13. [Project Structure](#13-project-structure)
14. [Installation and Setup](#14-installation-and-setup)
15. [Environment Configuration](#15-environment-configuration)
16. [Running the Application](#16-running-the-application)
17. [API Overview](#17-api-overview)
18. [Security Considerations](#18-security-considerations)
19. [Testing](#19-testing)
20. [Future Improvements](#20-future-improvements)

---

# 1. Project Overview

The **Fortiv AI Recruitment Manager** is a full-stack recruitment management system designed to simplify and organize the internal hiring process.

Recruitment teams often receive applications through email, containing resumes, portfolios, cover letters, and other documents. Managing these applications manually can become difficult when multiple job openings and candidates are involved.

This application provides a centralized workspace where authorized team members can:

- Manage job openings.
- Register and maintain candidate profiles.
- Store and access candidate resumes.
- Perform AI-assisted resume screening.
- Evaluate candidate suitability against job requirements.
- Track application progress.
- Manage interviews and recruitment activities.
- Monitor recruitment performance through dashboards.

The application uses Supabase for authentication, PostgreSQL for persistent application data, and Supabase Storage for resume files.

---

# 2. Problem Statement

Traditional recruitment workflows frequently involve:

- Candidate information scattered across email inboxes.
- Manual downloading and reviewing of resumes.
- Difficulty comparing candidates for different job openings.
- Repeated data entry.
- Limited visibility into candidate application status.
- Difficulty tracking recruitment progress across multiple openings.
- Lack of centralized reporting and analytics.

The objective of this project is to address these problems through a centralized recruitment platform with AI-assisted resume evaluation.

---

# 3. Project Objectives

The primary objectives are:

1. Centralize recruitment-related information.
2. Replace synthetic demonstration data with actual user-entered records.
3. Provide structured candidate and job management.
4. Automate parts of resume analysis using AI.
5. Maintain persistent recruitment records.
6. Provide secure authentication and role-based access.
7. Store resumes securely using Supabase Storage.
8. Provide visibility into recruitment activities and application progress.
9. Keep backend functionality modular and maintainable.

---

# 4. Key Features

## 4.1 Authentication

- Supabase Auth integration.
- Email and password authentication.
- Session persistence.
- Automatic token refresh through the Supabase client.
- Backend verification of Supabase access tokens.
- Mapping authenticated users to existing application profiles.

## 4.2 Role-Based Access Control

The application supports three user roles:

| Role | Responsibility |
|---|---|
| Admin | Administrative access and user management |
| Recruiter | Candidate, job, screening, and recruitment management |
| Viewer | Read-oriented access to permitted recruitment information |

Backend authorization is responsible for enforcing permissions.

## 4.3 Candidate Management

- Register candidates.
- Maintain candidate profiles.
- Store candidate contact information.
- Associate candidates with applications.
- Access candidate resumes and recruitment history.

## 4.4 Job Management

- Create job openings.
- Maintain job descriptions.
- Define job requirements.
- Manage multiple openings.
- Associate candidates with relevant positions.

## 4.5 AI Resume Screening

- Extract resume content.
- Analyze candidate information.
- Compare resume information against job requirements.
- Generate structured AI-assisted screening results.
- Present screening information to recruiters for review.

AI-generated assessments are intended to support recruiter decisions, not replace human evaluation.

## 4.6 Application Management

- Create and maintain applications.
- Associate candidates with job openings.
- Track application status.
- Monitor candidate progress through recruitment stages.

## 4.7 Recruitment Dashboard

The dashboard provides an overview of recruitment activity, including relevant candidate, job, and application information.

Dashboard information should be based on persisted application records rather than fabricated demonstration results.

## 4.8 Interview Management

Supports interview-related recruitment activities and candidate tracking.

## 4.9 Resume Storage

- Resume files are stored in Supabase Storage.
- Files are kept in a private storage bucket.
- Application records maintain the relevant file references.
- Access is controlled through the application.

---

# 5. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React | User interface |
| Programming Language | TypeScript | Frontend type safety |
| Build Tool | Vite | Frontend development and production builds |
| Styling | Tailwind CSS | UI styling |
| UI Components | shadcn/ui | Reusable interface components |
| HTTP Client | Axios | Frontend-backend communication |
| Charts | Recharts | Dashboard visualization |
| Icons | Lucide React | Interface icons |
| Backend | FastAPI | REST API and business logic |
| Backend Language | Python | Application development |
| Validation | Pydantic | Request and response validation |
| ORM | SQLAlchemy | Database operations |
| Authentication | Supabase Auth | User identity and sessions |
| Database | PostgreSQL | Persistent recruitment data |
| File Storage | Supabase Storage | Resume and document storage |
| AI Integration | Google Gemini | AI-assisted resume screening |
| Resume Parsing | PyMuPDF / python-docx | Resume text extraction |
| Deployment | Docker / Docker Compose | Containerized application setup |
| Web Server | Nginx | Frontend serving and reverse proxy, where configured |
| Testing | Pytest | Backend testing |

---

# 6. System Architecture

The application follows a frontend-backend architecture.

The frontend handles user interaction and communicates with the FastAPI backend. Supabase Auth manages user identity, while FastAPI verifies access tokens and enforces application permissions.

PostgreSQL stores recruitment records, Supabase Storage stores uploaded resumes, and the AI integration processes resume content for screening.

## 6.1 High-Level Architecture

```mermaid
flowchart TB
    U[Admin / Recruiter / Viewer]

    subgraph FRONTEND["Frontend Layer"]
        UI[React + TypeScript]
        AUTH[Supabase JavaScript Client]
        API[Axios API Client]
        PAGES[Dashboard / Candidates / Jobs / Applications]
    end

    subgraph AUTH_LAYER["Authentication Layer"]
        SA[Supabase Auth]
        JWT[Supabase Access Token]
    end

    subgraph BACKEND["Backend Layer"]
        FASTAPI[FastAPI Application]
        MW[Authentication and Authorization]
        ROUTES[API Routes]
        SERVICES[Business Services]
        PARSER[Resume Parsing]
        AI[AI Screening Service]
    end

    subgraph DATA["Data and Storage Layer"]
        DB[(Supabase PostgreSQL)]
        STORAGE[(Private Supabase Storage)]
    end

    GEMINI[Google Gemini API]

    U --> UI
    UI --> PAGES
    UI --> AUTH
    AUTH --> SA
    SA --> JWT
    JWT --> API
    API --> FASTAPI
    FASTAPI --> MW
    MW --> ROUTES
    ROUTES --> SERVICES
    SERVICES --> DB
    SERVICES --> STORAGE
    SERVICES --> PARSER
    PARSER --> AI
    AI --> GEMINI
    AI --> SERVICES
    SERVICES --> ROUTES
    ROUTES --> API
    API --> UI
```

## 6.2 Architectural Responsibilities

| Component | Responsibility |
|---|---|
| React frontend | User interaction and presentation |
| Supabase Auth | Authentication and session management |
| Axios client | API requests with access tokens |
| FastAPI | Backend API and request handling |
| Authorization layer | User identity and role verification |
| Service layer | Recruitment business logic |
| SQLAlchemy | Database access |
| PostgreSQL | Persistent recruitment information |
| Supabase Storage | Resume file storage |
| Resume parser | Extract text from supported resume formats |
| Gemini | AI-assisted resume analysis |

---

# 7. Application Workflow

The following diagram represents the overall application workflow.

```mermaid
flowchart TD
    START([Application Start])
    LOGIN[User Opens Application]
    AUTH[Authenticate Through Supabase]
    VERIFY[Backend Verifies Access Token]
    PROFILE[Load Linked User Profile]
    ROLE{Check User Role}
    DASH[Display Dashboard]

    CAND[Manage Candidates]
    JOB[Manage Job Openings]
    RESUME[Upload Resume]
    SCREEN[AI Resume Screening]
    APP[Create / Update Application]
    PIPE[Track Recruitment Pipeline]
    INTERVIEW[Manage Interview Activities]
    REPORT[View Recruitment Dashboard]

    DENIED[Access Denied]
    END([Logout])

    START --> LOGIN
    LOGIN --> AUTH
    AUTH --> VERIFY
    VERIFY --> PROFILE
    PROFILE --> ROLE
    ROLE -->|Authorized| DASH
    ROLE -->|Unauthorized| DENIED

    DASH --> CAND
    DASH --> JOB
    CAND --> RESUME
    RESUME --> SCREEN
    SCREEN --> APP
    JOB --> APP
    APP --> PIPE
    PIPE --> INTERVIEW
    PIPE --> REPORT

    DASH --> END
```

### Workflow Explanation

1. A user opens the application.
2. The user authenticates through Supabase Auth.
3. The frontend obtains a Supabase access token.
4. The token is sent to FastAPI with API requests.
5. FastAPI validates the token.
6. The backend retrieves the corresponding application user profile.
7. The user's role determines permitted actions.
8. The user accesses the relevant recruitment modules.
9. Candidate and job information is stored in PostgreSQL.
10. Resume documents are stored in private Supabase Storage.
11. AI screening results are made available for recruiter review.
12. Recruitment progress is reflected in the application and dashboard.

---

# 8. Authentication and Authorization

The application uses Supabase Auth for identity management while maintaining a separate application user profile in PostgreSQL.

This separation allows authentication and recruitment-specific user information to be managed independently.

## 8.1 Authentication Architecture

```mermaid
sequenceDiagram
    actor User
    participant Frontend as React Frontend
    participant Supabase as Supabase Auth
    participant API as FastAPI
    participant DB as PostgreSQL

    User->>Frontend: Enter email and password
    Frontend->>Supabase: signInWithPassword()
    Supabase-->>Frontend: Access token and session
    Frontend->>API: API request with Bearer token
    API->>Supabase: Validate access token
    Supabase-->>API: Authenticated user identity
    API->>DB: Find linked application user
    DB-->>API: User profile and role
    API->>API: Check authorization
    API-->>Frontend: Authorized response
    Frontend-->>User: Display requested page
```

## 8.2 User Profile Linking

The existing application user records are preserved.

The `supabase_auth_id` column links a local application user to the corresponding Supabase Auth user.

Conceptually:

```text
Supabase Auth User
       |
       | UUID
       |
       v
Application User Profile
       |
       +---- id
       +---- name
       +---- email
       +---- role
       +---- supabase_auth_id
```

This approach avoids replacing existing recruitment user records during the authentication migration.

## 8.3 Authentication Workflow

1. An administrator or authorized process creates a Supabase Auth account.
2. The existing application user profile is linked to the Supabase Auth UUID.
3. The user signs in through the frontend.
4. Supabase returns an access token.
5. Axios attaches the token to backend requests.
6. FastAPI validates the token.
7. The backend resolves the application profile.
8. Role-based permissions are enforced.

---

# 9. AI Resume Screening Workflow

AI-assisted screening is one of the central capabilities of the platform.

The purpose is to reduce repetitive manual resume review and provide recruiters with structured information for evaluating candidate suitability.

## 9.1 Screening Architecture

```mermaid
flowchart TD
    A[Recruiter Selects Candidate]
    B[Select Relevant Job Opening]
    C[Retrieve Resume Reference]
    D[Read Resume From Private Storage]
    E[Extract Resume Text]
    F{Supported and Readable Format?}
    G[Return Validation Error]
    H[Prepare Screening Input]
    I[Send Resume and Job Context to Gemini]
    J[Receive AI Screening Output]
    K[Validate Structured Response]
    L{Valid Result?}
    M[Handle Screening Error]
    N[Present Results to Recruiter]
    O[Recruiter Reviews Assessment]
    P[Continue Recruitment Process]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F -->|No| G
    F -->|Yes| H
    H --> I
    I --> J
    J --> K
    K --> L
    L -->|No| M
    L -->|Yes| N
    N --> O
    O --> P
```

## 9.2 Screening Steps

1. Recruiter selects a candidate and job opening.
2. The application retrieves the candidate's resume reference.
3. The resume is accessed from private storage.
4. The backend extracts text from the supported document format.
5. Resume content and job requirements are prepared for analysis.
6. The AI service evaluates the available information.
7. The response is validated before being returned.
8. The recruiter reviews the assessment.
9. The recruiter makes the final recruitment decision.

**Important:** AI screening is decision support. A generated score or recommendation must not automatically determine whether a candidate is hired or rejected.

---

# 10. Recruitment Pipeline Workflow

The recruitment pipeline represents the progress of candidates through the hiring process.

```mermaid
flowchart TD
    A[Application Received]
    B[Candidate Profile Created]
    C[Resume Available]
    D[Initial Screening]
    E{Recruiter Review}
    F[Shortlisted]
    G[Further Evaluation]
    H[Interview Stage]
    I{Interview Outcome}
    J[Selected]
    K[Rejected]
    L[On Hold]
    M[Application Closed]

    A --> B
    B --> C
    C --> D
    D --> E
    E -->|Proceed| F
    E -->|Reject| K
    E -->|Hold| L
    F --> G
    G --> H
    H --> I
    I -->|Positive| J
    I -->|Negative| K
    I -->|Pending| L
    J --> M
    K --> M
    L --> M
```

The exact status names and permitted transitions should follow the values implemented in the backend.

Recruiters can use application status information to monitor candidate progress and identify pending recruitment activities.

---

# 11. Database Architecture

PostgreSQL is used to persist recruitment information.

SQLAlchemy provides the backend database access layer.

The application maintains user profiles separately from Supabase Auth identities.

## 11.1 Main Data Domains

| Entity | Purpose |
|---|---|
| Users | Application users and their roles |
| Candidates | Candidate profile information |
| Jobs | Job openings and requirements |
| Applications | Candidate-to-job relationships and status |
| Interviews | Interview-related information |
| Resume references | Links and metadata associated with stored resume files |

The actual table names, columns, relationships, and constraints are defined by the backend models and database migrations.

## 11.2 Conceptual Entity Relationship Diagram

```mermaid
erDiagram
    USERS {
        uuid id PK
        string name
        string email
        string role
        string supabase_auth_id UK
    }

    CANDIDATES {
        uuid id PK
        string name
        string email
        string resume_path
    }

    JOBS {
        uuid id PK
        string title
        string description
        string status
    }

    APPLICATIONS {
        uuid id PK
        uuid candidate_id FK
        uuid job_id FK
        string status
    }

    INTERVIEWS {
        uuid id PK
        uuid application_id FK
        datetime scheduled_at
        string status
    }

    CANDIDATES ||--o{ APPLICATIONS : submits
    JOBS ||--o{ APPLICATIONS : receives
    APPLICATIONS ||--o{ INTERVIEWS : has
```

This is a conceptual relationship diagram, not a substitute for the actual SQLAlchemy schema.

---

# 12. Resume Storage Workflow

Resume documents are stored separately from the main recruitment database.

Supabase Storage is used for private file storage, while PostgreSQL maintains the application-level references and associated metadata.

```mermaid
sequenceDiagram
    actor Recruiter
    participant UI as React Frontend
    participant API as FastAPI
    participant Storage as Supabase Storage
    participant DB as PostgreSQL

    Recruiter->>UI: Select resume file
    UI->>API: Submit resume upload
    API->>API: Validate file and request
    API->>Storage: Upload resume
    Storage-->>API: Storage reference
    API->>DB: Save candidate and file metadata
    DB-->>API: Saved record
    API-->>UI: Upload success
    UI-->>Recruiter: Display candidate information
```

Storage access should remain private and should be controlled through authenticated application workflows.

---

# 13. Project Structure

The application is separated into frontend and backend components.

The following is a logical structure; consult the repository for the exact current file names.

```text
internal-recruitment/
│
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── services/
│   │   │   ├── api.ts
│   │   │   ├── recruitment.ts
│   │   │   └── supabase.ts
│   │   ├── hooks/
│   │   ├── layouts/
│   │   └── App.tsx
│   │
│   ├── public/
│   ├── package.json
│   └── vite.config.ts
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── auth.py
│   │   │   ├── security.py
│   │   │   ├── dependencies.py
│   │   │   └── config.py
│   │   │
│   │   ├── routes/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── ai/
│   │   ├── database/
│   │   └── main.py
│   │
│   ├── migrations/
│   └── scripts/
│       └── migrate_users_to_supabase_auth.py
│
├── docs/
│
├── docker-compose.yml
├── .gitignore
└── README.md
```

### Backend Responsibilities

- `core/`: Configuration, authentication, and security.
- `routes/`: API endpoints.
- `models/`: SQLAlchemy database models.
- `schemas/`: Pydantic request and response validation.
- `services/`: Recruitment business logic.
- `ai/`: AI-related screening functionality.
- `database/`: Database connection and supporting code.
- `scripts/`: Maintenance and migration scripts.

### Frontend Responsibilities

- `pages/`: Application pages.
- `components/`: Reusable interface components.
- `services/`: API communication and Supabase client.
- `hooks/`: Reusable React hooks.
- `layouts/`: Shared application layouts.
- `App.tsx`: Application routing and authentication state.

---

# 14. Installation and Setup

## Prerequisites

Install the following:

- Python 3.10 or later (use the version supported by the backend dependencies).
- Node.js and npm.
- Git.
- PostgreSQL through Supabase.
- A Supabase project.
- A Google Gemini API key if AI screening is enabled.
- Docker Desktop if using the containerized setup.

## Step 1: Clone the Repository

```bash
git clone https://github.com/harshFortiv/AIRecruitmentManager.git
cd AIRecruitmentManager
```

## Step 2: Backend Setup

Create and activate a Python virtual environment:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies using the repository's dependency file:

```powershell
pip install -r requirements.txt
```

Return to the project root after installation:

```powershell
cd ..
```

## Step 3: Frontend Setup

```powershell
cd frontend
npm install
npm install @supabase/supabase-js
```

Return to the project root:

```powershell
cd ..
```

---

# 15. Environment Configuration

Environment variables must be configured locally and must never be committed to GitHub.

## Backend Environment

Create the backend environment file at the location expected by the backend configuration.

Example configuration:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DATABASE

SUPABASE_URL=https://YOUR_PROJECT.supabase.co

SUPABASE_PUBLISHABLE_KEY=YOUR_SUPABASE_PUBLISHABLE_KEY

SUPABASE_SERVICE_ROLE_KEY=YOUR_SUPABASE_SERVICE_ROLE_KEY

JWT_SECRET=YOUR_LONG_RANDOM_SECRET

GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

The service-role key must only be used by trusted server-side code. It must never be exposed to the frontend.

## Frontend Environment

Create `frontend/.env`:

```env
VITE_SUPABASE_URL=https://YOUR_PROJECT.supabase.co

VITE_SUPABASE_PUBLISHABLE_KEY=YOUR_SUPABASE_PUBLISHABLE_KEY
```

Use the publishable key in the frontend. Never put the service-role key in a `VITE_` variable.

## Supabase Configuration

1. Create or select a Supabase project.
2. Configure Supabase Auth.
3. Configure email/password authentication.
4. Create the required PostgreSQL schema.
5. Apply the database migrations.
6. Add the `supabase_auth_id` field to the application user table.
7. Create a private storage bucket for resumes.
8. Configure appropriate storage policies.
9. Create and link the required Auth accounts to existing application profiles.

Do not run migration scripts against production data without first reviewing their effects.

---

# 16. Running the Application

## Start the Backend

From the project root:

```powershell
uvicorn backend.app.main:app --reload
```

The backend's actual import path should match the entry point in the current repository.

FastAPI interactive documentation is generally available at:

```text
http://127.0.0.1:8000/docs
```

## Start the Frontend

Open another terminal:

```powershell
cd frontend
npm run dev
```

Vite normally serves the application at:

```text
http://localhost:5173
```

Use the actual URL displayed in the terminal if the port changes.

## Docker Setup

If Docker Compose is configured in the repository:

```powershell
docker compose up --build
```

Stop the services with:

```powershell
docker compose down
```

---

# 17. API Overview

FastAPI provides the backend API.

The following table describes the logical API areas; exact routes and HTTP methods should be checked against the current route implementation.

| API Area | Responsibility |
|---|---|
| Authentication | Authenticated user profile and access verification |
| Candidates | Candidate creation, retrieval, and updates |
| Jobs | Job opening management |
| Applications | Candidate applications and status updates |
| Resume | Resume upload and retrieval workflows |
| Screening | AI-assisted resume evaluation |
| Interviews | Interview-related operations |
| Dashboard | Recruitment statistics and summaries |

All protected API requests should include a valid Supabase access token.

Example:

```http
Authorization: Bearer YOUR_SUPABASE_ACCESS_TOKEN
```

---

# 18. Security Considerations

Security is important because the application processes personal candidate information and resumes.

Key considerations:

- Supabase Auth is used for user authentication.
- FastAPI verifies Supabase access tokens.
- Application roles are checked on the backend.
- Service-role credentials remain server-side.
- Resume storage uses a private bucket.
- Database credentials are kept in environment variables.
- Uploaded files should be validated before processing.
- AI screening output should be reviewed by recruiters.
- Sensitive candidate information should not be exposed through unnecessary API responses.
- Production deployments should use HTTPS.
- Database and storage access policies must be reviewed before production use.

**Credential safety:** Never commit `.env` files, API keys, passwords, service-role keys, or private tokens.

---

# 19. Testing

Testing should cover both frontend and backend behavior.

## Backend

Run the backend test suite from the project root:

```powershell
pytest
```

## Frontend

Run a production build:

```powershell
cd frontend
npm run build
```

## Important Test Areas

| Area | What to Verify |
|---|---|
| Authentication | Valid and invalid login |
| Session | Session restoration and logout |
| Authorization | Admin, Recruiter, and Viewer permissions |
| Candidates | Candidate CRUD operations |
| Jobs | Job CRUD operations |
| Applications | Application creation and status updates |
| Resume Upload | File validation and storage |
| AI Screening | Validated AI response and error handling |
| Database | Persistent records and relationships |
| Dashboard | Statistics derived from stored records |

---

# 20. Future Improvements

Potential future enhancements include:

- Email inbox integration for centralized application intake.
- Automated attachment extraction from recruitment emails.
- Advanced candidate-job matching.
- More detailed recruitment analytics.
- Candidate activity history.
- Improved audit logging.
- Automated recruitment notifications.
- Advanced search and filtering.

These are potential extensions and should not be interpreted as already implemented functionality.

---

## Project Information

**Project:** Fortiv AI Recruitment Manager  
**Organization:** Fortiv Solutions  
**Category:** AI-Powered Recruitment Management System  
**Architecture:** Full-Stack Web Application  
**Frontend:** React + TypeScript  
**Backend:** FastAPI + Python  
**Database:** PostgreSQL  
**Authentication:** Supabase Auth  
**Storage:** Supabase Storage  
**AI Integration:** Google Gemini  
**Repository:** [harshFortiv/AIRecruitmentManager](https://github.com/harshFortiv/AIRecruitmentManager)

---

## Disclaimer

This project is an internal recruitment management application. AI-generated screening information is intended to assist recruiters and should not replace human judgment or independent candidate evaluation.
