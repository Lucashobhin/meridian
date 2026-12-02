from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints


class InvitationCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: EmailStr = Field(max_length=255)


class InvitationAccept(BaseModel):
    model_config = ConfigDict(extra='forbid')
    token: SecretStr = Field(min_length=43, max_length=43)
    password: SecretStr = Field(min_length=12, max_length=128)


class InvitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    school_id: int
    full_name: str
    email: str
    status: str
    created_by: int
    created_at: datetime
    expires_at: datetime
    accepted_user_id: int | None
    closed_at: datetime | None


class InvitationCreated(BaseModel):
    invitation: InvitationResponse
    token: str
