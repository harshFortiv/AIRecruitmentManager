# Security and Privacy Notes

This document describes security-related behaviour visible in the supplied source code and identifies operational controls that should be considered before production deployment.

## Implemented controls

1. **Password hashing:** Passwords are hashed using PBKDF2-HMAC-SHA256 with a random 16-byte salt and 310,000 iterations. Verification uses a constant-time comparison.
2. **JWT authentication:** Successful setup/login issues an HS256 token with a 12-hour expiry, required Fortiv issuer and configured audience. The backend checks the signing key, fixed algorithm, issuer, audience, expiry, subject, and current database user on each protected request.
3. **Backend role enforcement:** Admin can manage users and all recruitment resources; Recruiter can write recruitment resources; Viewer can read workspace data but cannot write or download resume/supporting-document files. Role checks use the database value, so a role change affects existing tokens on their next request.
4. **CORS configuration:** Allowed origins are controlled through `CORS_ORIGINS`.
5. **Login throttling:** Failed logins are limited by normalized email and source IP with a configurable time window and temporary block. The default limiter is in-memory and per API process.
6. **Resume size handling:** Resume endpoints read up to 10 MB plus one byte to detect an over-limit file.
7. **AI consent gate:** Screening requires `consent_to_gemini` to be true before sending resume text to Gemini.
8. **AI response validation:** Screening output is validated against the expected schema; matched/missing skill names are checked against the job's declared skills before persistence.
9. **Demo separation:** Demo records are flagged and hidden from normal-mode queries.

## Sensitive data handled

Candidate profiles, contact details, employment history, resume text, uploaded resumes, supporting documents, interview feedback, and recruiter notes can contain personal or confidential information. Access to the database, uploads, logs, backups, and container volumes should be restricted.

## Important limitations and recommended hardening

- The frontend stores the bearer token in `localStorage`, which is accessible to scripts running in the origin. Keep the React dependency tree current, use a strict Content Security Policy, avoid unsafe HTML/script injection, and review third-party scripts. A secure HttpOnly cookie design needs SameSite/Secure settings, CSRF defenses, and coordinated frontend/backend changes; do not make a partial switch.
- The rate limiter is process-local. It does not coordinate across Uvicorn workers, containers, or restarts; deploy a shared limiter or gateway protection before scaling horizontally.
- This is one shared workspace: records have no workspace/organization owner. Any authorized account can read the shared ATS dataset; Viewer is read-only at the API boundary, with resumes/documents restricted. There is no tenant isolation.
- PostgreSQL RLS is disabled for the mapped app tables, and custom app JWTs are not Supabase Auth JWTs. Database access is performed by the backend using a server-side connection, so database credentials must remain private and network access restricted.
- User management is API-only: admins can create users and change roles, but there is no UI for role administration, account suspension, or password reset.
- The first-run `/api/auth/setup` endpoint is unauthenticated while the workspace has no users and creates the initial Admin account. Complete setup on a trusted network before exposing the service; public self-registration is disabled by default.
- Supabase Auth is the identity provider. The frontend uses the Supabase client to persist and refresh sessions; FastAPI validates bearer tokens through Supabase Auth and maps the Auth UUID to the local `users` profile. Never expose the Supabase service-role key to the browser.
- Use HTTPS, trusted CORS origins, secure host/container configuration, and dependency updates.
- Establish retention schedules and deletion procedures for candidate data and uploaded files.
- Verify backup restoration, including both database and upload storage.
- Screening is an AI-generated aid. Keep a human recruiter responsible for decisions, check for bias, and do not use the generated score as the sole hiring criterion.
- Resume text is untrusted input. Continue validating model output and treating instructions inside resumes as data rather than commands.
- External email delivery is not enabled in the current code. Draft persistence must not be represented as successful delivery.
