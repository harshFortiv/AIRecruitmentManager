import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

class LoginInput(BaseModel):
    email: EmailStr
    password: str


class SetupInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class AIInput(BaseModel):
    prompt: str
    context: str = ""
    task: str = "general"


class CandidateInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    email: str = ""
    phone: str = ""
    location: str = ""
    title: str = ""
    experience: float = Field(default=0, ge=0)
    skills: list[str] = Field(default_factory=list)
    education: str = ""
    experience_summary: str = ""

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Candidate name is required.")
        return value

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        value = value.strip()
        if value and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid candidate email address.")
        return value


class CandidatePatchInput(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    email: str | None = ""
    phone: str | None = ""
    location: str | None = ""
    title: str | None = ""
    experience: float | None = Field(default=None, ge=0)
    skills: list[str] | None = None
    education: str | None = ""
    experience_summary: str | None = ""

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if value and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
                raise ValueError("Enter a valid candidate email address.")
        return value


class JobInput(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    department: str = "Engineering"
    location: str = "Remote"
    type: Literal["Full-time", "Part-time", "Contract", "Internship"] = "Full-time"
    description: str = ""
    skills: list[str] = Field(default_factory=list)
    qualifications: str = ""
    experience_min: float = Field(default=0, ge=0)
    status: Literal["Open", "On hold", "Closed"] = "Open"


class JobPatchInput(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    department: str | None = None
    location: str | None = None
    type: Literal["Full-time", "Part-time", "Contract", "Internship"] | None = None
    description: str | None = None
    skills: list[str] | None = None
    qualifications: str | None = None
    experience_min: float | None = Field(default=None, ge=0)
    status: Literal["Open", "On hold", "Closed"] | None = None


class ApplicationInput(BaseModel):
    candidate_id: int
    job_id: int
    status: Literal["New", "Review", "Screening", "Shortlisted", "Interview", "Offer", "Rejected"] = "New"
    notes: str = ""


class ApplicationPatchInput(BaseModel):
    status: Literal["New", "Review", "Screening", "Shortlisted", "Interview", "Offer", "Rejected"] | None = None
    notes: str | None = None


class QuestionInput(BaseModel):
    text: str = Field(min_length=1)
    category: Literal["Technical", "Behavioral", "HR"] = "Technical"
    role: str = "Any role"
    difficulty: Literal["Easy", "Medium", "Hard"] = "Medium"
    expected_answer: str = ""
    evaluation_criteria: str = ""


class QuestionBatchInput(BaseModel):
    questions: list[QuestionInput] = Field(min_length=1, max_length=10)


class InterviewInput(BaseModel):
    application_id: int
    interviewer: str
    scheduled_at: datetime
    meeting_url: str = ""
    notes: str = ""
    status: Literal["Scheduled", "Completed", "Cancelled"] = "Scheduled"


class InterviewPatchInput(BaseModel):
    interviewer: str | None = None
    meeting_url: str | None = None
    notes: str | None = None
    status: Literal["Scheduled", "Completed", "Cancelled"] | None = None


class FeedbackInput(BaseModel):
    rating: int = Field(ge=1, le=5)
    comments: str = ""
    recommendation: str = "Maybe"


class EmailTemplateInput(BaseModel):
    name: str
    subject: str
    body: str
    category: str = "General"


class EmailDraftInput(BaseModel):
    recipient: str
    subject: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1)
    template_id: int | None = None


class EmailDraftGenerationInput(BaseModel):
    purpose: str = Field(min_length=3, max_length=1000)
    job_id: int | None = None


class ScreeningRequest(BaseModel):
    consent_to_gemini: bool = False


class ScreeningResultInput(BaseModel):
    score: int = Field(ge=0, le=100)
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: str
    experience_summary: str
    recommendation: str


class AIQuestion(BaseModel):
    text: str
    expected_answer: str = ""
    evaluation_criteria: str = ""


class AIQuestionResponse(BaseModel):
    questions: list[AIQuestion]


class QuestionGenerationInput(BaseModel):
    category: Literal["Technical", "Behavioral", "HR"] = "Technical"
    difficulty: Literal["Easy", "Medium", "Hard"] = "Medium"
    count: int = Field(default=5, ge=1, le=10)
