from datetime import date, datetime
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ID = Annotated[int, Field(gt=0, le=2147483647)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Phase = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
OptionalNote = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]

class PlanFields(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: Title
    phase: Phase
    guidance: Note
    owner_id: ID
    coordinator_id: ID
    due_date: date
    is_required: bool = True
    requires_evidence: bool = False
    evidence_requirement: OptionalNote = ''
    evidence_task_id: ID | None = None

    @model_validator(mode='after')
    def evidence_fields(self):
        if self.requires_evidence and not self.evidence_requirement:
            raise ValueError('EVIDENCE_REQUIREMENT_REQUIRED')
        if not self.requires_evidence and self.evidence_task_id is not None:
            raise ValueError('EVIDENCE_TASK_REQUIRES_EVIDENCE')
        return self

class CreateMilestone(PlanFields):
    agreement_service_id: ID
    dependencies: list[ID] = Field(default_factory=list, max_length=50)

    @model_validator(mode='after')
    def distinct_dependencies(self):
        if len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError('DUPLICATE_DEPENDENCIES')
        return self

class EditMilestone(PlanFields):
    expected_version: ID

class Transition(BaseModel):
    model_config = ConfigDict(extra='forbid')
    expected_version: ID
    status: Literal['IN_PROGRESS','BLOCKED','COMPLETED']
    note: Note

class MilestoneResponse(PlanFields):
    id: int
    agreement_service_id: int
    dependencies: list[int]
    status: str
    blocker: str
    progress_note: str
    version: int
    created_by: int
    created_at: datetime
    completed_at: datetime | None
    completed_by: int | None
    evidence_ready: bool

class Member(BaseModel):
    id: int
    full_name: str
    role: str

class Contract(BaseModel):
    id: int
    agreement_id: int
    service_name: str
    start_date: date
    end_date: date
    writable: bool

class Roadmap(BaseModel):
    contracts: list[Contract]
    milestones: list[MilestoneResponse]
    members: list[Member]
    required_count: int
    completed_required: int
    blocked_count: int
    readiness: Literal['NOT_PLANNED','NOT_READY','CHECKPOINTS_COMPLETE']
