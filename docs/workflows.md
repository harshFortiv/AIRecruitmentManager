# Application Workflows

## 1. First-time setup and authentication

```mermaid
flowchart TD
  Open[Open application] --> Status[GET /api/auth/setup-status]
  Status --> Required{Setup required?}
  Required -- Yes --> Setup[Enter name, email, password]
  Setup --> Create[POST /api/auth/setup]
  Required -- No --> Login[Enter email and password]
  Login --> Verify[POST /api/auth/login]
  Create --> Token[Receive signed JWT]
  Verify --> Token
  Token --> Store[Frontend stores token in localStorage]
  Store --> Protected[Call protected endpoints with Bearer token]
```

The initial account is created only while no visible user account exists. Login and setup return a bearer token. Tokens expire after 12 hours.

## 2. Candidate intake from a resume

```mermaid
flowchart TD
  Start([Recruiter opens candidate intake]) --> Choose{Input method}
  Choose -->|Manual| Form[Enter candidate profile]
  Choose -->|Resume| Upload[Upload PDF or DOCX]
  Upload --> Limit[Backend reads upload with 10 MB read limit]
  Limit --> Extract[Extract text locally]
  Extract --> Parse[Extract candidate profile fields]
  Parse --> Review[Recruiter reviews/corrects fields]
  Form --> Save[Submit candidate data]
  Review --> Save
  Save --> Duplicate{Email already exists?}
  Duplicate -- Yes --> Error[Return conflict response]
  Duplicate -- No --> Persist[Save candidate and resume metadata/text]
  Persist --> Complete([Candidate profile available])
```

The API reads at most 10 MB plus one byte to detect an oversized upload. Supported extraction paths are PDF and DOCX; unsupported or invalid files are rejected by the parser. Candidate profile data can be corrected before it is saved through the user-facing flow.

## 3. Application and stage tracking

```mermaid
flowchart TD
  Candidate[Existing candidate] --> Job[Select existing job]
  Job --> Link[Create application]
  Link --> Unique[Check unique candidate/job pair]
  Unique -->|Already linked| Conflict[Reject duplicate application]
  Unique -->|New pair| Stage[Set initial application status]
  Stage --> History[Record status history event]
  History --> Notes[Recruiter adds notes and updates status]
  Notes --> History
  History --> Pipeline[Dashboard and application views reflect current records]
```

An application connects one candidate to one job. A database uniqueness constraint prevents duplicate candidate/job pairs. Status history is represented by a separate table.

## 4. AI-assisted screening

```mermaid
flowchart TD
  Start([Recruiter chooses an application]) --> HasResume{Resume text available?}
  HasResume -- No --> Upload[Upload and parse resume first]
  HasResume -- Yes --> Consent[Show consent request]
  Upload --> Consent
  Consent --> Agreed{Consent confirmed?}
  Agreed -- No --> Stop[Do not call Gemini; return consent error]
  Agreed -- Yes --> Request[Send resume text and job requirements]
  Request --> Model[Gemini evaluates evidence and job fit]
  Model --> Validate[Validate JSON and Pydantic schema]
  Validate --> Skills[Check skill names against job skill list]
  Skills --> Valid{Valid result?}
  Valid -- No --> Fail[Return error; do not persist screening]
  Valid -- Yes --> Save[Persist score, matches, gaps, explanation, recommendation]
  Save --> Show([Display screening result for recruiter review])
```

The score is an AI-generated aid, not an autonomous hiring decision. Recruiters must review source evidence and make hiring decisions. The application does not automatically reject or hire candidates based on the score.

## 5. Interview workflow

```mermaid
flowchart TD
  App[Application under review] --> Schedule[Create interview]
  Schedule --> Details[Set interviewer, date/time, status, meeting URL]
  Details --> Questions[Select question bank items or generate job questions]
  Questions --> Conduct[Conduct interview outside the application]
  Conduct --> Feedback[Record rating, comments, recommendation]
  Feedback --> Update[Recruiter updates application status]
  Update --> Dashboard[Dashboard/pipeline refresh]
```

Question generation uses the selected job's context and Gemini. Interview feedback is stored against the interview record.

## 6. Email draft workflow

```mermaid
flowchart TD
  Start([Recruiter opens email workspace]) --> Template{Use template?}
  Template -- Yes --> Select[Select saved template]
  Template -- No --> Compose[Write subject and body]
  Select --> Fill[Edit recipient, subject and body]
  Compose --> Save[Save draft]
  Fill --> Save
  Save --> Persist[Store draft in database]
  Persist --> Reopen[Edit or delete draft later]
  Reopen --> End([Draft remains unsent])
```

Email templates and drafts are internal records. No external mail provider or SMTP delivery is configured in the supplied source.

## 7. Ask AI / recruiter query workflow

```mermaid
flowchart TD
  Prompt[Recruiter enters a prompt] --> API[POST /api/ai/ask]
  API --> Intent[Classify supported query pattern]
  Intent --> DBQuery[Candidate/profile/pipeline lookup]
  DBQuery --> Found[Format answer from current database records]
  Intent --> AIQuery[Selected generation or general recruitment prompt]
  AIQuery --> Config{Gemini API key configured?}
  Config -- No --> Error[Return configuration error]
  Config -- Yes --> Gemini[Call Gemini and validate answer]
  Found --> Return[Return answer and provider label]
  Gemini --> Return
```

The assistant's database-backed query paths retrieve current records. Ordinary candidate profile and resume content is not automatically forwarded to Gemini by the Ask AI feature.
