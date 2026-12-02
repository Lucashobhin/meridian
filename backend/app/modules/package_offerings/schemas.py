from datetime import datetime
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from app.modules.catalog.schemas import PackageResponse, ServiceResponse

RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]


class OfferingFields(BaseModel):
    model_config = ConfigDict(extra='forbid')
    target_customers: RequiredText
    applicable_stages: Literal['ESTABLISHMENT', 'OPERATIONAL', 'BOTH']
    eligibility_criteria: RequiredText
    deliverables: RequiredText
    delivery_approach: RequiredText
    commercial_notes: OptionalText = ''


class OfferingWrite(OfferingFields):
    expected_version: Annotated[int, Field(strict=True, ge=0, le=2147483646)]


class OfferingResponse(OfferingFields):
    model_config = ConfigDict(from_attributes=True)
    id: int
    package_id: int
    updated_by: int
    version: int
    created_at: datetime
    updated_at: datetime


class OfferingView(BaseModel):
    package: PackageResponse
    services: list[ServiceResponse]
    offering: OfferingResponse | None
