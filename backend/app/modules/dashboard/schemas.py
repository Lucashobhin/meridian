from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel


class DeadlineAlert(BaseModel):
    type: Literal['COMPLIANCE', 'MILESTONE', 'PTA_ACTION', 'RENEWAL']
    id: int
    school_id: int
    school_name: str
    title: str
    due_date: date
    days_remaining: int


class DashboardSummary(BaseModel):
    as_of: date
    alert_window_days: int
    total_schools: int
    schools_by_status: dict[str, int]
    active_agreements: int
    annual_contract_value: Decimal
    compliance_total: int
    compliance_completed: int
    compliance_completion_rate: float | None
    overdue_compliance: int
    upcoming_compliance: int
    pending_evidence: int
    open_parent_cases: int
    escalated_parent_cases: int
    pending_milestones: int
    pending_pta_actions: int
    upcoming_renewals: int
    alerts: list[DeadlineAlert]
