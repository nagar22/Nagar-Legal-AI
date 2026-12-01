from pydantic import BaseModel, Field, field_validator
from app.config.settings import MAX_QUESTION_CHARS


class AskRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=MAX_QUESTION_CHARS,
    )
    session_id: str | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty.")

        return value


class AskResponse(BaseModel):
    answer: str
    sources: list[str] = Field(default_factory=list)
    citations: list[dict] = Field(default_factory=list)
    citations_valid: bool = True
    usage: dict = Field(default_factory=dict)
    latency_ms: int
    finish_reason: str
    session_id: str | None = None
