import os
import re
from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..ai.gemini_client import gemini_json
from ..ai.prompts import general_recruitment_prompt, interview_invitation_prompt, job_interview_questions_prompt
from ..models.entities import Application, Candidate, Interview, Job
from ..schemas.contracts import AIInput, AIQuestionResponse
from ..utils.datetime import utcnow
from ..utils.helpers import parse_text, visible_records

def answer_recruitment_query(payload: AIInput, db: Session):
    prompt = payload.prompt.strip()
    lowered = prompt.lower()
    candidates = visible_records(db, Candidate).order_by(Candidate.name).all()
    jobs = visible_records(db, Job).order_by(Job.title).all()
    job = next((item for item in jobs if item.title.lower() in lowered), None)
    if "awaiting interview" in lowered or "waiting for interview" in lowered:
        applications = visible_records(db, Application).filter(Application.status.in_(["Shortlisted", "Interview"])).all()
        awaiting = [
            item for item in applications
            if not any(interview.status == "Scheduled" and interview.scheduled_at >= utcnow() for interview in item.interviews)
        ]
        if not awaiting:
            answer = "No candidates are currently awaiting an interview."
        else:
            answer = "Candidates awaiting an interview:\n" + "\n".join(
                f"- {item.candidate.name} — {item.job.title} ({item.status})" for item in awaiting
            )
        return {"answer": answer, "provider": "database"}

    if "pipeline" in lowered or "hiring statistic" in lowered:
        counts = {
            status: visible_records(db, Application).filter(Application.status == status).count()
            for status in ["New", "Review", "Screening", "Shortlisted", "Interview", "Offer", "Hired", "Rejected"]
        }
        answer = (
            f"Current hiring pipeline: {visible_records(db, Candidate).count()} candidates, "
            f"{visible_records(db, Job).filter(Job.status == 'Open').count()} open jobs, "
            f"{visible_records(db, Application).count()} applications, and {visible_records(db, Interview).filter(Interview.status == 'Scheduled', Interview.scheduled_at >= utcnow()).count()} upcoming interviews. "
            + "; ".join(f"{status}: {count}" for status, count in counts.items())
        )
        return {"answer": answer, "provider": "database"}

    if "compare" in lowered or "shortlist" in lowered:
        if job:
            applications = visible_records(db, Application).filter(Application.job_id == job.id).all()
            if "shortlist" in lowered:
                applications = [
                    item for item in applications
                    if item.status in {"Shortlisted", "Interview", "Offer"}
                ]
            compared = [item.candidate for item in applications]
            screenings = {item.candidate_id: item.screenings[-1] for item in applications if item.screenings}
        else:
            compared = candidates
            screenings = {}
        if not compared:
            answer = f"No candidates have applied to {job.title} yet." if job else "There are no candidate records to compare."
        else:
            rows = []
            for candidate in compared:
                experience = f"{candidate.experience:g} years" if candidate.experience > 0 else "experience not recorded"
                details = f"{candidate.name} — {candidate.title or 'role not provided'}, {experience}; skills: {', '.join(parse_text(candidate.skills)) or 'not recorded'}"
                if candidate.education:
                    details += f"; education: {candidate.education}"
                screening = screenings.get(candidate.id)
                if screening:
                    details += f"; latest saved screening: {screening.score}% ({screening.recommendation})"
                rows.append(f"- {details}")
            answer = f"Candidate records for {job.title if job else 'comparison'} (verified profile fields only):\n" + "\n".join(rows)
        return {"answer": answer, "provider": "database"}

    if "summar" in lowered or "profile" in lowered or "tell me about" in lowered:
        candidate = next((item for item in candidates if item.name.lower() in lowered or (item.email and item.email.lower() in lowered)), None)
        if not candidate:
            raise HTTPException(404, "Mention a candidate's full name or email to retrieve their profile.")
        applications = [
            f"{item.job.title} — {item.status}"
            for item in candidate.applications
        ]
        experience = f"{candidate.experience:g} years of experience" if candidate.experience > 0 else "experience not recorded"
        answer = (
            f"{candidate.name}: {candidate.title or 'role not provided'}, {experience}. "
            f"Skills: {', '.join(parse_text(candidate.skills)) or 'not recorded'}. "
            f"Education: {candidate.education or 'not recorded'}. "
            f"Experience notes: {candidate.experience_summary or 'not recorded'}. "
            f"Applications: {', '.join(applications) or 'none'}."
        )
        return {"answer": answer, "provider": "database"}

    if "find" in lowered or "search" in lowered:
        ignored = {"find", "search", "candidate", "candidates", "with", "and", "or", "the", "who", "have", "has", "experience", "experienced", "years", "year", "in", "for", "of", "a", "an"}
        terms = [word for word in re.findall(r"[a-z0-9+#.]+", lowered) if word not in ignored]
        matched = [
            candidate for candidate in candidates
            if terms and all(
                term in f"{candidate.name} {candidate.title} {' '.join(parse_text(candidate.skills))} {candidate.resume_text}".lower()
                for term in terms
            )
        ]
        answer = "Matching candidates:\n" + "\n".join(
            f"- {candidate.name} — {candidate.title or 'role not provided'}; {', '.join(parse_text(candidate.skills)) or 'skills not recorded'}"
            for candidate in matched
        ) if matched else "No candidate records match all of those search terms."
        return {"answer": answer, "provider": "database"}

    if "question" in lowered and job:
        try:
            result = AIQuestionResponse.model_validate(gemini_json(job_interview_questions_prompt(job)))
        except Exception as exc:
            if isinstance(exc, HTTPException):
                raise
            raise HTTPException(502, "AI question generation returned an invalid response.") from exc
        answer = "\n".join(f"{index}. {item.text}" for index, item in enumerate(result.questions, 1))
        return {"answer": answer, "provider": "gemini"}

    if "draft" in lowered and "interview" in lowered:
        candidate = next((item for item in candidates if item.name.lower() in lowered), None)
        if not candidate or not job:
            raise HTTPException(422, "Specify a candidate's full name and an existing job title for this interview draft.")
        draft = gemini_json(interview_invitation_prompt())
        subject, body = draft.get("subject"), draft.get("body")
        if not isinstance(subject, str) or not isinstance(body, str):
            raise HTTPException(502, "AI email drafting returned an invalid response.")
        answer = f"Subject: {subject}\n\n{body}".replace("{{candidate_name}}", candidate.name).replace("{{job_title}}", job.title)
        return {"answer": answer, "provider": "gemini"}

    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(503, "Ask AI is not configured. Set GEMINI_API_KEY for general recruitment questions.")
    result = gemini_json(general_recruitment_prompt(payload.prompt))
    answer = result.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        raise HTTPException(502, "AI returned an invalid response.")
    return {"answer": answer, "provider": "gemini"}
