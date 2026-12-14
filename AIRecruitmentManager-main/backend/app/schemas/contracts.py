import re
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

class LoginInput(BaseModel):
    email: EmailStr
    password: str


class SetupInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class UserCreateInput(SetupInput):
    role: Literal["Admin", "Recruiter", "Viewer"] = "Recruiter"


class UserRoleInput(BaseModel):
    role: Literal["Admin", "Recruiter", "Viewer"]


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
    department: str = Field(default="Engineering", max_length=120)
    location: str = Field(default="Remote", max_length=120)
    type: Literal["Full-time", "Part-time", "Contract", "Internship"] = "Full-time"
    description: str = ""
    skills: list[str] = Field(default_factory=list)
    qualifications: str = ""
    experience_min: float = Field(default=0, ge=0, allow_inf_nan=False)
    vacancies: int = Field(default=1, ge=1)
    status: Literal["Open", "On hold", "Closed"] = "Open"

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Job title is required.")
        return value


class JobPatchInput(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    department: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=120)
    type: Literal["Full-time", "Part-time", "Contract", "Internship"] | None = None
    description: str | None = None
    skills: list[str] | None = None
    qualifications: str | None = None
    experience_min: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    vacancies: int | None = Field(default=None, ge=1)
    status: Literal["Open", "On hold", "Closed"] | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Job title is required.")
        return value


class ApplicationInput(BaseModel):
    candidate_id: int
    job_id: int
    status: Literal["New", "Review", "Screening", "Shortlisted", "Interview", "Offer", "Hired", "Rejected"] = "New"
    notes: str = ""


class ApplicationPatchInput(BaseModel):
    status: Literal["New", "Review", "Screening", "Shortlisted", "Interview", "Offer", "Hired", "Rejected"] | None = None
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


class ScreeningMatchOutput(BaseModel):
    id: int
    application_id: int
    candidate_id: int
    job_id: int
    candidate: str
    candidate_title: str
    job: str
    application_status: str
    score: int = Field(ge=0, le=100)
    matched_skills: list[str]
    missing_skills: list[str]
    experience_summary: str
    education_summary: str
    resume_summary: str
    explanation: str
    score_breakdown: dict[str, Any]
    recommendation: str
    created_at: datetime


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
