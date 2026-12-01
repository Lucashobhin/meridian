from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.modules.catalog.schemas import Description
from app.modules.agreements.models import AgreementStatus


class AgreementCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    school_id: int = Field(gt=0)
    package_id: int = Field(gt=0)
    start_date: date
    end_date: date
    renewal_date: date | None = None
    annual_fee: Decimal | None = Field(None, ge=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    support_limits: Description | None = None
    exclusions: Description | None = None

    @model_validator(mode='after')
    def dates(self):
        if self.end_date <= self.start_date:
            raise ValueError('INVALID_AGREEMENT_DATES')
        if self.renewal_date is not None and not self.start_date <= self.renewal_date <= self.end_date:
            raise ValueError('INVALID_RENEWAL_DATE')
        return self


class AgreementServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    service_id: int
    service_name: str
    category: str
    scope: str
    provider_responsibility: str
    school_responsibility: str
    exclusions: str


class AgreementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    school_id: int
    package_id: int
    package_name: str
    annual_fee: Decimal
    pricing_basis: str
    support_limits: str
    exclusions: str
    start_date: date
    end_date: date
    renewal_date: date
    status: AgreementStatus
    created_by: int
    approved_by: int | None
    approved_at: datetime | None
    created_at: datetime
    services: list[AgreementServiceResponse] = Field(default_factory=list)
