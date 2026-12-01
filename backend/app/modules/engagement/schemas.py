from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.modules.catalog.schemas import Description
from app.modules.compliance.schemas import Title
from app.modules.engagement.models import CaseStatus, Priority


class CaseCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    school_id: int = Field(gt=0)
    title: Title
    description: Description
    priority: Priority = Priority.MEDIUM


class CaseAssign(BaseModel):
    model_config = ConfigDict(extra='forbid')
    assigned_to: int = Field(gt=0)


class CaseTransition(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['IN_PROGRESS', 'RESOLVED', 'CLOSED']
    resolution: Description | None = None

    @model_validator(mode='after')
    def resolution_required(self):
        if self.status == 'RESOLVED' and not self.resolution:
            raise ValueError('RESOLUTION_REQUIRED')
        if self.status != 'RESOLVED' and self.resolution:
            raise ValueError('RESOLUTION_ONLY_ON_RESOLVE')
        return self


class CaseEscalate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    reason: Description


class CaseResponse(CaseCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: CaseStatus
    created_by: int
    assigned_to: int | None
    escalated: bool
    escalation_reason: str | None
    resolution: str | None
    created_at: datetime
    closed_at: datetime | None


class MeetingCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    school_id: int = Field(gt=0)
    title: Title
    meeting_date: date
    notes: Description


class MeetingResponse(MeetingCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_by: int
    created_at: datetime


class ActionCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: Title
    assigned_to: int = Field(gt=0)
    due_date: date


class ActionResponse(ActionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    meeting_id: int
    completed: bool
    completed_at: datetime | None
