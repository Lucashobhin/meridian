from datetime import date, datetime
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from app.modules.schools.schemas import SchoolResponse

Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]
Version = Annotated[int, Field(strict=True, ge=0, le=2147483646)]


class DiscoveryFields(BaseModel):
    model_config = ConfigDict(extra='forbid')
    lead_source: Text = ""
    initial_requirements: Text = ""
    promoter_objectives: Text = ""
    affiliation: Text = ""
    infrastructure_readiness: Text = ""
    funding_readiness: Text = ""
    decision_authority: Text = ""
    needs: Text = ""
    constraints: Text = ""
    scope_fit: Text = ""
    capacity_assessment: Text = ""
    expectations: Text = ""


class DiscoveryWrite(DiscoveryFields):
    expected_version: Version


class DecisionWrite(BaseModel):
    model_config = ConfigDict(extra='forbid')
    expected_version: Version
    decision: Literal['PENDING', 'NURTURE', 'DECLINED', 'QUALIFIED']
    reason: Text
    follow_up_date: date | None = None

    @model_validator(mode='after')
    def valid_decision(self):
        if not self.reason:
            raise ValueError('Decision reason required')
        if self.decision == 'NURTURE' and self.follow_up_date is None:
            raise ValueError('Follow-up date required for nurture')
        if self.decision != 'NURTURE' and self.follow_up_date is not None:
            raise ValueError('Follow-up date applies only to nurture')
        return self


class DiscoveryResponse(DiscoveryFields):
    model_config = ConfigDict(from_attributes=True)
    id: int
    school_id: int
    decision: Literal['PENDING', 'NURTURE', 'DECLINED', 'QUALIFIED']
    decision_reason: str
    follow_up_date: date | None
    owner_id: int
    updated_by: int
    version: int
    created_at: datetime
    updated_at: datetime


class DiscoveryView(BaseModel):
    school: SchoolResponse
    discovery: DiscoveryResponse | None
