# Data Model and Persistence

## Entity summary

| Entity/table | Purpose | Important relationships/constraints |
|---|---|---|
| `users` | Recruiter/admin accounts | Unique indexed email; password hash; role; demo marker |
| `candidates` | Candidate profile and extracted resume text | One-to-many applications and candidate documents |
| `candidate_documents` | Supporting document metadata and storage path | Belongs to candidate; candidate deletion cascades |
| `jobs` | Job openings and requirements | One-to-many applications |
| `applications` | Candidate's application to a job | Foreign keys to candidate and job; unique candidate/job index |
| `application_status_history` | Timeline of application status changes | Belongs to application; ordered by change time |
| `screening_results` | AI screening outcome | Belongs to application |
| `questions` | Reusable interview question bank | Role, category, difficulty, expected answer and evaluation criteria |
| `interviews` | Interview schedule and status | Belongs to application; one-to-many feedback |
| `interview_feedback` | Interview rating and recommendation | Belongs to interview |
| `email_templates` | Reusable communication templates | May be referenced by drafts |
| `email_drafts` | Saved unsent candidate communication | Optional template reference |

## Persistence details

- SQLAlchemy 2 defines the relational entities and relationships.
- SQLite is the default local database (`fortiv.db`).
- The Compose configuration uses `/app/data/fortiv.db` in the `fortiv-data` named volume.
- Resume and supporting document bytes are stored in the configured upload directory (`uploads` locally; `/app/uploads` in Compose).
- Candidate resume text is also stored in the candidate record to support searching and AI screening.
- JSON-like arrays such as skills and matched/missing skills are stored as text and serialised by the application.
- Startup initialisation creates missing tables and adds selected compatibility columns to existing databases. Back up the database before deploying code updates.

## Candidate-to-job association

A candidate does not connect directly to a job. The `applications` table represents that association and stores status, notes, and applied timestamp. The unique index `uq_app_candidate_job` ensures a candidate cannot have duplicate application rows for the same job.

## Demo-data handling

Several entities contain an `is_demo` flag. Normal application queries use visibility helpers to hide demo records unless `DEMO_SEED=true`. Demo seed data is intended for development and is not representative production candidate data.
