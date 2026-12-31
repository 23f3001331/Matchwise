"""Pydantic request/response models: this is the API contract (and the OpenAPI docs)."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

# Strip whitespace first, then enforce length, so "      " is rejected as empty.
DocText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=50, max_length=20_000)]
Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")  # unknown fields -> 422, catches client typos


class MatchRequest(StrictModel):
    resume_text: DocText
    jd_text: DocText


class MatchResponse(BaseModel):
    embedding_score: float = Field(ge=0, le=1)
    tfidf_score: float = Field(ge=0, le=1)
    matched_skills: list[str]
    missing_skills: list[str]
    predicted_category: str | None = None


class SkillGapRequest(MatchRequest):
    pass


class SkillGapResponse(BaseModel):
    resume_skills: list[str]
    jd_skills: list[str]
    matched_skills: list[str]
    missing_skills: list[str]
    coverage: float | None = Field(
        default=None, ge=0, le=1, description="matched / required skills; null if the JD lists none"
    )


class AskRequest(StrictModel):
    question: Question
    resume_text: DocText | None = None
    jd_text: DocText | None = None
    top_k: int = Field(default=5, ge=1, le=10, description="similar postings to retrieve")


class Source(BaseModel):
    id: str
    title: str
    category: str
    similarity: float


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]
    llm_source: str = Field(description='"own" = answered with the user\'s key, "server" = the server\'s key')


class HealthResponse(BaseModel):
    status: str
    indexed_jobs: int
    llm_configured: bool


# ---------- users, resumes, history ----------
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


class RegisterRequest(StrictModel):
    email: EmailStr
    password: Password


class LoginRequest(StrictModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 (OAuth2 type label, not a secret)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    created_at: datetime


class ResumeCreate(StrictModel):
    text: DocText
    label: Label = "v1"


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label: str
    predicted_category: str | None
    created_at: datetime


class AnalysisCreate(StrictModel):
    resume_id: int = Field(gt=0)
    jd_text: DocText
    jd_title: Title = ""


class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    resume_id: int
    jd_title: str
    embedding_score: float
    tfidf_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    created_at: datetime


# ---------- bring-your-own AI key ----------
ModelName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120, pattern=r"^[A-Za-z0-9._:/@+-]+$"),
]
ApiKeyText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=8, max_length=400, pattern=r"^\S+$")
]


class LLMSettingsIn(StrictModel):
    provider: Literal["groq", "huggingface", "openrouter", "custom"]
    model: ModelName
    api_key: ApiKeyText | None = Field(
        default=None, description="omit to keep the saved key and change other fields"
    )
    reasoning_effort: Literal["low", "medium", "high"] | None = None
    base_url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = (
        None  # custom only
    )


class LLMSettingsOut(BaseModel):
    configured: bool
    provider: str | None = None
    model: str | None = None
    reasoning_effort: str | None = None
    base_url: str | None = None
    key_hint: str | None = None
    updated_at: datetime | None = None
    byok_enabled: bool  # false when the server has no SECRETS_KEY
    server_fallback: bool  # true when users without a key can use the server's key


class ProviderOut(BaseModel):
    id: str
    label: str
    default_model: str
    default_effort: str | None
    key_url: str


class ProvidersOut(BaseModel):
    providers: list[ProviderOut]
    allow_custom: bool


class LLMTestOut(BaseModel):
    ok: bool
    reply: str


class UsageOut(BaseModel):
    uses_own_key: bool
    asks_used_today: int
    asks_limit_today: int | None  # None = unlimited
    resets_at: datetime
