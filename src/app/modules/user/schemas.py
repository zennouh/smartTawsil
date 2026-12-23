from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.security import MAX_PASSWORD_BYTES

from .enum import SignupType, UserRole


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    role: UserRole
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class SignupRequest(BaseModel):
    """Details shared by all self-service account types.

    ``adress`` matches the existing client and recipient DB columns and schemas.
    """

    type: SignupType
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    name: str = Field(min_length=2, max_length=200)
    last_name: str = Field(min_length=2, max_length=200)
    telephone: str = Field(min_length=9, max_length=200)
    adress: str | None = Field(default=None, min_length=1, max_length=200)
    vehicule: str | None = Field(default=None, min_length=1, max_length=200)
    zone_id: UUID | None = None

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise ValueError(f"password cannot exceed {MAX_PASSWORD_BYTES} bytes")
        return value

    @model_validator(mode="after")
    def validate_type_details(self) -> "SignupRequest":
        if self.type in {SignupType.CLIENT, SignupType.RECIPIENT} and not self.adress:
            raise ValueError("adress is required for client and recipient signup")
        if self.type is SignupType.DELIVERY:
            if not self.vehicule:
                raise ValueError("vehicule is required for delivery signup")
            if not self.zone_id:
                raise ValueError("zone_id is required for delivery signup")
        return self
