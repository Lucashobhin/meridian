from datetime import date, datetime
from pydantic import BaseModel, ConfigDict
from app.modules.catalog.schemas import Description
from app.modules.onboarding.models import MilestoneStatus


class MilestoneComplete(BaseModel):
    model_config = ConfigDict(extra='forbid')
    completion_note: Description


class MilestoneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    agreement_id: int
    code: str
    title: str
    description: str
    due_date: date
    is_required: bool
    status: MilestoneStatus
    completed_at: datetime | None
    completed_by: int | None
    completion_note: str | None
