# Security and Privacy Notes

This document describes security-related behaviour visible in the supplied source code and identifies operational controls that should be considered before production deployment.

## Implemented controls

1. **Password hashing:** Passwords are hashed using PBKDF2-HMAC-SHA256 with a random 16-byte salt and 310,000 iterations. Verification uses a constant-time comparison.
2. **JWT authentication:** Successful setup/login issues a signed HS256 token with a 12-hour expiry.
3. **Protected routes:** Candidate, job, application, screening, question, interview, email, dashboard, and AI resource routers use the current-user dependency.
4. **CORS configuration:** Allowed origins are controlled through `CORS_ORIGINS`.
5. **Resume size handling:** Resume endpoints read up to 10 MB plus one byte to detect an over-limit file.
6. **AI consent gate:** Screening requires `consent_to_gemini` to be true before sending resume text to Gemini.
7. **AI response validation:** Screening output is validated against the expected schema; matched/missing skill names are checked against the job's declared skills before persistence.
8. **Demo separation:** Demo records are flagged and hidden from normal-mode queries.

## Sensitive data handled

Candidate profiles, contact details, employment history, resume text, uploaded resumes, supporting documents, interview feedback, and recruiter notes can contain personal or confidential information. Access to the database, uploads, logs, backups, and container volumes should be restricted.

## Important limitations and recommended hardening

- The frontend stores the bearer token in `localStorage`. Assess XSS risk and consider a secure, HttpOnly cookie-based design if the application is exposed beyond a trusted internal network.
- The current code has a user identity and role field, but the supplied snapshot should not be assumed to provide a complete role-based permission matrix. Define and enforce permissions for each action before multi-recruiter production use.
- Use a strong externally managed `JWT_SECRET`; do not deploy the development fallback.
- Use HTTPS, trusted CORS origins, secure host/container configuration, and dependency updates.
- Establish retention schedules and deletion procedures for candidate data and uploaded files.
- Verify backup restoration, including both database and upload storage.
- Screening is an AI-generated aid. Keep a human recruiter responsible for decisions, check for bias, and do not use the generated score as the sole hiring criterion.
- Resume text is untrusted input. Continue validating model output and treating instructions inside resumes as data rather than commands.
- External email delivery is not enabled in the current code. Draft persistence must not be represented as successful delivery.
