import base64
import binascii
from datetime import date, datetime
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from app.modules.catalog.schemas import Description
from app.modules.compliance.models import TaskStatus, EvidenceStatus

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    agreement_service_id: int = Field(gt=0)
    title: Title
    description: Description
    assigned_to: int = Field(gt=0)
    due_date: date
    requires_evidence: bool = True


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['IN_PROGRESS', 'COMPLETED']


class TaskResponse(TaskCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: TaskStatus
    completed_at: datetime | None
    created_at: datetime
    is_overdue: bool = False
    school_id: int
    agreement_id: int


class EvidenceCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    original_filename: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r'^[^/\\\x00-\x1f\x7f]+$')]
    content_type: Literal['application/pdf', 'image/png', 'image/jpeg', 'text/plain']
    content_base64: str = Field(min_length=4, max_length=2796204)

    def decoded(self):
        try:
            raw = base64.b64decode(self.content_base64, validate=True)
        except (ValueError, binascii.Error):
            raise ValueError('INVALID_EVIDENCE_BASE64') from None
        if not 0 < len(raw) <= 2097152:
            raise ValueError('INVALID_EVIDENCE_SIZE')
        return raw

    @model_validator(mode='after')
    def validate_content(self):
        self.decoded()
        return self


class EvidenceReview(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['APPROVED', 'REJECTED']
    review_reason: Description | None = None

    @model_validator(mode='after')
    def reason(self):
        if self.status == 'REJECTED' and not self.review_reason:
            raise ValueError('REJECTION_REASON_REQUIRED')
        return self


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    task_id: int
    uploaded_by: int
    original_filename: str
    content_type: str
    size_bytes: int
    status: EvidenceStatus
    reviewed_by: int | None
    review_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime
