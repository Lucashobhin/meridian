from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class ServiceCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Name
    description: Description
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    provider_responsibility: Description
    school_responsibility: Description
    exclusions: Description = 'Subject to agreed scope; no statutory approval guarantee.'


class ServiceResponse(ServiceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool


class PackageCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Name
    description: Description
    annual_fee: Decimal = Field(ge=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    pricing_basis: Name = 'Annual (INR)'
    support_limits: Description = 'As agreed in the school-specific agreement.'
    exclusions: Description = 'Services outside the agreed scope.'
    service_ids: list[Annotated[int, Field(gt=0)]] = Field(min_length=1, max_length=100)

    @field_validator('service_ids')
    @classmethod
    def distinct_services(cls, value):
        if len(set(value)) != len(value):
            raise ValueError('DUPLICATE_SERVICE_IDS')
        return value


class PackageResponse(PackageCreate):
    id: int
    is_active: bool
