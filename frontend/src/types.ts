export type Role = "ADMIN" | "MANAGER" | "SCHOOL_ADMIN";
export interface User {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
}
export interface School {
  id: number;
  name: string;
  city: string;
  state: string;
  contact_name: string;
  contact_email: string;
  contact_phone: string | null;
  stage: "ESTABLISHMENT" | "OPERATIONAL";
  status: "PROSPECT" | "QUALIFIED" | "ONBOARDING" | "ACTIVE";
}
export interface Member {
  id: number;
  school_id: number;
  user_id: number;
}
export type Assignee = Pick<User, "id" | "full_name" | "email" | "role">;
export interface Service {
  id: number;
  name: string;
  description: string;
  category: string;
  provider_responsibility: string;
  school_responsibility: string;
  exclusions: string;
  is_active: boolean;
}
export interface Package {
  id: number;
  name: string;
  description: string;
  annual_fee: string;
  pricing_basis: string;
  support_limits: string;
  exclusions: string;
  service_ids: number[];
  is_active: boolean;
}
export interface AgreementService {
  id: number;
  service_id: number;
  service_name: string;
  category: string;
  scope: string;
  provider_responsibility: string;
  school_responsibility: string;
  exclusions: string;
}
export interface Agreement {
  id: number;
  school_id: number;
  package_id: number;
  package_name: string;
  annual_fee: string;
  pricing_basis: string;
  support_limits: string;
  exclusions: string;
  start_date: string;
  end_date: string;
  renewal_date: string;
  status: "DRAFT" | "APPROVED";
  services: AgreementService[];
}
export interface Milestone {
  id: number;
  agreement_id: number;
  code: string;
  title: string;
  description: string;
  due_date: string;
  is_required: boolean;
  status: "PENDING" | "COMPLETED";
  completion_note: string | null;
  evidence_task_id?: number | null;
}
export type TaskStatus =
  "PENDING" | "IN_PROGRESS" | "UNDER_REVIEW" | "COMPLETED";
export interface Task {
  id: number;
  agreement_service_id: number;
  agreement_id: number;
  school_id: number;
  title: string;
  description: string;
  assigned_to: number;
  due_date: string;
  requires_evidence: boolean;
  status: TaskStatus;
  is_overdue: boolean;
}
export interface Evidence {
  id: number;
  task_id: number;
  uploaded_by: number;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  status: "PENDING" | "APPROVED" | "REJECTED";
  review_reason: string | null;
  created_at: string;
}
export interface ParentCase {
  id: number;
  school_id: number;
  title: string;
  description: string;
  priority: "LOW" | "MEDIUM" | "HIGH";
  status: "OPEN" | "ASSIGNED" | "IN_PROGRESS" | "RESOLVED" | "CLOSED";
  assigned_to: number | null;
  escalated: boolean;
  escalation_reason: string | null;
  resolution: string | null;
}
export interface Meeting {
  id: number;
  school_id: number;
  title: string;
  meeting_date: string;
  notes: string;
}
export interface PTAAction {
  id: number;
  meeting_id: number;
  title: string;
  assigned_to: number;
  due_date: string;
  completed: boolean;
}
export interface Alert {
  type: "COMPLIANCE" | "MILESTONE" | "PTA_ACTION" | "RENEWAL";
  id: number;
  school_id: number;
  school_name: string;
  title: string;
  due_date: string;
  days_remaining: number;
}
export interface Summary {
  as_of: string;
  alert_window_days: number;
  total_schools: number;
  schools_by_status: Record<string, number>;
  active_agreements: number;
  annual_contract_value: string;
  compliance_total: number;
  compliance_completed: number;
  compliance_completion_rate: number | null;
  overdue_compliance: number;
  upcoming_compliance: number;
  pending_evidence: number;
  open_parent_cases: number;
  escalated_parent_cases: number;
  pending_milestones: number;
  pending_pta_actions: number;
  upcoming_renewals: number;
  alerts: Alert[];
}
