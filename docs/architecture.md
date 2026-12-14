# System Architecture

## 1. Architectural style

The current implementation is a modular monolith with a browser-based single-page application and a single FastAPI backend. The frontend, API, relational database, file storage, and optional Gemini service are separated by clear responsibilities, but the backend is deployed as one process/container rather than as independent microservices.

## 2. Logical component architecture

```mermaid
flowchart TB
  subgraph Presentation[Presentation tier]
    Browser[Recruiter browser]
    React[React 19 + TypeScript SPA]
    Pages[Workspace pages and dialogs]
    FrontendServices[Axios API service modules]
    Browser --> React --> Pages --> FrontendServices
  end
  subgraph Application[Application tier — FastAPI]
    Middleware[CORS middleware]
    AuthRoutes[Auth routes]
    ResourceRoutes[Candidate / Job / Application routes]
    WorkflowRoutes[Screening / Interview / Question / Email routes]
    AssistantRoutes[Dashboard / Ask AI routes]
    Schemas[Pydantic contracts]
    DomainServices[Candidate, job, application, interview, screening services]
    Core[Config, JWT, password utilities]
    DocumentAI[PDF/DOCX parser and prompt builders]
    GeminiClient[Gemini HTTP client]
    FrontendServices --> Middleware
    Middleware --> AuthRoutes
    Middleware --> ResourceRoutes
    Middleware --> WorkflowRoutes
    Middleware --> AssistantRoutes
    AuthRoutes --> Core
    ResourceRoutes --> Schemas
    WorkflowRoutes --> Schemas
    AssistantRoutes --> Schemas
    ResourceRoutes --> DomainServices
    WorkflowRoutes --> DomainServices
    AssistantRoutes --> DomainServices
    DomainServices --> Core
    ResourceRoutes --> DocumentAI
    WorkflowRoutes --> DocumentAI
    AssistantRoutes --> GeminiClient
    DocumentAI --> GeminiClient
  end
  subgraph Persistence[Persistence tier]
    ORM[SQLAlchemy ORM]
    RelationalDB[(SQLite local or PostgreSQL)]
    Uploads[(Private Supabase Storage\nor restricted local upload directory)]
    DomainServices --> ORM --> RelationalDB
    DocumentAI --> Uploads
    ResourceRoutes --> Uploads
  end
  GeminiClient <-->|HTTPS API| Gemini[Google Gemini]
```

## 3. Frontend architecture

- `App.tsx` is the application shell: authentication state, data loading, navigation/workspace selection, and top-level interactions.
- `components/WorkspacePages.tsx` provides the main dashboard and resource views.
- `components/dialogs/RecruitmentDialogs.tsx` contains create/edit and detail dialogs.
- `components/common/RecruitmentCommon.tsx` contains reusable presentation elements.
- `pages/Login.tsx` handles first-run setup and login UI.
- `services/api.ts` creates the Axios client, reads the stored token, and attaches the bearer header.
- `services/recruitment.ts` groups endpoint calls by resource.
- `types/index.ts` contains TypeScript contracts used by the UI.

## 4. Backend architecture

| Package | Responsibility |
|---|---|
| `routes/` | HTTP routing, dependency injection, endpoint-level request handling |
| `schemas/` | Pydantic validation and typed API contracts |
| `services/` | Recruitment business operations and database transaction logic |
| `models/` | SQLAlchemy entity definitions and relationships |
| `database/` | Engine/session lifecycle, schema creation, startup initialisation and optional seed data |
| `core/` | Environment configuration, current-user dependency, password hashing and JWT helpers |
| `ai/` | Resume extraction, Gemini HTTP integration, and prompt construction |
| `utils/` | Shared date, parsing, visibility, and serialisation helpers |

## 5. AI and document processing boundary

```mermaid
sequenceDiagram
  actor Recruiter
  participant UI as React UI
  participant API as FastAPI
  participant Parser as Local PDF/DOCX parser
  participant DB as SQLite + file storage
  participant Gemini as Gemini API
  Recruiter->>UI: Select resume and job
  UI->>API: Upload resume
  API->>Parser: Extract text locally
  Parser-->>API: Resume text and extracted profile fields
  API->>DB: Save file and candidate data (after review/confirmation flow)
  DB-->>API: Persisted candidate/application
  API-->>UI: Candidate data
  Recruiter->>UI: Request screening and confirm consent
  UI->>API: Screening request + consent flag
  API->>Gemini: Resume text + job requirements
  Gemini-->>API: Structured score, evidence, skill matches/gaps
  API->>API: Validate response and allowed skill names
  API->>DB: Persist screening result
  API-->>UI: Screening result
```

The local parser supports PDF and DOCX. The AI provider is external and optional. Screening fails closed if consent is absent, resume text is missing, Gemini is unavailable, or the response fails validation. Supabase provides PostgreSQL and optional private Storage; application login is custom JWT authentication, not Supabase Auth.

## 6. Deployment topology

The Compose configuration builds a Python backend image and a multi-stage frontend image. The frontend build uses Node, then copies static assets into Nginx. Compose maps the UI to host port `5173` and API to `8000`; local SQLite and uploads use named volumes when PostgreSQL or Supabase Storage is not configured.

```mermaid
flowchart LR
  User[Browser] -->|localhost:5173| Nginx[Nginx frontend container]
  Nginx --> Static[Built React assets]
  User -->|localhost:8000/api| FastAPI[FastAPI backend container]
  FastAPI --> DB[(SQLite volume or configured PostgreSQL)]
  FastAPI --> Uploads[(fortiv-uploads volume)]
  FastAPI -. optional HTTPS .-> Gemini[Gemini API]
```

## 7. Key architectural decisions

1. **Modular monolith:** simple local development and deployment while preserving route/service/model separation.
2. **SQLite local default:** low operational overhead for development; PostgreSQL is supported for the configured internal deployment.
3. **Local resume extraction:** document text extraction does not require sending every uploaded file to an AI provider.
4. **Explicit AI consent:** screening requests include a consent flag before resume text is sent to Gemini.
5. **Structured AI outputs:** Pydantic validation and skill checks reduce the risk of persisting malformed model output.
6. **Separate document storage:** database rows store metadata and paths; resume bytes live in private Supabase Storage when configured, otherwise in the restricted upload directory.
7. **Single shared workspace:** current records have no organization/workspace ownership; API role checks are not tenant isolation or PostgreSQL RLS.
