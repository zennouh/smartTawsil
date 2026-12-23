from pydantic import BaseModel, Field, field_validator


class QuestionChatbot(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    numero_suivi: str | None = Field(default=None, max_length=100)

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("numero_suivi", mode="before")
    @classmethod
    def strip_numero_suivi(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value


class ReponseChatbot(BaseModel):
    reponse: str
