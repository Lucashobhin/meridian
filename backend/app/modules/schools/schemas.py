from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.modules.auth.models import Role
from app.modules.schools.models import SchoolStage, SchoolStatus

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class SchoolCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    city: ShortText
    state: ShortText
    contact_name: ShortText
    contact_email: EmailStr = Field(max_length=255)
    contact_phone: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)] | None = None
    stage: SchoolStage


class SchoolResponse(SchoolCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: SchoolStatus
    created_at: datetime
    updated_at: datetime


class MembershipCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    user_id: int = Field(gt=0)


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    school_id: int
    user_id: int
    created_at: datetime


class AssigneeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    role: Role
