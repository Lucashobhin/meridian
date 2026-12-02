from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.modules.service_requests.models import RequestPriority, RequestStatus

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class RequestCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    agreement_service_id: int = Field(gt=0)
    title: Title
    description: Description
    priority: RequestPriority = RequestPriority.MEDIUM


class RequestAssign(BaseModel):
    model_config = ConfigDict(extra='forbid')
    assigned_to: int = Field(gt=0)
    due_date: date


class RequestTransition(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['IN_PROGRESS', 'RESOLVED', 'CLOSED']
    resolution: Description | None = None

    @model_validator(mode='after')
    def validate_resolution(self):
        if self.status == 'RESOLVED' and not self.resolution:
            raise ValueError('RESOLUTION_REQUIRED')
        if self.status != 'RESOLVED' and self.resolution is not None:
            raise ValueError('RESOLUTION_ONLY_ON_RESOLVE')
        return self


class RequestResponse(RequestCreate):
    id: int
    school_id: int
    agreement_id: int
    service_name: str
    status: RequestStatus
    created_by: int
    assigned_to: int | None
    due_date: date | None
    resolution: str | None
    created_at: datetime
    closed_at: datetime | None
    is_overdue: bool
