import re
from pathlib import Path
from typing import Any

import pymupdf
from docx import Document
from fastapi import HTTPException

def extract_resume(filename: str, contents: bytes) -> str:
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(413, "Resume must be 10 MB or smaller")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf" and not contents.startswith(b"%PDF"):
        raise HTTPException(422, "The uploaded file is not a valid PDF")
    if suffix == ".docx" and not contents.startswith(b"PK"):
        raise HTTPException(422, "The uploaded file is not a valid DOCX document")
    try:
        if suffix == ".pdf":
            with pymupdf.open(stream=contents, filetype="pdf") as doc:
                text = "\n".join(page.get_text() for page in doc)
        elif suffix == ".docx":
            import io
            docx = Document(io.BytesIO(contents))
            text = "\n".join(p.text for p in docx.paragraphs)
        else:
            raise HTTPException(415, "Only PDF and DOCX resumes are supported")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422, "Unable to read this resume file") from exc
    return text[:200_000]


SKILL_CATALOG = [
    "Python", "Java", "JavaScript", "TypeScript", "React", "Angular", "Vue", "Node.js",
    "FastAPI", "Django", "SQL", "PostgreSQL", "AWS", "Azure", "Docker", "Kubernetes",
    "Figma", "Design Systems", "Research", "Prototyping", "HR", "Employee Relations",
    "People Analytics", "Product Management", "Agile", "Project Management", "Excel",
]

def extract_resume_profile(resume_text: str) -> dict[str, Any]:
    emails = re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", resume_text)
    phones = re.findall(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)", resume_text)
    detected_skills = [
        skill for skill in SKILL_CATALOG
        if re.search(rf"(?<![A-Za-z0-9+#]){re.escape(skill)}(?![A-Za-z0-9+#])", resume_text, re.IGNORECASE)
    ]
    years = re.search(r"(\d+(?:\.\d+)?)\+?\s+years?(?:\s+of)?\s+experience", resume_text, re.IGNORECASE)
    education_match = re.search(
        r"(?:education|academic background)\s*:?\s*(.*?)(?=\n\s*(?:experience|employment|skills|projects|certifications)\b|$)",
        resume_text,
        re.IGNORECASE | re.DOTALL,
    )
    experience_match = re.search(
        r"(?:work experience|professional experience|employment history)\s*:?\s*(.*?)(?=\n\s*(?:education|skills|projects|certifications)\b|$)",
        resume_text,
        re.IGNORECASE | re.DOTALL,
    )
    name = ""
    for line in resume_text.splitlines()[:8]:
        candidate_line = line.strip()
        if (
            2 <= len(candidate_line.split()) <= 4
            and len(candidate_line) <= 100
            and not re.search(r"[@\d:/\\]|resume|curriculum|linkedin|portfolio", candidate_line, re.IGNORECASE)
            and re.fullmatch(r"[A-Za-z][A-Za-z .'-]+", candidate_line)
        ):
            name = candidate_line
            break
    return {
        "name": name,
        "email": emails[0] if emails else "",
        "phone": phones[0].strip() if phones else "",
        "skills": detected_skills,
        "experience": float(years.group(1)) if years else 0,
        "education": education_match.group(1).strip()[:4000] if education_match else "",
        "experience_summary": experience_match.group(1).strip()[:6000] if experience_match else "",
    }
