--
-- PostgreSQL database dump
--

\restrict oVHYQyO7IulwlSzDLDzdGKhXczHr3FxRH9UoCnPBq3zRv5Jb43tGbERkuksCjYl

-- Dumped from database version 17.12 (Debian 17.12-1.pgdg13+1)
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: agreement_services; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.agreement_services (
    id integer NOT NULL,
    agreement_id integer NOT NULL,
    service_id integer NOT NULL,
    service_name character varying(120) NOT NULL,
    category character varying(80) NOT NULL,
    scope text NOT NULL,
    provider_responsibility text NOT NULL,
    school_responsibility text NOT NULL,
    exclusions text NOT NULL
);


ALTER TABLE public.agreement_services OWNER TO meridian;

--
-- Name: agreement_services_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.agreement_services_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.agreement_services_id_seq OWNER TO meridian;

--
-- Name: agreement_services_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.agreement_services_id_seq OWNED BY public.agreement_services.id;


--
-- Name: agreements; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.agreements (
    id integer NOT NULL,
    school_id integer NOT NULL,
    package_id integer NOT NULL,
    package_name character varying(120) NOT NULL,
    annual_fee numeric(12,2) NOT NULL,
    pricing_basis character varying(120) NOT NULL,
    support_limits text NOT NULL,
    exclusions text NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    renewal_date date NOT NULL,
    status character varying(8) DEFAULT 'DRAFT'::character varying NOT NULL,
    created_by integer NOT NULL,
    approved_by integer,
    approved_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT agreement_status CHECK (((status)::text = ANY ((ARRAY['DRAFT'::character varying, 'APPROVED'::character varying])::text[]))),
    CONSTRAINT ck_agreement_dates CHECK (((end_date > start_date) AND (renewal_date >= start_date) AND (renewal_date <= end_date))),
    CONSTRAINT ck_agreement_fee CHECK ((annual_fee >= (0)::numeric))
);


ALTER TABLE public.agreements OWNER TO meridian;

--
-- Name: agreements_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.agreements_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.agreements_id_seq OWNER TO meridian;

--
-- Name: agreements_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.agreements_id_seq OWNED BY public.agreements.id;


--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


ALTER TABLE public.alembic_version OWNER TO meridian;

--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.audit_logs (
    id integer NOT NULL,
    actor_id integer,
    school_id integer,
    action character varying(80) NOT NULL,
    entity_type character varying(80) NOT NULL,
    entity_id integer NOT NULL,
    details json NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.audit_logs OWNER TO meridian;

--
-- Name: audit_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.audit_logs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.audit_logs_id_seq OWNER TO meridian;

--
-- Name: audit_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.audit_logs_id_seq OWNED BY public.audit_logs.id;


--
-- Name: compliance_tasks; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.compliance_tasks (
    id integer NOT NULL,
    agreement_service_id integer NOT NULL,
    title character varying(150) NOT NULL,
    description text NOT NULL,
    assigned_to integer NOT NULL,
    due_date date NOT NULL,
    requires_evidence boolean NOT NULL,
    status character varying(12) DEFAULT 'PENDING'::character varying NOT NULL,
    completed_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT compliance_status CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'IN_PROGRESS'::character varying, 'UNDER_REVIEW'::character varying, 'COMPLETED'::character varying])::text[])))
);


ALTER TABLE public.compliance_tasks OWNER TO meridian;

--
-- Name: compliance_tasks_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.compliance_tasks_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_tasks_id_seq OWNER TO meridian;

--
-- Name: compliance_tasks_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.compliance_tasks_id_seq OWNED BY public.compliance_tasks.id;


--
-- Name: evidence; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.evidence (
    id integer NOT NULL,
    task_id integer NOT NULL,
    uploaded_by integer NOT NULL,
    original_filename character varying(200) NOT NULL,
    content_type character varying(100) NOT NULL,
    content bytea NOT NULL,
    size_bytes integer NOT NULL,
    status character varying(8) DEFAULT 'PENDING'::character varying NOT NULL,
    reviewed_by integer,
    review_reason text,
    reviewed_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_evidence_rejection_reason CHECK ((((status)::text <> 'REJECTED'::text) OR ((review_reason IS NOT NULL) AND (length(TRIM(BOTH FROM review_reason)) > 0)))),
    CONSTRAINT ck_evidence_size CHECK (((size_bytes > 0) AND (size_bytes <= 2097152))),
    CONSTRAINT evidence_status CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'APPROVED'::character varying, 'REJECTED'::character varying])::text[])))
);


ALTER TABLE public.evidence OWNER TO meridian;

--
-- Name: evidence_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.evidence_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.evidence_id_seq OWNER TO meridian;

--
-- Name: evidence_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.evidence_id_seq OWNED BY public.evidence.id;


--
-- Name: idempotency_keys; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.idempotency_keys (
    id integer NOT NULL,
    actor_id integer NOT NULL,
    route character varying(160) NOT NULL,
    key character varying(128) NOT NULL,
    request_hash character varying(64) NOT NULL,
    response json NOT NULL,
    school_id integer NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.idempotency_keys OWNER TO meridian;

--
-- Name: idempotency_keys_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.idempotency_keys_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.idempotency_keys_id_seq OWNER TO meridian;

--
-- Name: idempotency_keys_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.idempotency_keys_id_seq OWNED BY public.idempotency_keys.id;


--
-- Name: launch_dependencies; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.launch_dependencies (
    id integer NOT NULL,
    milestone_id integer NOT NULL,
    prerequisite_id integer NOT NULL,
    CONSTRAINT ck_launch_dependency_self CHECK ((milestone_id <> prerequisite_id))
);


ALTER TABLE public.launch_dependencies OWNER TO meridian;

--
-- Name: launch_dependencies_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.launch_dependencies_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.launch_dependencies_id_seq OWNER TO meridian;

--
-- Name: launch_dependencies_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.launch_dependencies_id_seq OWNED BY public.launch_dependencies.id;


--
-- Name: launch_milestones; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.launch_milestones (
    id integer NOT NULL,
    agreement_service_id integer NOT NULL,
    title character varying(150) NOT NULL,
    phase character varying(100) NOT NULL,
    guidance text NOT NULL,
    owner_id integer NOT NULL,
    coordinator_id integer NOT NULL,
    due_date date NOT NULL,
    is_required boolean NOT NULL,
    requires_evidence boolean NOT NULL,
    evidence_requirement text NOT NULL,
    evidence_task_id integer,
    status character varying(20) DEFAULT 'NOT_STARTED'::character varying NOT NULL,
    blocker text DEFAULT ''::text NOT NULL,
    progress_note text DEFAULT ''::text NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    created_by integer NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    completed_at timestamp with time zone,
    completed_by integer,
    CONSTRAINT ck_launch_blocker CHECK (((((status)::text = 'BLOCKED'::text) AND (length(TRIM(BOTH FROM blocker)) > 0)) OR (((status)::text <> 'BLOCKED'::text) AND (blocker = ''::text)))),
    CONSTRAINT ck_launch_completion CHECK (((((status)::text = 'COMPLETED'::text) AND (completed_at IS NOT NULL) AND (completed_by IS NOT NULL) AND (length(TRIM(BOTH FROM progress_note)) > 0)) OR (((status)::text <> 'COMPLETED'::text) AND (completed_at IS NULL) AND (completed_by IS NULL)))),
    CONSTRAINT ck_launch_evidence CHECK (((NOT requires_evidence) OR ((status)::text <> 'COMPLETED'::text) OR (evidence_task_id IS NOT NULL))),
    CONSTRAINT ck_launch_status CHECK (((status)::text = ANY ((ARRAY['NOT_STARTED'::character varying, 'IN_PROGRESS'::character varying, 'BLOCKED'::character varying, 'COMPLETED'::character varying])::text[]))),
    CONSTRAINT ck_launch_version CHECK ((version >= 1))
);


ALTER TABLE public.launch_milestones OWNER TO meridian;

--
-- Name: launch_milestones_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.launch_milestones_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.launch_milestones_id_seq OWNER TO meridian;

--
-- Name: launch_milestones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.launch_milestones_id_seq OWNED BY public.launch_milestones.id;


--
-- Name: milestones; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.milestones (
    id integer NOT NULL,
    agreement_id integer NOT NULL,
    code character varying(50) NOT NULL,
    title character varying(150) NOT NULL,
    description text NOT NULL,
    due_date date NOT NULL,
    is_required boolean DEFAULT true NOT NULL,
    status character varying(9) DEFAULT 'PENDING'::character varying NOT NULL,
    completed_at timestamp with time zone,
    completed_by integer,
    completion_note text,
    CONSTRAINT milestone_status CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'COMPLETED'::character varying])::text[])))
);


ALTER TABLE public.milestones OWNER TO meridian;

--
-- Name: milestones_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.milestones_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.milestones_id_seq OWNER TO meridian;

--
-- Name: milestones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.milestones_id_seq OWNED BY public.milestones.id;


--
-- Name: package_offerings; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.package_offerings (
    id integer NOT NULL,
    package_id integer NOT NULL,
    target_customers text NOT NULL,
    applicable_stages character varying(20) NOT NULL,
    eligibility_criteria text NOT NULL,
    deliverables text NOT NULL,
    delivery_approach text NOT NULL,
    commercial_notes text NOT NULL,
    updated_by integer NOT NULL,
    version integer NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_offering_stages CHECK (((applicable_stages)::text = ANY ((ARRAY['ESTABLISHMENT'::character varying, 'OPERATIONAL'::character varying, 'BOTH'::character varying])::text[]))),
    CONSTRAINT ck_offering_version CHECK ((version >= 1))
);


ALTER TABLE public.package_offerings OWNER TO meridian;

--
-- Name: package_offerings_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.package_offerings_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.package_offerings_id_seq OWNER TO meridian;

--
-- Name: package_offerings_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.package_offerings_id_seq OWNED BY public.package_offerings.id;


--
-- Name: package_services; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.package_services (
    id integer NOT NULL,
    package_id integer NOT NULL,
    service_id integer NOT NULL
);


ALTER TABLE public.package_services OWNER TO meridian;

--
-- Name: package_services_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.package_services_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.package_services_id_seq OWNER TO meridian;

--
-- Name: package_services_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.package_services_id_seq OWNED BY public.package_services.id;


--
-- Name: packages; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.packages (
    id integer NOT NULL,
    name character varying(120) NOT NULL,
    description text NOT NULL,
    annual_fee numeric(12,2) NOT NULL,
    pricing_basis character varying(120) NOT NULL,
    support_limits text NOT NULL,
    exclusions text NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    CONSTRAINT ck_package_fee_nonnegative CHECK ((annual_fee >= (0)::numeric))
);


ALTER TABLE public.packages OWNER TO meridian;

--
-- Name: packages_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.packages_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.packages_id_seq OWNER TO meridian;

--
-- Name: packages_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.packages_id_seq OWNED BY public.packages.id;


--
-- Name: parent_cases; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.parent_cases (
    id integer NOT NULL,
    school_id integer NOT NULL,
    title character varying(150) NOT NULL,
    description text NOT NULL,
    priority character varying(6) NOT NULL,
    status character varying(11) DEFAULT 'OPEN'::character varying NOT NULL,
    created_by integer NOT NULL,
    assigned_to integer,
    escalated boolean DEFAULT false NOT NULL,
    escalation_reason text,
    resolution text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    closed_at timestamp with time zone,
    CONSTRAINT parent_priority CHECK (((priority)::text = ANY ((ARRAY['LOW'::character varying, 'MEDIUM'::character varying, 'HIGH'::character varying])::text[]))),
    CONSTRAINT parent_status CHECK (((status)::text = ANY ((ARRAY['OPEN'::character varying, 'ASSIGNED'::character varying, 'IN_PROGRESS'::character varying, 'RESOLVED'::character varying, 'CLOSED'::character varying])::text[])))
);


ALTER TABLE public.parent_cases OWNER TO meridian;

--
-- Name: parent_cases_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.parent_cases_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.parent_cases_id_seq OWNER TO meridian;

--
-- Name: parent_cases_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.parent_cases_id_seq OWNED BY public.parent_cases.id;


--
-- Name: pta_actions; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.pta_actions (
    id integer NOT NULL,
    meeting_id integer NOT NULL,
    title character varying(150) NOT NULL,
    assigned_to integer NOT NULL,
    due_date date NOT NULL,
    completed boolean DEFAULT false NOT NULL,
    completed_at timestamp with time zone
);


ALTER TABLE public.pta_actions OWNER TO meridian;

--
-- Name: pta_actions_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.pta_actions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pta_actions_id_seq OWNER TO meridian;

--
-- Name: pta_actions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.pta_actions_id_seq OWNED BY public.pta_actions.id;


--
-- Name: pta_meetings; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.pta_meetings (
    id integer NOT NULL,
    school_id integer NOT NULL,
    title character varying(150) NOT NULL,
    meeting_date date NOT NULL,
    notes text NOT NULL,
    created_by integer NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.pta_meetings OWNER TO meridian;

--
-- Name: pta_meetings_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.pta_meetings_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pta_meetings_id_seq OWNER TO meridian;

--
-- Name: pta_meetings_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.pta_meetings_id_seq OWNED BY public.pta_meetings.id;


--
-- Name: school_discoveries; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.school_discoveries (
    id integer NOT NULL,
    school_id integer NOT NULL,
    lead_source text NOT NULL,
    initial_requirements text NOT NULL,
    promoter_objectives text NOT NULL,
    affiliation text NOT NULL,
    infrastructure_readiness text NOT NULL,
    funding_readiness text NOT NULL,
    decision_authority text NOT NULL,
    needs text NOT NULL,
    constraints text NOT NULL,
    scope_fit text NOT NULL,
    capacity_assessment text NOT NULL,
    expectations text NOT NULL,
    decision character varying(20) NOT NULL,
    decision_reason text NOT NULL,
    follow_up_date date,
    owner_id integer NOT NULL,
    updated_by integer NOT NULL,
    version integer NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_discovery_decision CHECK (((decision)::text = ANY ((ARRAY['PENDING'::character varying, 'NURTURE'::character varying, 'DECLINED'::character varying, 'QUALIFIED'::character varying])::text[]))),
    CONSTRAINT ck_discovery_version CHECK ((version >= 1))
);


ALTER TABLE public.school_discoveries OWNER TO meridian;

--
-- Name: school_discoveries_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.school_discoveries_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.school_discoveries_id_seq OWNER TO meridian;

--
-- Name: school_discoveries_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.school_discoveries_id_seq OWNED BY public.school_discoveries.id;


--
-- Name: school_invitations; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.school_invitations (
    id integer NOT NULL,
    school_id integer NOT NULL,
    full_name character varying(100) NOT NULL,
    email character varying(255) NOT NULL,
    pending_email character varying(255),
    token_hash character varying(64) NOT NULL,
    status character varying(12) DEFAULT 'PENDING'::character varying NOT NULL,
    created_by integer NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    accepted_user_id integer,
    closed_at timestamp with time zone,
    CONSTRAINT ck_invitation_lifecycle CHECK (((((status)::text = 'PENDING'::text) AND (pending_email IS NOT NULL) AND ((pending_email)::text = (email)::text) AND (accepted_user_id IS NULL) AND (closed_at IS NULL)) OR (((status)::text = 'ACCEPTED'::text) AND (pending_email IS NULL) AND (accepted_user_id IS NOT NULL) AND (closed_at IS NOT NULL)) OR (((status)::text = 'REVOKED'::text) AND (pending_email IS NULL) AND (accepted_user_id IS NULL) AND (closed_at IS NOT NULL)))),
    CONSTRAINT ck_invitation_status CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'ACCEPTED'::character varying, 'REVOKED'::character varying])::text[])))
);


ALTER TABLE public.school_invitations OWNER TO meridian;

--
-- Name: school_invitations_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.school_invitations_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.school_invitations_id_seq OWNER TO meridian;

--
-- Name: school_invitations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.school_invitations_id_seq OWNED BY public.school_invitations.id;


--
-- Name: school_memberships; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.school_memberships (
    id integer NOT NULL,
    school_id integer NOT NULL,
    user_id integer NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.school_memberships OWNER TO meridian;

--
-- Name: school_memberships_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.school_memberships_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.school_memberships_id_seq OWNER TO meridian;

--
-- Name: school_memberships_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.school_memberships_id_seq OWNED BY public.school_memberships.id;


--
-- Name: schools; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.schools (
    id integer NOT NULL,
    name character varying(150) NOT NULL,
    city character varying(100) NOT NULL,
    state character varying(100) NOT NULL,
    contact_name character varying(100) NOT NULL,
    contact_email character varying(255) NOT NULL,
    contact_phone character varying(30),
    stage character varying(13) NOT NULL,
    status character varying(10) DEFAULT 'PROSPECT'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT school_stage CHECK (((stage)::text = ANY ((ARRAY['ESTABLISHMENT'::character varying, 'OPERATIONAL'::character varying])::text[]))),
    CONSTRAINT school_status CHECK (((status)::text = ANY ((ARRAY['PROSPECT'::character varying, 'QUALIFIED'::character varying, 'ONBOARDING'::character varying, 'ACTIVE'::character varying])::text[])))
);


ALTER TABLE public.schools OWNER TO meridian;

--
-- Name: schools_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.schools_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.schools_id_seq OWNER TO meridian;

--
-- Name: schools_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.schools_id_seq OWNED BY public.schools.id;


--
-- Name: service_requests; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.service_requests (
    id integer NOT NULL,
    agreement_service_id integer NOT NULL,
    title character varying(150) NOT NULL,
    description text NOT NULL,
    priority character varying(6) NOT NULL,
    status character varying(11) DEFAULT 'OPEN'::character varying NOT NULL,
    created_by integer NOT NULL,
    assigned_to integer,
    due_date date,
    resolution text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    closed_at timestamp with time zone,
    CONSTRAINT ck_sr_assignment CHECK (((((status)::text = 'OPEN'::text) AND (assigned_to IS NULL) AND (due_date IS NULL)) OR (((status)::text <> 'OPEN'::text) AND (assigned_to IS NOT NULL) AND (due_date IS NOT NULL)))),
    CONSTRAINT ck_sr_closure CHECK (((((status)::text = 'CLOSED'::text) AND (closed_at IS NOT NULL)) OR (((status)::text <> 'CLOSED'::text) AND (closed_at IS NULL)))),
    CONSTRAINT ck_sr_resolution CHECK (((((status)::text = ANY ((ARRAY['RESOLVED'::character varying, 'CLOSED'::character varying])::text[])) AND (resolution IS NOT NULL)) OR (((status)::text <> ALL ((ARRAY['RESOLVED'::character varying, 'CLOSED'::character varying])::text[])) AND (resolution IS NULL)))),
    CONSTRAINT sr_priority CHECK (((priority)::text = ANY ((ARRAY['LOW'::character varying, 'MEDIUM'::character varying, 'HIGH'::character varying])::text[]))),
    CONSTRAINT sr_status CHECK (((status)::text = ANY ((ARRAY['OPEN'::character varying, 'ASSIGNED'::character varying, 'IN_PROGRESS'::character varying, 'RESOLVED'::character varying, 'CLOSED'::character varying])::text[])))
);


ALTER TABLE public.service_requests OWNER TO meridian;

--
-- Name: service_requests_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.service_requests_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.service_requests_id_seq OWNER TO meridian;

--
-- Name: service_requests_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.service_requests_id_seq OWNED BY public.service_requests.id;


--
-- Name: services; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.services (
    id integer NOT NULL,
    name character varying(120) NOT NULL,
    description text NOT NULL,
    category character varying(80) NOT NULL,
    provider_responsibility text NOT NULL,
    school_responsibility text NOT NULL,
    exclusions text NOT NULL,
    is_active boolean DEFAULT true NOT NULL
);


ALTER TABLE public.services OWNER TO meridian;

--
-- Name: services_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.services_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.services_id_seq OWNER TO meridian;

--
-- Name: services_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.services_id_seq OWNED BY public.services.id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: meridian
--

CREATE TABLE public.users (
    id integer NOT NULL,
    full_name character varying(100) NOT NULL,
    email character varying(255) NOT NULL,
    hashed_password character varying(255) NOT NULL,
    role character varying(12) NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT user_role CHECK (((role)::text = ANY ((ARRAY['ADMIN'::character varying, 'MANAGER'::character varying, 'SCHOOL_ADMIN'::character varying])::text[])))
);


ALTER TABLE public.users OWNER TO meridian;

--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: meridian
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.users_id_seq OWNER TO meridian;

--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: meridian
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: agreement_services id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreement_services ALTER COLUMN id SET DEFAULT nextval('public.agreement_services_id_seq'::regclass);


--
-- Name: agreements id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreements ALTER COLUMN id SET DEFAULT nextval('public.agreements_id_seq'::regclass);


--
-- Name: audit_logs id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.audit_logs ALTER COLUMN id SET DEFAULT nextval('public.audit_logs_id_seq'::regclass);


--
-- Name: compliance_tasks id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.compliance_tasks ALTER COLUMN id SET DEFAULT nextval('public.compliance_tasks_id_seq'::regclass);


--
-- Name: evidence id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.evidence ALTER COLUMN id SET DEFAULT nextval('public.evidence_id_seq'::regclass);


--
-- Name: idempotency_keys id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.idempotency_keys ALTER COLUMN id SET DEFAULT nextval('public.idempotency_keys_id_seq'::regclass);


--
-- Name: launch_dependencies id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_dependencies ALTER COLUMN id SET DEFAULT nextval('public.launch_dependencies_id_seq'::regclass);


--
-- Name: launch_milestones id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones ALTER COLUMN id SET DEFAULT nextval('public.launch_milestones_id_seq'::regclass);


--
-- Name: milestones id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.milestones ALTER COLUMN id SET DEFAULT nextval('public.milestones_id_seq'::regclass);


--
-- Name: package_offerings id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_offerings ALTER COLUMN id SET DEFAULT nextval('public.package_offerings_id_seq'::regclass);


--
-- Name: package_services id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_services ALTER COLUMN id SET DEFAULT nextval('public.package_services_id_seq'::regclass);


--
-- Name: packages id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.packages ALTER COLUMN id SET DEFAULT nextval('public.packages_id_seq'::regclass);


--
-- Name: parent_cases id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.parent_cases ALTER COLUMN id SET DEFAULT nextval('public.parent_cases_id_seq'::regclass);


--
-- Name: pta_actions id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.pta_actions ALTER COLUMN id SET DEFAULT nextval('public.pta_actions_id_seq'::regclass);


--
-- Name: pta_meetings id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.pta_meetings ALTER COLUMN id SET DEFAULT nextval('public.pta_meetings_id_seq'::regclass);


--
-- Name: school_discoveries id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_discoveries ALTER COLUMN id SET DEFAULT nextval('public.school_discoveries_id_seq'::regclass);


--
-- Name: school_invitations id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_invitations ALTER COLUMN id SET DEFAULT nextval('public.school_invitations_id_seq'::regclass);


--
-- Name: school_memberships id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_memberships ALTER COLUMN id SET DEFAULT nextval('public.school_memberships_id_seq'::regclass);


--
-- Name: schools id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.schools ALTER COLUMN id SET DEFAULT nextval('public.schools_id_seq'::regclass);


--
-- Name: service_requests id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.service_requests ALTER COLUMN id SET DEFAULT nextval('public.service_requests_id_seq'::regclass);


--
-- Name: services id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.services ALTER COLUMN id SET DEFAULT nextval('public.services_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Data for Name: agreement_services; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.agreement_services (id, agreement_id, service_id, service_name, category, scope, provider_responsibility, school_responsibility, exclusions) FROM stdin;
1	1	3	Demo | Compliance Coordination	Compliance	Track agreed obligations and review supporting records.	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.
2	1	4	Demo | Audit Readiness	Audit	Organize supporting records and identify gaps.	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.
3	1	5	Demo | Parent Engagement	Engagement	Support concern intake and follow-up coordination.	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.
4	1	6	Demo | PTA Support	Engagement	Coordinate meeting records and action tracking.	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.
5	2	2	Demo | Establishment Guidance	Establishment	Coordinate agreed establishment milestones and readiness.	Review readiness and coordinate guidance.	Provide institutional records and own statutory submissions.	No statutory approval guarantee or unqualified professional advice.
6	2	3	Demo | Compliance Coordination	Compliance	Track agreed obligations and review supporting records.	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.
7	2	4	Demo | Audit Readiness	Audit	Organize supporting records and identify gaps.	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.
8	2	5	Demo | Parent Engagement	Engagement	Support concern intake and follow-up coordination.	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.
9	2	6	Demo | PTA Support	Engagement	Coordinate meeting records and action tracking.	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.
10	3	2	Demo | Establishment Guidance	Establishment	Coordinate agreed establishment milestones and readiness.	Review readiness and coordinate guidance.	Provide institutional records and own statutory submissions.	No statutory approval guarantee or unqualified professional advice.
11	3	3	Demo | Compliance Coordination	Compliance	Track agreed obligations and review supporting records.	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.
12	3	4	Demo | Audit Readiness	Audit	Organize supporting records and identify gaps.	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.
13	3	5	Demo | Parent Engagement	Engagement	Support concern intake and follow-up coordination.	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.
14	3	6	Demo | PTA Support	Engagement	Coordinate meeting records and action tracking.	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.
15	3	7	Demo | Specialist Referral	Professional	Coordinate referral to appropriately qualified providers.	Facilitate referrals only.	Engage qualified advisors and approve advice separately.	No statutory approval guarantee or unqualified professional advice.
16	4	2	Demo | Establishment Guidance	Establishment	Coordinate agreed establishment milestones and readiness.	Review readiness and coordinate guidance.	Provide institutional records and own statutory submissions.	No statutory approval guarantee or unqualified professional advice.
17	4	3	Demo | Compliance Coordination	Compliance	Track agreed obligations and review supporting records.	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.
18	4	4	Demo | Audit Readiness	Audit	Organize supporting records and identify gaps.	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.
19	4	5	Demo | Parent Engagement	Engagement	Support concern intake and follow-up coordination.	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.
20	4	6	Demo | PTA Support	Engagement	Coordinate meeting records and action tracking.	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.
21	5	2	Demo | Establishment Guidance	Establishment	Coordinate agreed establishment milestones and readiness.	Review readiness and coordinate guidance.	Provide institutional records and own statutory submissions.	No statutory approval guarantee or unqualified professional advice.
22	5	3	Demo | Compliance Coordination	Compliance	Track agreed obligations and review supporting records.	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.
23	5	4	Demo | Audit Readiness	Audit	Organize supporting records and identify gaps.	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.
24	5	5	Demo | Parent Engagement	Engagement	Support concern intake and follow-up coordination.	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.
25	5	6	Demo | PTA Support	Engagement	Coordinate meeting records and action tracking.	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.
26	6	2	Demo | Establishment Guidance	Establishment	Coordinate agreed establishment milestones and readiness.	Review readiness and coordinate guidance.	Provide institutional records and own statutory submissions.	No statutory approval guarantee or unqualified professional advice.
27	6	3	Demo | Compliance Coordination	Compliance	Track agreed obligations and review supporting records.	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.
28	6	4	Demo | Audit Readiness	Audit	Organize supporting records and identify gaps.	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.
29	6	5	Demo | Parent Engagement	Engagement	Support concern intake and follow-up coordination.	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.
30	6	6	Demo | PTA Support	Engagement	Coordinate meeting records and action tracking.	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.
31	6	7	Demo | Specialist Referral	Professional	Coordinate referral to appropriately qualified providers.	Facilitate referrals only.	Engage qualified advisors and approve advice separately.	No statutory approval guarantee or unqualified professional advice.
32	7	2	Demo | Establishment Guidance	Establishment	Coordinate agreed establishment milestones and readiness.	Review readiness and coordinate guidance.	Provide institutional records and own statutory submissions.	No statutory approval guarantee or unqualified professional advice.
33	7	3	Demo | Compliance Coordination	Compliance	Track agreed obligations and review supporting records.	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.
34	7	4	Demo | Audit Readiness	Audit	Organize supporting records and identify gaps.	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.
35	7	5	Demo | Parent Engagement	Engagement	Support concern intake and follow-up coordination.	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.
36	7	6	Demo | PTA Support	Engagement	Coordinate meeting records and action tracking.	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.
37	8	2	Demo | Establishment Guidance	Establishment	Coordinate agreed establishment milestones and readiness.	Review readiness and coordinate guidance.	Provide institutional records and own statutory submissions.	No statutory approval guarantee or unqualified professional advice.
38	8	3	Demo | Compliance Coordination	Compliance	Track agreed obligations and review supporting records.	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.
39	8	4	Demo | Audit Readiness	Audit	Organize supporting records and identify gaps.	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.
40	8	5	Demo | Parent Engagement	Engagement	Support concern intake and follow-up coordination.	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.
41	8	6	Demo | PTA Support	Engagement	Coordinate meeting records and action tracking.	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.
\.


--
-- Data for Name: agreements; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.agreements (id, school_id, package_id, package_name, annual_fee, pricing_basis, support_limits, exclusions, start_date, end_date, renewal_date, status, created_by, approved_by, approved_at, created_at) FROM stdin;
1	4	2	Demo | Core	700000.00	Annual (INR)	Monthly coordination and agreed review activities.	No approval guarantee; third-party fees excluded.	2025-12-26	2026-12-26	2026-12-11	APPROVED	4	4	2026-11-30 19:01:30.280399+00	2026-11-30 19:01:30.232371+00
2	5	3	Demo | Strategic Partnership	1000000.00	Annual (INR)	Agreed milestone reviews and monthly delivery reviews.	No approval guarantee; third-party fees excluded.	2026-11-19	2027-11-19	2027-11-04	APPROVED	4	4	2026-11-30 19:01:30.89615+00	2026-11-30 19:01:30.869945+00
3	6	4	Demo | Platinum	1250000.00	Annual (INR)	Illustrative enhanced coordination; specialist fees separately agreed.	No approval guarantee; third-party fees excluded.	2026-08-03	2027-08-03	2027-07-19	APPROVED	4	4	2026-11-30 19:01:31.31294+00	2026-11-30 19:01:31.26685+00
4	7	3	Demo | Strategic Partnership	1000000.00	Annual (INR)	Agreed milestone reviews and monthly delivery reviews.	No approval guarantee; third-party fees excluded.	2026-12-01	2027-12-01	2027-11-16	APPROVED	4	4	2026-12-01 07:21:10.799228+00	2026-11-30 19:01:31.658097+00
5	9	3	Demo | Strategic Partnership	1000000.00	Annual (INR)	Agreed milestone reviews and monthly delivery reviews.	No approval guarantee; third-party fees excluded.	2026-12-01	2027-12-01	2027-12-01	APPROVED	5	4	2026-12-01 13:29:45.717687+00	2026-12-01 13:25:05.866668+00
6	10	4	Demo | Platinum	1250000.00	Annual (INR)	Illustrative enhanced coordination; specialist fees separately agreed.	No approval guarantee; third-party fees excluded.	2026-12-02	2027-12-02	2026-12-02	DRAFT	5	\N	\N	2026-12-02 05:16:06.169423+00
7	11	3	Demo | Strategic Partnership	1000000.00	Annual (INR)	Agreed milestone reviews and monthly delivery reviews.	No approval guarantee; third-party fees excluded.	2026-12-02	2027-12-02	2026-12-03	APPROVED	5	4	2026-12-02 09:28:52.144413+00	2026-12-02 09:28:12.715732+00
8	13	3	Demo | Strategic Partnership	1000000.00	Annual (INR)	Agreed milestone reviews and monthly delivery reviews.	No approval guarantee; third-party fees excluded.	2026-12-02	2027-12-02	2027-12-01	APPROVED	5	4	2026-12-02 17:01:46.4556+00	2026-12-02 17:00:58.894686+00
\.


--
-- Data for Name: alembic_version; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.alembic_version (version_num) FROM stdin;
0008_school_invitations
\.


--
-- Data for Name: audit_logs; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.audit_logs (id, actor_id, school_id, action, entity_type, entity_id, details, created_at) FROM stdin;
1	1	1	SCHOOL_CREATED	school	1	{}	2026-11-30 18:22:57.01238+00
4	1	1	SCHOOL_QUALIFIED	school	1	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-11-30 18:32:28.306259+00
5	1	\N	SERVICE_CREATED	service	1	{}	2026-11-30 18:33:49.772957+00
6	1	\N	PACKAGE_CREATED	package	1	{"service_ids": [1]}	2026-11-30 18:34:59.669298+00
7	4	\N	SERVICE_CREATED	service	2	{}	2026-11-30 19:01:30.078337+00
8	4	\N	SERVICE_CREATED	service	3	{}	2026-11-30 19:01:30.097801+00
9	4	\N	SERVICE_CREATED	service	4	{}	2026-11-30 19:01:30.107446+00
10	4	\N	SERVICE_CREATED	service	5	{}	2026-11-30 19:01:30.117028+00
11	4	\N	SERVICE_CREATED	service	6	{}	2026-11-30 19:01:30.126222+00
12	4	\N	SERVICE_CREATED	service	7	{}	2026-11-30 19:01:30.134617+00
13	4	\N	PACKAGE_CREATED	package	2	{"service_ids": [3, 4, 5, 6]}	2026-11-30 19:01:30.144526+00
14	4	\N	PACKAGE_CREATED	package	3	{"service_ids": [2, 3, 4, 5, 6]}	2026-11-30 19:01:30.160609+00
15	4	\N	PACKAGE_CREATED	package	4	{"service_ids": [2, 3, 4, 5, 6, 7]}	2026-11-30 19:01:30.171636+00
16	4	4	SCHOOL_CREATED	school	4	{}	2026-11-30 19:01:30.18267+00
17	4	4	MEMBERSHIP_ASSIGNED	school_membership	1	{"user_id": 5}	2026-11-30 19:01:30.195904+00
18	4	4	MEMBERSHIP_ASSIGNED	school_membership	2	{"user_id": 6}	2026-11-30 19:01:30.210724+00
19	4	4	SCHOOL_QUALIFIED	school	4	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-11-30 19:01:30.220623+00
20	4	4	AGREEMENT_CREATED	agreement	1	{"package_id": 2}	2026-11-30 19:01:30.232371+00
21	4	4	AGREEMENT_APPROVED	agreement	1	{}	2026-11-30 19:01:30.280399+00
22	4	4	SCHOOL_ONBOARDING_STARTED	school	4	{"agreement_id": 1}	2026-11-30 19:01:30.280399+00
23	4	4	MILESTONE_COMPLETED	milestone	1	{}	2026-11-30 19:01:30.333599+00
24	4	4	MILESTONE_COMPLETED	milestone	2	{}	2026-11-30 19:01:30.368563+00
25	4	4	MILESTONE_COMPLETED	milestone	3	{}	2026-11-30 19:01:30.394321+00
26	4	4	MILESTONE_COMPLETED	milestone	4	{}	2026-11-30 19:01:30.416945+00
27	4	4	SCHOOL_ACTIVATED	school	4	{"agreement_id": 1}	2026-11-30 19:01:30.416945+00
28	4	4	COMPLIANCE_TASK_CREATED	compliance_task	1	{}	2026-11-30 19:01:30.461968+00
29	6	4	EVIDENCE_SUBMITTED	evidence	1	{"task_id": 1}	2026-11-30 19:01:30.49984+00
30	4	4	EVIDENCE_APPROVED	evidence	1	{"task_id": 1, "review_reason": null}	2026-11-30 19:01:30.526419+00
31	4	4	TASK_COMPLETED	compliance_task	1	{}	2026-11-30 19:01:30.526419+00
32	4	4	COMPLIANCE_TASK_CREATED	compliance_task	2	{}	2026-11-30 19:01:30.548258+00
33	4	4	COMPLIANCE_TASK_CREATED	compliance_task	3	{}	2026-11-30 19:01:30.564397+00
34	4	4	COMPLIANCE_TASK_CREATED	compliance_task	4	{}	2026-11-30 19:01:30.58251+00
35	6	4	EVIDENCE_SUBMITTED	evidence	2	{"task_id": 4}	2026-11-30 19:01:30.602241+00
36	6	4	PARENT_CASE_CREATED	parent_case	1	{}	2026-11-30 19:01:30.6202+00
37	6	4	PARENT_CASE_CREATED	parent_case	2	{}	2026-11-30 19:01:30.637589+00
38	4	4	PARENT_CASE_ASSIGNED	parent_case	2	{"assigned_to": 5}	2026-11-30 19:01:30.65357+00
39	5	4	PARENT_CASE_IN_PROGRESS	parent_case	2	{}	2026-11-30 19:01:30.674053+00
40	5	4	PARENT_CASE_ESCALATED	parent_case	2	{}	2026-11-30 19:01:30.689944+00
41	6	4	PARENT_CASE_CREATED	parent_case	3	{}	2026-11-30 19:01:30.706027+00
42	4	4	PARENT_CASE_ASSIGNED	parent_case	3	{"assigned_to": 5}	2026-11-30 19:01:30.721405+00
43	5	4	PARENT_CASE_IN_PROGRESS	parent_case	3	{}	2026-11-30 19:01:30.737615+00
44	5	4	PARENT_CASE_RESOLVED	parent_case	3	{}	2026-11-30 19:01:30.752425+00
45	4	4	PARENT_CASE_CLOSED	parent_case	3	{}	2026-11-30 19:01:30.769789+00
46	6	4	PTA_MEETING_CREATED	pta_meeting	1	{}	2026-11-30 19:01:30.785458+00
47	5	4	PTA_ACTION_CREATED	pta_action	1	{}	2026-11-30 19:01:30.803048+00
48	4	5	SCHOOL_CREATED	school	5	{}	2026-11-30 19:01:30.837252+00
49	4	5	MEMBERSHIP_ASSIGNED	school_membership	3	{"user_id": 5}	2026-11-30 19:01:30.849159+00
50	4	5	SCHOOL_QUALIFIED	school	5	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-11-30 19:01:30.860319+00
51	4	5	AGREEMENT_CREATED	agreement	2	{"package_id": 3}	2026-11-30 19:01:30.869945+00
52	4	5	AGREEMENT_APPROVED	agreement	2	{}	2026-11-30 19:01:30.89615+00
53	4	5	SCHOOL_ONBOARDING_STARTED	school	5	{"agreement_id": 2}	2026-11-30 19:01:30.89615+00
54	4	5	MILESTONE_COMPLETED	milestone	5	{}	2026-11-30 19:01:30.924498+00
55	4	5	MILESTONE_COMPLETED	milestone	6	{}	2026-11-30 19:01:30.944771+00
56	4	5	COMPLIANCE_TASK_CREATED	compliance_task	5	{}	2026-11-30 19:01:30.966808+00
57	5	5	EVIDENCE_SUBMITTED	evidence	3	{"task_id": 5}	2026-11-30 19:01:30.988783+00
58	4	5	EVIDENCE_APPROVED	evidence	3	{"task_id": 5, "review_reason": null}	2026-11-30 19:01:31.009277+00
59	4	5	TASK_COMPLETED	compliance_task	5	{}	2026-11-30 19:01:31.009277+00
60	4	5	COMPLIANCE_TASK_CREATED	compliance_task	6	{}	2026-11-30 19:01:31.026879+00
61	4	5	COMPLIANCE_TASK_CREATED	compliance_task	7	{}	2026-11-30 19:01:31.110944+00
62	4	5	COMPLIANCE_TASK_CREATED	compliance_task	8	{}	2026-11-30 19:01:31.139273+00
63	5	5	EVIDENCE_SUBMITTED	evidence	4	{"task_id": 8}	2026-11-30 19:01:31.216822+00
64	4	6	SCHOOL_CREATED	school	6	{}	2026-11-30 19:01:31.247626+00
65	4	6	SCHOOL_QUALIFIED	school	6	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-11-30 19:01:31.25697+00
66	4	6	AGREEMENT_CREATED	agreement	3	{"package_id": 4}	2026-11-30 19:01:31.26685+00
67	4	6	AGREEMENT_APPROVED	agreement	3	{}	2026-11-30 19:01:31.31294+00
68	4	6	SCHOOL_ONBOARDING_STARTED	school	6	{"agreement_id": 3}	2026-11-30 19:01:31.31294+00
69	4	6	MILESTONE_COMPLETED	milestone	9	{}	2026-11-30 19:01:31.378226+00
70	4	6	MILESTONE_COMPLETED	milestone	10	{}	2026-11-30 19:01:31.410992+00
71	4	6	MILESTONE_COMPLETED	milestone	11	{}	2026-11-30 19:01:31.439446+00
72	4	6	MILESTONE_COMPLETED	milestone	12	{}	2026-11-30 19:01:31.464568+00
73	4	6	SCHOOL_ACTIVATED	school	6	{"agreement_id": 3}	2026-11-30 19:01:31.464568+00
74	4	6	COMPLIANCE_TASK_CREATED	compliance_task	9	{}	2026-11-30 19:01:31.484857+00
75	4	6	EVIDENCE_SUBMITTED	evidence	5	{"task_id": 9}	2026-11-30 19:01:31.505019+00
76	4	6	EVIDENCE_APPROVED	evidence	5	{"task_id": 9, "review_reason": null}	2026-11-30 19:01:31.525165+00
77	4	6	TASK_COMPLETED	compliance_task	9	{}	2026-11-30 19:01:31.525165+00
78	4	6	COMPLIANCE_TASK_CREATED	compliance_task	10	{}	2026-11-30 19:01:31.549543+00
79	4	6	COMPLIANCE_TASK_CREATED	compliance_task	11	{}	2026-11-30 19:01:31.573771+00
80	4	6	COMPLIANCE_TASK_CREATED	compliance_task	12	{}	2026-11-30 19:01:31.593841+00
81	4	6	EVIDENCE_SUBMITTED	evidence	6	{"task_id": 12}	2026-11-30 19:01:31.620765+00
82	4	7	SCHOOL_CREATED	school	7	{}	2026-11-30 19:01:31.640905+00
83	4	7	SCHOOL_QUALIFIED	school	7	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-11-30 19:01:31.64915+00
84	4	7	AGREEMENT_CREATED	agreement	4	{"package_id": 3}	2026-11-30 19:01:31.658097+00
85	4	8	SCHOOL_CREATED	school	8	{}	2026-11-30 19:01:31.687293+00
86	4	7	AGREEMENT_APPROVED	agreement	4	{}	2026-12-01 07:21:10.799228+00
87	4	7	SCHOOL_ONBOARDING_STARTED	school	7	{"agreement_id": 4}	2026-12-01 07:21:10.799228+00
88	6	4	EVIDENCE_SUBMITTED	evidence	7	{"task_id": 3}	2026-12-01 07:33:04.461011+00
89	5	9	MEMBERSHIP_ASSIGNED	school_membership	4	{"user_id": 5}	2026-12-01 13:20:44.911248+00
90	5	9	SCHOOL_CREATED	school	9	{}	2026-12-01 13:20:44.911248+00
91	5	9	SCHOOL_QUALIFIED	school	9	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-12-01 13:23:47.157002+00
92	5	9	AGREEMENT_CREATED	agreement	5	{"package_id": 3}	2026-12-01 13:25:05.866668+00
93	4	9	AGREEMENT_APPROVED	agreement	5	{}	2026-12-01 13:29:45.717687+00
94	4	9	SCHOOL_ONBOARDING_STARTED	school	9	{"agreement_id": 5}	2026-12-01 13:29:45.717687+00
95	5	9	MILESTONE_COMPLETED	milestone	17	{}	2026-12-01 13:35:31.696753+00
96	5	9	MILESTONE_COMPLETED	milestone	18	{}	2026-12-01 13:35:58.791305+00
97	5	9	MILESTONE_COMPLETED	milestone	19	{}	2026-12-01 13:36:11.234+00
98	5	9	MILESTONE_COMPLETED	milestone	20	{}	2026-12-01 13:36:24.612072+00
99	5	9	SCHOOL_ACTIVATED	school	9	{"agreement_id": 5}	2026-12-01 13:36:24.612072+00
100	5	4	COMPLIANCE_TASK_CREATED	compliance_task	13	{}	2026-12-01 13:43:43.283906+00
101	6	4	EVIDENCE_SUBMITTED	evidence	8	{"task_id": 13}	2026-12-01 13:50:13.6673+00
102	5	4	EVIDENCE_REJECTED	evidence	8	{"task_id": 13, "review_reason": "The submitted record is incomplete. Please include the missing information and resubmit"}	2026-12-01 13:56:28.732922+00
103	5	4	TASK_IN_PROGRESS	compliance_task	13	{}	2026-12-01 13:56:28.732922+00
104	6	4	EVIDENCE_SUBMITTED	evidence	9	{"task_id": 13}	2026-12-01 14:08:09.695647+00
105	5	4	EVIDENCE_APPROVED	evidence	9	{"task_id": 13, "review_reason": null}	2026-12-01 14:11:57.511436+00
106	5	4	TASK_COMPLETED	compliance_task	13	{}	2026-12-01 14:11:57.511436+00
107	6	4	PARENT_CASE_CREATED	parent_case	4	{}	2026-12-01 14:17:23.525525+00
108	5	4	PARENT_CASE_ASSIGNED	parent_case	4	{"assigned_to": 5}	2026-12-01 14:20:19.09903+00
109	5	4	PARENT_CASE_IN_PROGRESS	parent_case	4	{}	2026-12-01 14:20:37.083843+00
110	5	4	PARENT_CASE_ESCALATED	parent_case	4	{}	2026-12-01 14:21:25.084421+00
111	5	4	PARENT_CASE_RESOLVED	parent_case	4	{}	2026-12-01 14:21:47.718971+00
112	5	4	PARENT_CASE_CLOSED	parent_case	4	{}	2026-12-01 14:22:04.604249+00
113	6	4	PTA_MEETING_CREATED	pta_meeting	2	{}	2026-12-01 14:24:10.594579+00
114	6	4	PTA_ACTION_CREATED	pta_action	2	{}	2026-12-01 14:24:36.549273+00
115	4	4	PTA_ACTION_CREATED	pta_action	3	{}	2026-12-01 14:38:21.334908+00
116	5	10	MEMBERSHIP_ASSIGNED	school_membership	5	{"user_id": 5}	2026-12-02 05:11:17.005526+00
117	5	10	SCHOOL_CREATED	school	10	{}	2026-12-02 05:11:17.005526+00
118	5	10	SCHOOL_QUALIFIED	school	10	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-12-02 05:12:47.047461+00
119	5	10	AGREEMENT_CREATED	agreement	6	{"package_id": 4}	2026-12-02 05:16:06.169423+00
120	6	4	SERVICE_REQUEST_CREATED	service_request	1	{"agreement_service_id": 2}	2026-12-02 07:00:20.150538+00
121	5	4	SERVICE_REQUEST_ASSIGNED	service_request	1	{"assigned_to": 5, "due_date": "2026-12-03"}	2026-12-02 07:01:19.245789+00
122	5	4	SERVICE_REQUEST_IN_PROGRESS	service_request	1	{"previous_status": "ASSIGNED"}	2026-12-02 07:01:27.565018+00
123	5	4	SERVICE_REQUEST_RESOLVED	service_request	1	{"previous_status": "IN_PROGRESS"}	2026-12-02 07:03:45.692737+00
124	5	4	SERVICE_REQUEST_CLOSED	service_request	1	{"previous_status": "RESOLVED"}	2026-12-02 07:03:49.775925+00
125	5	11	MEMBERSHIP_ASSIGNED	school_membership	6	{"user_id": 5}	2026-12-02 09:26:23.638386+00
126	5	11	SCHOOL_CREATED	school	11	{}	2026-12-02 09:26:23.638386+00
127	5	11	SCHOOL_QUALIFIED	school	11	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-12-02 09:26:39.752692+00
128	5	11	AGREEMENT_CREATED	agreement	7	{"package_id": 3}	2026-12-02 09:28:12.715732+00
129	4	11	AGREEMENT_APPROVED	agreement	7	{}	2026-12-02 09:28:52.144413+00
130	4	11	SCHOOL_ONBOARDING_STARTED	school	11	{"agreement_id": 7}	2026-12-02 09:28:52.144413+00
131	5	11	MILESTONE_COMPLETED	milestone	21	{}	2026-12-02 09:30:50.972997+00
132	5	11	MILESTONE_COMPLETED	milestone	22	{}	2026-12-02 09:30:55.334551+00
133	5	11	MILESTONE_COMPLETED	milestone	23	{}	2026-12-02 09:30:59.595286+00
134	5	11	MILESTONE_COMPLETED	milestone	24	{}	2026-12-02 09:31:03.682756+00
135	5	11	SCHOOL_ACTIVATED	school	11	{"agreement_id": 7}	2026-12-02 09:31:03.682756+00
136	5	4	COMPLIANCE_TASK_CREATED	compliance_task	14	{}	2026-12-02 09:33:08.705875+00
137	6	4	EVIDENCE_SUBMITTED	evidence	10	{"task_id": 14}	2026-12-02 09:34:19.884231+00
138	5	4	EVIDENCE_APPROVED	evidence	10	{"task_id": 14, "review_reason": null}	2026-12-02 09:35:57.430207+00
139	5	4	TASK_COMPLETED	compliance_task	14	{}	2026-12-02 09:35:57.430207+00
140	6	4	PARENT_CASE_CREATED	parent_case	5	{}	2026-12-02 09:38:38.834361+00
141	5	4	PARENT_CASE_ASSIGNED	parent_case	5	{"assigned_to": 5}	2026-12-02 09:39:08.682586+00
142	5	4	PARENT_CASE_IN_PROGRESS	parent_case	5	{}	2026-12-02 09:39:14.902448+00
143	5	4	PARENT_CASE_RESOLVED	parent_case	5	{}	2026-12-02 09:40:01.657989+00
144	5	4	PARENT_CASE_CLOSED	parent_case	5	{}	2026-12-02 09:40:11.250754+00
145	6	4	PTA_ACTION_COMPLETED	pta_action	2	{}	2026-12-02 09:41:53.660451+00
146	4	\N	PACKAGE_OFFERING_CREATED	package_offering	1	{"package_id": 2, "version": 1}	2026-12-02 11:02:12.601151+00
147	5	12	MEMBERSHIP_ASSIGNED	school_membership	7	{"user_id": 5}	2026-12-02 11:11:09.229381+00
148	5	12	SCHOOL_CREATED	school	12	{}	2026-12-02 11:11:09.229381+00
149	5	13	MEMBERSHIP_ASSIGNED	school_membership	8	{"user_id": 5}	2026-12-02 16:39:49.235819+00
150	5	13	SCHOOL_CREATED	school	13	{}	2026-12-02 16:39:49.235819+00
151	5	13	DISCOVERY_SAVED	school_discovery	1	{"version": 1}	2026-12-02 16:50:14.779138+00
152	5	13	SCHOOL_QUALIFIED	school	13	{"from": "PROSPECT", "to": "QUALIFIED"}	2026-12-02 16:50:49.571724+00
153	5	13	DISCOVERY_DECISION_RECORDED	school_discovery	1	{"decision": "QUALIFIED", "version": 2}	2026-12-02 16:50:49.571724+00
154	5	13	AGREEMENT_CREATED	agreement	8	{"package_id": 3}	2026-12-02 17:00:58.894686+00
155	4	13	AGREEMENT_APPROVED	agreement	8	{}	2026-12-02 17:01:46.4556+00
156	4	13	SCHOOL_ONBOARDING_STARTED	school	13	{"agreement_id": 8}	2026-12-02 17:01:46.4556+00
157	5	13	LAUNCH_MILESTONE_CREATED	launch_milestone	1	{"dependencies": []}	2026-12-02 17:09:05.91381+00
158	4	13	SCHOOL_INVITATION_CREATED	school_invitation	1	{}	2026-12-02 17:44:22.745044+00
159	7	13	SCHOOL_INVITATION_ACCEPTED	school_invitation	1	{}	2026-12-02 17:45:25.019408+00
160	7	13	MEMBERSHIP_ASSIGNED	school_membership	9	{"user_id": 7, "invitation_id": 1}	2026-12-02 17:45:25.019408+00
161	5	13	COMPLIANCE_TASK_CREATED	compliance_task	15	{}	2026-12-02 17:53:46.413867+00
162	7	13	EVIDENCE_SUBMITTED	evidence	11	{"task_id": 15}	2026-12-02 17:54:21.997833+00
163	5	13	EVIDENCE_APPROVED	evidence	11	{"task_id": 15, "review_reason": null}	2026-12-02 17:54:37.6362+00
164	5	13	TASK_COMPLETED	compliance_task	15	{}	2026-12-02 17:54:37.6362+00
166	5	13	LAUNCH_MILESTONE_IN_PROGRESS	launch_milestone	1	{"version": 3, "note": "."}	2026-12-02 18:00:44.070577+00
168	5	13	LAUNCH_MILESTONE_EDITED	launch_milestone	1	{"version": 5}	2026-12-02 18:04:17.713813+00
165	5	13	LAUNCH_MILESTONE_EDITED	launch_milestone	1	{"version": 2}	2026-12-02 18:00:28.334025+00
167	5	13	LAUNCH_MILESTONE_IN_PROGRESS	launch_milestone	1	{"version": 4, "note": "Document uploaded"}	2026-12-02 18:01:05.874653+00
169	5	13	LAUNCH_MILESTONE_COMPLETED	launch_milestone	1	{"version": 6, "note": "Completed the checkpoint"}	2026-12-02 18:04:46.214633+00
171	5	13	LAUNCH_MILESTONE_IN_PROGRESS	launch_milestone	2	{"version": 2, "note": "Started the initial stage"}	2026-12-02 18:09:50.405368+00
170	5	13	LAUNCH_MILESTONE_CREATED	launch_milestone	2	{"dependencies": [1]}	2026-12-02 18:09:22.869104+00
\.


--
-- Data for Name: compliance_tasks; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.compliance_tasks (id, agreement_service_id, title, description, assigned_to, due_date, requires_evidence, status, completed_at, created_at) FROM stdin;
1	1	Baseline document review	Illustrative agreed obligation; not a validated statutory requirement.	6	2026-11-23	t	COMPLETED	2026-11-30 19:01:30.526419+00	2026-11-30 19:01:30.461968+00
2	1	Review calendar and renewals	Illustrative agreed obligation; not a validated statutory requirement.	6	2026-12-06	f	PENDING	\N	2026-11-30 19:01:30.548258+00
4	1	Review submitted readiness note	Illustrative agreed obligation; not a validated statutory requirement.	6	2026-12-10	t	UNDER_REVIEW	\N	2026-11-30 19:01:30.58251+00
5	6	Baseline document review	Illustrative agreed obligation; not a validated statutory requirement.	5	2026-11-23	t	COMPLETED	2026-11-30 19:01:31.009277+00	2026-11-30 19:01:30.966808+00
6	6	Review calendar and renewals	Illustrative agreed obligation; not a validated statutory requirement.	5	2026-12-06	f	PENDING	\N	2026-11-30 19:01:31.026879+00
7	6	Confirm supporting records	Illustrative agreed obligation; not a validated statutory requirement.	5	2026-11-29	t	PENDING	\N	2026-11-30 19:01:31.110944+00
8	6	Review submitted readiness note	Illustrative agreed obligation; not a validated statutory requirement.	5	2026-12-10	t	UNDER_REVIEW	\N	2026-11-30 19:01:31.139273+00
9	11	Baseline document review	Illustrative agreed obligation; not a validated statutory requirement.	4	2026-11-23	t	COMPLETED	2026-11-30 19:01:31.525165+00	2026-11-30 19:01:31.484857+00
10	11	Review calendar and renewals	Illustrative agreed obligation; not a validated statutory requirement.	4	2026-12-06	f	PENDING	\N	2026-11-30 19:01:31.549543+00
11	11	Confirm supporting records	Illustrative agreed obligation; not a validated statutory requirement.	4	2026-11-29	t	PENDING	\N	2026-11-30 19:01:31.573771+00
12	11	Review submitted readiness note	Illustrative agreed obligation; not a validated statutory requirement.	4	2026-12-10	t	UNDER_REVIEW	\N	2026-11-30 19:01:31.593841+00
3	1	Confirm supporting records	Illustrative agreed obligation; not a validated statutory requirement.	6	2026-11-29	t	UNDER_REVIEW	\N	2026-11-30 19:01:30.564397+00
13	1	Institutional records review	Provide the complete agreed institutional records for review.	6	2026-12-09	t	COMPLETED	2026-12-01 14:11:57.511436+00	2026-12-01 13:43:43.283906+00
14	1	Fire and Safety	...	6	2026-12-02	t	COMPLETED	2026-12-02 09:35:57.430207+00	2026-12-02 09:33:08.705875+00
15	37	Approved School Establishment Roadmap	Submit the agreed establishment roadmap containing school objectives, proposed affiliation, budget, launch timeline and responsibilities discussed during the initial consultation.	7	2026-12-02	t	COMPLETED	2026-12-02 17:54:37.6362+00	2026-12-02 17:53:46.413867+00
\.


--
-- Data for Name: evidence; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.evidence (id, task_id, uploaded_by, original_filename, content_type, content, size_bytes, status, reviewed_by, review_reason, reviewed_at, created_at) FROM stdin;
1	1	6	demo-readiness-note.txt	text/plain	\\x53796e7468657469632064656d6f2065766964656e63653a20616772656564207265636f7264732072657669657765642e204e6f207265616c207363686f6f6c206f722073747564656e7420646174612e	81	APPROVED	4	\N	2026-11-30 19:01:30.526419+00	2026-11-30 19:01:30.49984+00
2	4	6	demo-readiness-note.txt	text/plain	\\x53796e7468657469632064656d6f2065766964656e63653a20616772656564207265636f7264732072657669657765642e204e6f207265616c207363686f6f6c206f722073747564656e7420646174612e	81	PENDING	\N	\N	\N	2026-11-30 19:01:30.602241+00
3	5	5	demo-readiness-note.txt	text/plain	\\x53796e7468657469632064656d6f2065766964656e63653a20616772656564207265636f7264732072657669657765642e204e6f207265616c207363686f6f6c206f722073747564656e7420646174612e	81	APPROVED	4	\N	2026-11-30 19:01:31.009277+00	2026-11-30 19:01:30.988783+00
4	8	5	demo-readiness-note.txt	text/plain	\\x53796e7468657469632064656d6f2065766964656e63653a20616772656564207265636f7264732072657669657765642e204e6f207265616c207363686f6f6c206f722073747564656e7420646174612e	81	PENDING	\N	\N	\N	2026-11-30 19:01:31.216822+00
5	9	4	demo-readiness-note.txt	text/plain	\\x53796e7468657469632064656d6f2065766964656e63653a20616772656564207265636f7264732072657669657765642e204e6f207265616c207363686f6f6c206f722073747564656e7420646174612e	81	APPROVED	4	\N	2026-11-30 19:01:31.525165+00	2026-11-30 19:01:31.505019+00
6	12	4	demo-readiness-note.txt	text/plain	\\x53796e7468657469632064656d6f2065766964656e63653a20616772656564207265636f7264732072657669657765642e204e6f207265616c207363686f6f6c206f722073747564656e7420646174612e	81	PENDING	\N	\N	\N	2026-11-30 19:01:31.620765+00
7	3	6	demo-document.txt	text/plain	\\x48656c6c6f204d6572696469616e	14	PENDING	\N	\N	\N	2026-12-01 07:33:04.461011+00
8	13	6	greenfield_institutional_records_review_2026-v2.txt	text/plain	\\x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a2020202020202020202020202020494e535449545554494f4e414c205245434f5244532026205354415455544f525920444f5353494552205245564945570a202020202020202020202020202020202020202020475245454e4649454c4420494e5445524e4154494f4e414c205343484f4f4c202844454d4f290a3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a0a446f7373696572205265666572656e6365204e6f2e20202020203a204952522d323032362d32372f474649532d3031340a5363686f6f6c204e616d652020202020202020202020202020203a20477265656e6669656c6420496e7465726e6174696f6e616c205363686f6f6c0a4d616e61676564204279202854727573742f536f6369657479293a20477265656e6669656c6420456475636174696f6e616c20262043686172697461626c652054727573740a43616d70757320416464726573732020202020202020202020203a20506c6f742034322c2057686974656669656c64204d61696e20526f61642c2042656e67616c757275202d203536303036360a416666696c696174696f6e202f20426f617264202020202020203a20434253452050726f766973696f6e616c20416666696c696174696f6e204e6f2e203833303931340a41636164656d69632053657373696f6e202020202020202020203a20323032362d323032370a526576696577205375626d697373696f6e2044617465202020203a20303120446563656d62657220323032360a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a312e20474f5645524e414e4345202620545255535420524547495354524154494f4e205245434f5244530a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a5b56455249464945445d20547275737420526567697374726174696f6e2044656564202020202020203a205265672e204e6f2e20424e472d49562d30303431392d3230313420285375622d526567697374726172290a5b56455249464945445d2054727573742050414e202620313241202f203830472053746174757320203a2041637469766520262056616c6964207468726f75676820415920323032372d32380a5b56455249464945445d205363686f6f6c204d616e6167696e6720436f6d6d697474656520202020203a20436f6e7374697475746564207065722043425345204279652d4c61777320283135204d656d62657273290a5b56455249464945445d204c616e64204c65617365202f204f776e65727368697020446565642020203a20332e3520416372657320496e737469747574696f6e616c204c616e64202833302d5972204c65617365290a5b56455249464945445d20537461746520456475636174696f6e20446570742e204e4f4320202020203a205265662e2045444e2f4e4f432f323031362f3838323120285065726d616e656e74204e4f43290a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a322e2053544146462c2041434144454d494320262053545544454e54205245434f5244205245474953544552530a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a5b56455249464945445d205465616368696e67205374616666205175616c696669636174696f6e20203a20363820466163756c747920e28094203130302520422e4564202f204354455420436f6d706c69616e740a5b56455249464945445d20537461666620506f6c696365202620504f43534f2056657474696e6720203a2039352f3935205465616368696e672026204e6f6e2d5465616368696e6720537461666620436c65617265640a5b56455249464945445d2053747564656e742041646d697373696f6e2026205443204c6564676572203a204469676974697a65642026205265636f6e63696c65642028312c31383020456e726f6c6c6564290a5b56455249464945445d2046656520537472756374757265202620534d43204d696e757465732020203a20417070726f76656420696e20534d43205265736f6c7574696f6e206461746564203134204d617220323032360a5b56455249464945445d204d616e6461746f7279205075626c696320446973636c6f737572652020203a205075626c697368656420262055706461746564206f6e205363686f6f6c20506f7274616c0a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a332e204154544553544154494f4e2026205355424d495353494f4e2053554d4d4152590a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a50726570617265642026205665726966696564204279202020203a2044722e204d65657261204e6169722c205072696e636970616c20e2809420477265656e6669656c6420496e7465726e6174696f6e616c0a547275737420417574686f72697a6564205369676e61746f72793a204d722e20417276696e64204d656e6f6e2c204d616e6167696e6720547275737465650a5375626d697373696f6e205061636b61676520537461747573203a20436f6d706c65746520e2809420526561647920666f7220436f6e73756c74616e6379204175646974205265766965770a446f63756d656e7420436865636b73756d2020202020202020203a2034623731653961302d333263382d346631392d613130352d6d6572696469616e323032366972720a0a4e4f54453a20496c6c75737472617469766520696e737469747574696f6e616c207265636f726473207061636b6167652067656e65726174656420666f72204d6572696469616e2064656d6f2075706c6f61642e0a3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a	2605	REJECTED	5	The submitted record is incomplete. Please include the missing information and resubmit	2026-12-01 13:56:28.732922+00	2026-12-01 13:50:13.6673+00
9	13	6	greenfield_institutional_records_review_2026-v2 (1).txt	text/plain	\\x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a2020202020202020202020202020494e535449545554494f4e414c205245434f5244532026205354415455544f525920444f5353494552205245564945570a202020202020202020202020202020202020202020475245454e4649454c4420494e5445524e4154494f4e414c205343484f4f4c202844454d4f290a3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a0a446f7373696572205265666572656e6365204e6f2e20202020203a204952522d323032362d32372f474649532d3031340a5363686f6f6c204e616d652020202020202020202020202020203a20477265656e6669656c6420496e7465726e6174696f6e616c205363686f6f6c0a4d616e61676564204279202854727573742f536f6369657479293a20477265656e6669656c6420456475636174696f6e616c20262043686172697461626c652054727573740a43616d70757320416464726573732020202020202020202020203a20506c6f742034322c2057686974656669656c64204d61696e20526f61642c2042656e67616c757275202d203536303036360a416666696c696174696f6e202f20426f617264202020202020203a20434253452050726f766973696f6e616c20416666696c696174696f6e204e6f2e203833303931340a41636164656d69632053657373696f6e202020202020202020203a20323032362d323032370a526576696577205375626d697373696f6e2044617465202020203a20303120446563656d62657220323032360a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a312e20474f5645524e414e4345202620545255535420524547495354524154494f4e205245434f5244530a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a5b56455249464945445d20547275737420526567697374726174696f6e2044656564202020202020203a205265672e204e6f2e20424e472d49562d30303431392d3230313420285375622d526567697374726172290a5b56455249464945445d2054727573742050414e202620313241202f203830472053746174757320203a2041637469766520262056616c6964207468726f75676820415920323032372d32380a5b56455249464945445d205363686f6f6c204d616e6167696e6720436f6d6d697474656520202020203a20436f6e7374697475746564207065722043425345204279652d4c61777320283135204d656d62657273290a5b56455249464945445d204c616e64204c65617365202f204f776e65727368697020446565642020203a20332e3520416372657320496e737469747574696f6e616c204c616e64202833302d5972204c65617365290a5b56455249464945445d20537461746520456475636174696f6e20446570742e204e4f4320202020203a205265662e2045444e2f4e4f432f323031362f3838323120285065726d616e656e74204e4f43290a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a322e2053544146462c2041434144454d494320262053545544454e54205245434f5244205245474953544552530a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a5b56455249464945445d205465616368696e67205374616666205175616c696669636174696f6e20203a20363820466163756c747920e28094203130302520422e4564202f204354455420436f6d706c69616e740a5b56455249464945445d20537461666620506f6c696365202620504f43534f2056657474696e6720203a2039352f3935205465616368696e672026204e6f6e2d5465616368696e6720537461666620436c65617265640a5b56455249464945445d2053747564656e742041646d697373696f6e2026205443204c6564676572203a204469676974697a65642026205265636f6e63696c65642028312c31383020456e726f6c6c6564290a5b56455249464945445d2046656520537472756374757265202620534d43204d696e757465732020203a20417070726f76656420696e20534d43205265736f6c7574696f6e206461746564203134204d617220323032360a5b56455249464945445d204d616e6461746f7279205075626c696320446973636c6f737572652020203a205075626c697368656420262055706461746564206f6e205363686f6f6c20506f7274616c0a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a332e204154544553544154494f4e2026205355424d495353494f4e2053554d4d4152590a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a50726570617265642026205665726966696564204279202020203a2044722e204d65657261204e6169722c205072696e636970616c20e2809420477265656e6669656c6420496e7465726e6174696f6e616c0a547275737420417574686f72697a6564205369676e61746f72793a204d722e20417276696e64204d656e6f6e2c204d616e6167696e6720547275737465650a5375626d697373696f6e205061636b61676520537461747573203a20436f6d706c65746520e2809420526561647920666f7220436f6e73756c74616e6379204175646974205265766965770a446f63756d656e7420436865636b73756d2020202020202020203a2034623731653961302d333263382d346631392d613130352d6d6572696469616e323032366972720a0a4e4f54453a20496c6c75737472617469766520696e737469747574696f6e616c207265636f726473207061636b6167652067656e65726174656420666f72204d6572696469616e2064656d6f2075706c6f61642e0a3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a	2605	APPROVED	5	\N	2026-12-01 14:11:57.511436+00	2026-12-01 14:08:09.695647+00
10	14	6	greenfield_institutional_records_review_2026-v2 (1).txt	text/plain	\\x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a2020202020202020202020202020494e535449545554494f4e414c205245434f5244532026205354415455544f525920444f5353494552205245564945570a202020202020202020202020202020202020202020475245454e4649454c4420494e5445524e4154494f4e414c205343484f4f4c202844454d4f290a3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a0a446f7373696572205265666572656e6365204e6f2e20202020203a204952522d323032362d32372f474649532d3031340a5363686f6f6c204e616d652020202020202020202020202020203a20477265656e6669656c6420496e7465726e6174696f6e616c205363686f6f6c0a4d616e61676564204279202854727573742f536f6369657479293a20477265656e6669656c6420456475636174696f6e616c20262043686172697461626c652054727573740a43616d70757320416464726573732020202020202020202020203a20506c6f742034322c2057686974656669656c64204d61696e20526f61642c2042656e67616c757275202d203536303036360a416666696c696174696f6e202f20426f617264202020202020203a20434253452050726f766973696f6e616c20416666696c696174696f6e204e6f2e203833303931340a41636164656d69632053657373696f6e202020202020202020203a20323032362d323032370a526576696577205375626d697373696f6e2044617465202020203a20303120446563656d62657220323032360a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a312e20474f5645524e414e4345202620545255535420524547495354524154494f4e205245434f5244530a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a5b56455249464945445d20547275737420526567697374726174696f6e2044656564202020202020203a205265672e204e6f2e20424e472d49562d30303431392d3230313420285375622d526567697374726172290a5b56455249464945445d2054727573742050414e202620313241202f203830472053746174757320203a2041637469766520262056616c6964207468726f75676820415920323032372d32380a5b56455249464945445d205363686f6f6c204d616e6167696e6720436f6d6d697474656520202020203a20436f6e7374697475746564207065722043425345204279652d4c61777320283135204d656d62657273290a5b56455249464945445d204c616e64204c65617365202f204f776e65727368697020446565642020203a20332e3520416372657320496e737469747574696f6e616c204c616e64202833302d5972204c65617365290a5b56455249464945445d20537461746520456475636174696f6e20446570742e204e4f4320202020203a205265662e2045444e2f4e4f432f323031362f3838323120285065726d616e656e74204e4f43290a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a322e2053544146462c2041434144454d494320262053545544454e54205245434f5244205245474953544552530a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a5b56455249464945445d205465616368696e67205374616666205175616c696669636174696f6e20203a20363820466163756c747920e28094203130302520422e4564202f204354455420436f6d706c69616e740a5b56455249464945445d20537461666620506f6c696365202620504f43534f2056657474696e6720203a2039352f3935205465616368696e672026204e6f6e2d5465616368696e6720537461666620436c65617265640a5b56455249464945445d2053747564656e742041646d697373696f6e2026205443204c6564676572203a204469676974697a65642026205265636f6e63696c65642028312c31383020456e726f6c6c6564290a5b56455249464945445d2046656520537472756374757265202620534d43204d696e757465732020203a20417070726f76656420696e20534d43205265736f6c7574696f6e206461746564203134204d617220323032360a5b56455249464945445d204d616e6461746f7279205075626c696320446973636c6f737572652020203a205075626c697368656420262055706461746564206f6e205363686f6f6c20506f7274616c0a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a332e204154544553544154494f4e2026205355424d495353494f4e2053554d4d4152590a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a50726570617265642026205665726966696564204279202020203a2044722e204d65657261204e6169722c205072696e636970616c20e2809420477265656e6669656c6420496e7465726e6174696f6e616c0a547275737420417574686f72697a6564205369676e61746f72793a204d722e20417276696e64204d656e6f6e2c204d616e6167696e6720547275737465650a5375626d697373696f6e205061636b61676520537461747573203a20436f6d706c65746520e2809420526561647920666f7220436f6e73756c74616e6379204175646974205265766965770a446f63756d656e7420436865636b73756d2020202020202020203a2034623731653961302d333263382d346631392d613130352d6d6572696469616e323032366972720a0a4e4f54453a20496c6c75737472617469766520696e737469747574696f6e616c207265636f726473207061636b6167652067656e65726174656420666f72204d6572696469616e2064656d6f2075706c6f61642e0a3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a	2605	APPROVED	5	\N	2026-12-02 09:35:57.430207+00	2026-12-02 09:34:19.884231+00
11	15	7	greenfield_institutional_records_review_2026-v2.txt	text/plain	\\x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a2020202020202020202020202020494e535449545554494f4e414c205245434f5244532026205354415455544f525920444f5353494552205245564945570a202020202020202020202020202020202020202020475245454e4649454c4420494e5445524e4154494f4e414c205343484f4f4c202844454d4f290a3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a0a446f7373696572205265666572656e6365204e6f2e20202020203a204952522d323032362d32372f474649532d3031340a5363686f6f6c204e616d652020202020202020202020202020203a20477265656e6669656c6420496e7465726e6174696f6e616c205363686f6f6c0a4d616e61676564204279202854727573742f536f6369657479293a20477265656e6669656c6420456475636174696f6e616c20262043686172697461626c652054727573740a43616d70757320416464726573732020202020202020202020203a20506c6f742034322c2057686974656669656c64204d61696e20526f61642c2042656e67616c757275202d203536303036360a416666696c696174696f6e202f20426f617264202020202020203a20434253452050726f766973696f6e616c20416666696c696174696f6e204e6f2e203833303931340a41636164656d69632053657373696f6e202020202020202020203a20323032362d323032370a526576696577205375626d697373696f6e2044617465202020203a20303120446563656d62657220323032360a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a312e20474f5645524e414e4345202620545255535420524547495354524154494f4e205245434f5244530a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a5b56455249464945445d20547275737420526567697374726174696f6e2044656564202020202020203a205265672e204e6f2e20424e472d49562d30303431392d3230313420285375622d526567697374726172290a5b56455249464945445d2054727573742050414e202620313241202f203830472053746174757320203a2041637469766520262056616c6964207468726f75676820415920323032372d32380a5b56455249464945445d205363686f6f6c204d616e6167696e6720436f6d6d697474656520202020203a20436f6e7374697475746564207065722043425345204279652d4c61777320283135204d656d62657273290a5b56455249464945445d204c616e64204c65617365202f204f776e65727368697020446565642020203a20332e3520416372657320496e737469747574696f6e616c204c616e64202833302d5972204c65617365290a5b56455249464945445d20537461746520456475636174696f6e20446570742e204e4f4320202020203a205265662e2045444e2f4e4f432f323031362f3838323120285065726d616e656e74204e4f43290a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a322e2053544146462c2041434144454d494320262053545544454e54205245434f5244205245474953544552530a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a5b56455249464945445d205465616368696e67205374616666205175616c696669636174696f6e20203a20363820466163756c747920e28094203130302520422e4564202f204354455420436f6d706c69616e740a5b56455249464945445d20537461666620506f6c696365202620504f43534f2056657474696e6720203a2039352f3935205465616368696e672026204e6f6e2d5465616368696e6720537461666620436c65617265640a5b56455249464945445d2053747564656e742041646d697373696f6e2026205443204c6564676572203a204469676974697a65642026205265636f6e63696c65642028312c31383020456e726f6c6c6564290a5b56455249464945445d2046656520537472756374757265202620534d43204d696e757465732020203a20417070726f76656420696e20534d43205265736f6c7574696f6e206461746564203134204d617220323032360a5b56455249464945445d204d616e6461746f7279205075626c696320446973636c6f737572652020203a205075626c697368656420262055706461746564206f6e205363686f6f6c20506f7274616c0a0a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a332e204154544553544154494f4e2026205355424d495353494f4e2053554d4d4152590a2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d2d0a50726570617265642026205665726966696564204279202020203a2044722e204d65657261204e6169722c205072696e636970616c20e2809420477265656e6669656c6420496e7465726e6174696f6e616c0a547275737420417574686f72697a6564205369676e61746f72793a204d722e20417276696e64204d656e6f6e2c204d616e6167696e6720547275737465650a5375626d697373696f6e205061636b61676520537461747573203a20436f6d706c65746520e2809420526561647920666f7220436f6e73756c74616e6379204175646974205265766965770a446f63756d656e7420436865636b73756d2020202020202020203a2034623731653961302d333263382d346631392d613130352d6d6572696469616e323032366972720a0a4e4f54453a20496c6c75737472617469766520696e737469747574696f6e616c207265636f726473207061636b6167652067656e65726174656420666f72204d6572696469616e2064656d6f2075706c6f61642e0a3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0a	2605	APPROVED	5	\N	2026-12-02 17:54:37.6362+00	2026-12-02 17:54:21.997833+00
\.


--
-- Data for Name: idempotency_keys; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.idempotency_keys (id, actor_id, route, key, request_hash, response, school_id, created_at) FROM stdin;
1	4	POST /agreements	demo-agreement-4	101d2a9c7334c03d33ad37cbb705a201d899cf6facd32bc0c42a30ae9cd3d458	{"id": 1, "school_id": 4, "package_id": 2, "package_name": "Demo | Core", "annual_fee": "700000.00", "pricing_basis": "Annual (INR)", "support_limits": "Monthly coordination and agreed review activities.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2025-12-26", "end_date": "2026-12-26", "renewal_date": "2026-12-11", "status": "DRAFT", "created_by": 4, "approved_by": null, "approved_at": null, "created_at": "2026-11-30T19:01:30.232371Z", "services": [{"id": 1, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 2, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 3, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 4, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	4	2026-11-30 19:01:30.232371+00
2	4	POST /agreements/1/approve	demo-approve-1	44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a	{"id": 1, "school_id": 4, "package_id": 2, "package_name": "Demo | Core", "annual_fee": "700000.00", "pricing_basis": "Annual (INR)", "support_limits": "Monthly coordination and agreed review activities.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2025-12-26", "end_date": "2026-12-26", "renewal_date": "2026-12-11", "status": "APPROVED", "created_by": 4, "approved_by": 4, "approved_at": "2026-11-30T19:01:30.280399Z", "created_at": "2026-11-30T19:01:30.232371Z", "services": [{"id": 1, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 2, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 3, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 4, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	4	2026-11-30 19:01:30.280399+00
3	4	POST /agreements	demo-agreement-5	4ebd1f0c4aa6f30bd78b4f15e71cbf5f43d700450a86b1097d5d02ed4a8b42fb	{"id": 2, "school_id": 5, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-11-19", "end_date": "2027-11-19", "renewal_date": "2027-11-04", "status": "DRAFT", "created_by": 4, "approved_by": null, "approved_at": null, "created_at": "2026-11-30T19:01:30.869945Z", "services": [{"id": 5, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 6, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 7, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 8, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 9, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	5	2026-11-30 19:01:30.869945+00
4	4	POST /agreements/2/approve	demo-approve-2	44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a	{"id": 2, "school_id": 5, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-11-19", "end_date": "2027-11-19", "renewal_date": "2027-11-04", "status": "APPROVED", "created_by": 4, "approved_by": 4, "approved_at": "2026-11-30T19:01:30.896150Z", "created_at": "2026-11-30T19:01:30.869945Z", "services": [{"id": 5, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 6, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 7, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 8, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 9, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	5	2026-11-30 19:01:30.89615+00
5	4	POST /agreements	demo-agreement-6	2f3b8383de724beec1983c1810e0a41248d3d341a7e170c3f7b4237aa4ae94e8	{"id": 3, "school_id": 6, "package_id": 4, "package_name": "Demo | Platinum", "annual_fee": "1250000.00", "pricing_basis": "Annual (INR)", "support_limits": "Illustrative enhanced coordination; specialist fees separately agreed.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-08-03", "end_date": "2027-08-03", "renewal_date": "2027-07-19", "status": "DRAFT", "created_by": 4, "approved_by": null, "approved_at": null, "created_at": "2026-11-30T19:01:31.266850Z", "services": [{"id": 10, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 11, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 12, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 13, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 14, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 15, "service_id": 7, "service_name": "Demo | Specialist Referral", "category": "Professional", "scope": "Coordinate referral to appropriately qualified providers.", "provider_responsibility": "Facilitate referrals only.", "school_responsibility": "Engage qualified advisors and approve advice separately.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	6	2026-11-30 19:01:31.26685+00
6	4	POST /agreements/3/approve	demo-approve-3	44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a	{"id": 3, "school_id": 6, "package_id": 4, "package_name": "Demo | Platinum", "annual_fee": "1250000.00", "pricing_basis": "Annual (INR)", "support_limits": "Illustrative enhanced coordination; specialist fees separately agreed.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-08-03", "end_date": "2027-08-03", "renewal_date": "2027-07-19", "status": "APPROVED", "created_by": 4, "approved_by": 4, "approved_at": "2026-11-30T19:01:31.312940Z", "created_at": "2026-11-30T19:01:31.266850Z", "services": [{"id": 10, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 11, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 12, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 13, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 14, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 15, "service_id": 7, "service_name": "Demo | Specialist Referral", "category": "Professional", "scope": "Coordinate referral to appropriately qualified providers.", "provider_responsibility": "Facilitate referrals only.", "school_responsibility": "Engage qualified advisors and approve advice separately.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	6	2026-11-30 19:01:31.31294+00
7	4	POST /agreements	demo-agreement-7	17c0af6347bda48418e00c4790cc47ebd47990c841c6619781390fcc60e01aef	{"id": 4, "school_id": 7, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-01", "end_date": "2027-12-01", "renewal_date": "2027-11-16", "status": "DRAFT", "created_by": 4, "approved_by": null, "approved_at": null, "created_at": "2026-11-30T19:01:31.658097Z", "services": [{"id": 16, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 17, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 18, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 19, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 20, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	7	2026-11-30 19:01:31.658097+00
8	4	POST /agreements/4/approve	demo-approval-001	44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a	{"id": 4, "school_id": 7, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-01", "end_date": "2027-12-01", "renewal_date": "2027-11-16", "status": "APPROVED", "created_by": 4, "approved_by": 4, "approved_at": "2026-12-01T07:21:10.799228Z", "created_at": "2026-11-30T19:01:31.658097Z", "services": [{"id": 16, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 17, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 18, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 19, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 20, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	7	2026-12-01 07:21:10.799228+00
9	5	POST /schools	9bfdbe53-0fc9-43bd-a863-f769ba78e401	186741a3b4e99302828aeabcfa753b42a8029b23f000c12e676e0acb5f75099e	{"name": "WestBridge International School", "city": "Bengaluru", "state": "Karnataka", "contact_name": "Thomas James", "contact_email": "westbridge@example.com", "contact_phone": "9876543210", "stage": "ESTABLISHMENT", "id": 9, "status": "PROSPECT", "created_at": "2026-12-01T13:20:44.911248Z", "updated_at": "2026-12-01T13:20:44.911248Z"}	9	2026-12-01 13:20:44.911248+00
10	5	POST /agreements	0b59a4c0-fe3d-42ae-9f53-254f4e865184	4e8b5083d5470d7fd03f2b72e80e2d270d6421a207b89481f870b642819c4ae3	{"id": 5, "school_id": 9, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-01", "end_date": "2027-12-01", "renewal_date": "2027-12-01", "status": "DRAFT", "created_by": 5, "approved_by": null, "approved_at": null, "created_at": "2026-12-01T13:25:05.866668Z", "services": [{"id": 21, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 22, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 23, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 24, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 25, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	9	2026-12-01 13:25:05.866668+00
11	4	POST /agreements/5/approve	41ccb06c-4913-4d10-9238-dc6f53ee0dc1	44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a	{"id": 5, "school_id": 9, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-01", "end_date": "2027-12-01", "renewal_date": "2027-12-01", "status": "APPROVED", "created_by": 5, "approved_by": 4, "approved_at": "2026-12-01T13:29:45.717687Z", "created_at": "2026-12-01T13:25:05.866668Z", "services": [{"id": 21, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 22, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 23, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 24, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 25, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	9	2026-12-01 13:29:45.717687+00
12	5	POST /schools	ed6ee8e7-922b-4bc5-922a-943ea2fcf3e8	388efe4f758312af9385159cc9f72cf4fea63b4f32220ce433a53e2e9f305fdd	{"name": "Saintgits School", "city": "Bangalore", "state": "Karnataka", "contact_name": "Shobhin", "contact_email": "shobhinjose9562@gmail.com", "contact_phone": "09605931355", "stage": "OPERATIONAL", "id": 10, "status": "PROSPECT", "created_at": "2026-12-02T05:11:17.005526Z", "updated_at": "2026-12-02T05:11:17.005526Z"}	10	2026-12-02 05:11:17.005526+00
13	5	POST /agreements	0b8df531-0537-4609-b012-60aa17f80181	cf49aca2a1332005b9d7ee71c069011650e438b460c94df87f9854cfcd1e0681	{"id": 6, "school_id": 10, "package_id": 4, "package_name": "Demo | Platinum", "annual_fee": "1250000.00", "pricing_basis": "Annual (INR)", "support_limits": "Illustrative enhanced coordination; specialist fees separately agreed.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-02", "end_date": "2027-12-02", "renewal_date": "2026-12-02", "status": "DRAFT", "created_by": 5, "approved_by": null, "approved_at": null, "created_at": "2026-12-02T05:16:06.169423Z", "services": [{"id": 26, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 27, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 28, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 29, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 30, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 31, "service_id": 7, "service_name": "Demo | Specialist Referral", "category": "Professional", "scope": "Coordinate referral to appropriately qualified providers.", "provider_responsibility": "Facilitate referrals only.", "school_responsibility": "Engage qualified advisors and approve advice separately.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	10	2026-12-02 05:16:06.169423+00
14	5	POST /schools	a0c2efc7-5f63-4b96-9574-e98660662006	a3496ebe1006b64d33cc58cff8e8529adad63beaeb7a70b7f25fa9879c9e2d3d	{"name": "Little flower", "city": "Bangalore", "state": "Karnataka", "contact_name": "Shobhin Jose", "contact_email": "shobhinjose9562@gmail.com", "contact_phone": "09605931355", "stage": "ESTABLISHMENT", "id": 11, "status": "PROSPECT", "created_at": "2026-12-02T09:26:23.638386Z", "updated_at": "2026-12-02T09:26:23.638386Z"}	11	2026-12-02 09:26:23.638386+00
15	5	POST /agreements	63007df7-2f2f-4450-a980-bcd58adc254e	94f949b30204cec55f392a0adf9ee21ac61f0fa83f81f42400ec31a6602102bd	{"id": 7, "school_id": 11, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-02", "end_date": "2027-12-02", "renewal_date": "2026-12-03", "status": "DRAFT", "created_by": 5, "approved_by": null, "approved_at": null, "created_at": "2026-12-02T09:28:12.715732Z", "services": [{"id": 32, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 33, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 34, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 35, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 36, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	11	2026-12-02 09:28:12.715732+00
16	4	POST /agreements/7/approve	f0ce82c1-c3ad-4d81-9990-f83e5dff5ff8	44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a	{"id": 7, "school_id": 11, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-02", "end_date": "2027-12-02", "renewal_date": "2026-12-03", "status": "APPROVED", "created_by": 5, "approved_by": 4, "approved_at": "2026-12-02T09:28:52.144413Z", "created_at": "2026-12-02T09:28:12.715732Z", "services": [{"id": 32, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 33, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 34, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 35, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 36, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	11	2026-12-02 09:28:52.144413+00
17	5	POST /schools	db457234-14d9-49ad-9b12-b4004a3fd411	e84da0d66d642ad4e228b8d0055b60e0f88640e9ade2a5b4a4a2562989fb0bdb	{"name": "abc school", "city": "Chittarikkal", "state": "Kerala", "contact_name": "Shobhin Jose", "contact_email": "shobhinjose9562@gmail.com", "contact_phone": "09605931355", "stage": "ESTABLISHMENT", "id": 12, "status": "PROSPECT", "created_at": "2026-12-02T11:11:09.229381Z", "updated_at": "2026-12-02T11:11:09.229381Z"}	12	2026-12-02 11:11:09.229381+00
18	5	POST /schools	2b5cd7c7-125e-4d9f-aa45-336f399e408f	36d9e808285fac38e0b984d0eacc1e3967964c8fb02a7ab49118daafe9767926	{"name": "qwerty school", "city": "Bangalore", "state": "Karnataka", "contact_name": "Shobhin Jose", "contact_email": "shobhinjose9562@gmail.com", "contact_phone": "09605931355", "stage": "ESTABLISHMENT", "id": 13, "status": "PROSPECT", "created_at": "2026-12-02T16:39:49.235819Z", "updated_at": "2026-12-02T16:39:49.235819Z"}	13	2026-12-02 16:39:49.235819+00
19	5	POST /agreements	22b99cfa-f138-411f-ae3e-e29f0a1ced6d	f0728cdcd82aea968bdf83edc15bd8951d4a570ebd7669ea6cac96904ac27b96	{"id": 8, "school_id": 13, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-02", "end_date": "2027-12-02", "renewal_date": "2027-12-01", "status": "DRAFT", "created_by": 5, "approved_by": null, "approved_at": null, "created_at": "2026-12-02T17:00:58.894686Z", "services": [{"id": 37, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 38, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 39, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 40, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 41, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	13	2026-12-02 17:00:58.894686+00
20	4	POST /agreements/8/approve	6880fb9f-85bc-4ed9-b7f7-bdc668db6fff	44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a	{"id": 8, "school_id": 13, "package_id": 3, "package_name": "Demo | Strategic Partnership", "annual_fee": "1000000.00", "pricing_basis": "Annual (INR)", "support_limits": "Agreed milestone reviews and monthly delivery reviews.", "exclusions": "No approval guarantee; third-party fees excluded.", "start_date": "2026-12-02", "end_date": "2027-12-02", "renewal_date": "2027-12-01", "status": "APPROVED", "created_by": 5, "approved_by": 4, "approved_at": "2026-12-02T17:01:46.455600Z", "created_at": "2026-12-02T17:00:58.894686Z", "services": [{"id": 37, "service_id": 2, "service_name": "Demo | Establishment Guidance", "category": "Establishment", "scope": "Coordinate agreed establishment milestones and readiness.", "provider_responsibility": "Review readiness and coordinate guidance.", "school_responsibility": "Provide institutional records and own statutory submissions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 38, "service_id": 3, "service_name": "Demo | Compliance Coordination", "category": "Compliance", "scope": "Track agreed obligations and review supporting records.", "provider_responsibility": "Maintain the calendar and flag missing evidence.", "school_responsibility": "Supply valid records and complete applicable obligations.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 39, "service_id": 4, "service_name": "Demo | Audit Readiness", "category": "Audit", "scope": "Organize supporting records and identify gaps.", "provider_responsibility": "Review evidence completeness and communicate gaps.", "school_responsibility": "Maintain original records and correct gaps.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 40, "service_id": 5, "service_name": "Demo | Parent Engagement", "category": "Engagement", "scope": "Support concern intake and follow-up coordination.", "provider_responsibility": "Coordinate assigned cases and escalations.", "school_responsibility": "Lead school decisions and communicate with parents.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}, {"id": 41, "service_id": 6, "service_name": "Demo | PTA Support", "category": "Engagement", "scope": "Coordinate meeting records and action tracking.", "provider_responsibility": "Maintain agreed action tracker.", "school_responsibility": "Conduct meetings and deliver follow-up actions.", "exclusions": "No statutory approval guarantee or unqualified professional advice."}]}	13	2026-12-02 17:01:46.4556+00
\.


--
-- Data for Name: launch_dependencies; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.launch_dependencies (id, milestone_id, prerequisite_id) FROM stdin;
1	2	1
\.


--
-- Data for Name: launch_milestones; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.launch_milestones (id, agreement_service_id, title, phase, guidance, owner_id, coordinator_id, due_date, is_required, requires_evidence, evidence_requirement, evidence_task_id, status, blocker, progress_note, version, created_by, created_at, completed_at, completed_by) FROM stdin;
1	37	Finalize school establishment roadmap	Establishment planning	Conduct consultation with the promoter to finalize school objectives, proposed affiliation, budget, timeline and responsibilities.	5	5	2026-12-12	t	t	document	15	COMPLETED		Completed the checkpoint	6	5	2026-12-02 17:09:05.91381+00	2026-12-02 18:04:46.214633+00	5
2	37	Review institutional registration records	Institutional setup	Coordinate with the promoter and qualified professionals to identify applicable registration requirements and review supporting records.	5	5	2026-12-04	t	t	Applicable institutional registration records	\N	IN_PROGRESS		Started the initial stage	2	5	2026-12-02 18:09:22.869104+00	\N	\N
\.


--
-- Data for Name: milestones; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.milestones (id, agreement_id, code, title, description, due_date, is_required, status, completed_at, completed_by, completion_note) FROM stdin;
1	1	KICKOFF	Partnership kickoff	Confirm contacts, goals and agreed responsibilities.	2025-12-29	t	COMPLETED	2026-11-30 19:01:30.333599+00	4	Synthetic demo: milestone review completed.
2	1	RECORDS	Collect school records	Collect the agreed baseline information from the school.	2026-01-05	t	COMPLETED	2026-11-30 19:01:30.368563+00	4	Synthetic demo: milestone review completed.
3	1	CALENDAR	Confirm service calendar	Agree applicable activities, owners and deadlines.	2026-01-12	t	COMPLETED	2026-11-30 19:01:30.394321+00	4	Synthetic demo: milestone review completed.
4	1	READINESS	Review delivery readiness	Review outstanding gaps and confirm delivery readiness.	2026-01-25	t	COMPLETED	2026-11-30 19:01:30.416945+00	4	Synthetic demo: milestone review completed.
7	2	CALENDAR	Confirm service calendar	Agree applicable activities, owners and deadlines.	2026-12-06	t	PENDING	\N	\N	\N
8	2	READINESS	Review delivery readiness	Review outstanding gaps and confirm delivery readiness.	2026-12-19	t	PENDING	\N	\N	\N
5	2	KICKOFF	Partnership kickoff	Confirm contacts, goals and agreed responsibilities.	2026-11-22	t	COMPLETED	2026-11-30 19:01:30.924498+00	4	Synthetic demo: milestone review completed.
6	2	RECORDS	Collect school records	Collect the agreed baseline information from the school.	2026-11-29	t	COMPLETED	2026-11-30 19:01:30.944771+00	4	Synthetic demo: milestone review completed.
9	3	KICKOFF	Partnership kickoff	Confirm contacts, goals and agreed responsibilities.	2026-08-06	t	COMPLETED	2026-11-30 19:01:31.378226+00	4	Synthetic demo: milestone review completed.
10	3	RECORDS	Collect school records	Collect the agreed baseline information from the school.	2026-08-13	t	COMPLETED	2026-11-30 19:01:31.410992+00	4	Synthetic demo: milestone review completed.
11	3	CALENDAR	Confirm service calendar	Agree applicable activities, owners and deadlines.	2026-08-20	t	COMPLETED	2026-11-30 19:01:31.439446+00	4	Synthetic demo: milestone review completed.
12	3	READINESS	Review delivery readiness	Review outstanding gaps and confirm delivery readiness.	2026-09-02	t	COMPLETED	2026-11-30 19:01:31.464568+00	4	Synthetic demo: milestone review completed.
13	4	KICKOFF	Partnership kickoff	Confirm contacts, goals and agreed responsibilities.	2026-12-04	t	PENDING	\N	\N	\N
14	4	RECORDS	Collect school records	Collect the agreed baseline information from the school.	2026-12-11	t	PENDING	\N	\N	\N
15	4	CALENDAR	Confirm service calendar	Agree applicable activities, owners and deadlines.	2026-12-18	t	PENDING	\N	\N	\N
16	4	READINESS	Review delivery readiness	Review outstanding gaps and confirm delivery readiness.	2026-12-31	t	PENDING	\N	\N	\N
17	5	KICKOFF	Partnership kickoff	Confirm contacts, goals and agreed responsibilities.	2026-12-04	t	COMPLETED	2026-12-01 13:35:31.696753+00	5	Partnership contacts and responsibilities confirmed.
18	5	RECORDS	Collect school records	Collect the agreed baseline information from the school.	2026-12-11	t	COMPLETED	2026-12-01 13:35:58.791305+00	5	Agreed baseline records collected.
19	5	CALENDAR	Confirm service calendar	Agree applicable activities, owners and deadlines.	2026-12-18	t	COMPLETED	2026-12-01 13:36:11.234+00	5	Service activities and deadlines agreed.
20	5	READINESS	Review delivery readiness	Review outstanding gaps and confirm delivery readiness.	2026-12-31	t	COMPLETED	2026-12-01 13:36:24.612072+00	5	Initial partnership delivery readiness confirmed.
21	7	KICKOFF	Partnership kickoff	Confirm contacts, goals and agreed responsibilities.	2026-12-05	t	COMPLETED	2026-12-02 09:30:50.972997+00	5	.
22	7	RECORDS	Collect school records	Collect the agreed baseline information from the school.	2026-12-12	t	COMPLETED	2026-12-02 09:30:55.334551+00	5	.
23	7	CALENDAR	Confirm service calendar	Agree applicable activities, owners and deadlines.	2026-12-19	t	COMPLETED	2026-12-02 09:30:59.595286+00	5	.
24	7	READINESS	Review delivery readiness	Review outstanding gaps and confirm delivery readiness.	2027-01-01	t	COMPLETED	2026-12-02 09:31:03.682756+00	5	.
25	8	KICKOFF	Partnership kickoff	Confirm contacts, goals and agreed responsibilities.	2026-12-05	t	PENDING	\N	\N	\N
26	8	RECORDS	Collect school records	Collect the agreed baseline information from the school.	2026-12-12	t	PENDING	\N	\N	\N
27	8	CALENDAR	Confirm service calendar	Agree applicable activities, owners and deadlines.	2026-12-19	t	PENDING	\N	\N	\N
28	8	READINESS	Review delivery readiness	Review outstanding gaps and confirm delivery readiness.	2027-01-01	t	PENDING	\N	\N	\N
\.


--
-- Data for Name: package_offerings; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.package_offerings (id, package_id, target_customers, applicable_stages, eligibility_criteria, deliverables, delivery_approach, commercial_notes, updated_by, version, created_at, updated_at) FROM stdin;
1	2	Prospective K-12 school promoters	ESTABLISHMENT	Identified promoter, defined establishment objectives and mutually agreed service scope	Establishment roadmap, readiness assessments, compliance calendar and periodic progress reviews	Consultations, milestone tracking, documentation guidance and compliance coordination	Subject to agreed contractual terms. Statutory approvals are not guaranteed.	4	1	2026-12-02 11:02:12.601151+00	2026-12-02 11:02:12.601151+00
\.


--
-- Data for Name: package_services; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.package_services (id, package_id, service_id) FROM stdin;
2	2	3
3	2	4
4	2	5
5	2	6
6	3	2
7	3	3
8	3	4
9	3	5
10	3	6
11	4	2
12	4	3
13	4	4
14	4	5
15	4	6
16	4	7
\.


--
-- Data for Name: packages; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.packages (id, name, description, annual_fee, pricing_basis, support_limits, exclusions, is_active) FROM stdin;
2	Demo | Core	Illustrative demo-only service package.	700000.00	Annual (INR)	Monthly coordination and agreed review activities.	No approval guarantee; third-party fees excluded.	t
3	Demo | Strategic Partnership	Illustrative demo-only service package.	1000000.00	Annual (INR)	Agreed milestone reviews and monthly delivery reviews.	No approval guarantee; third-party fees excluded.	t
4	Demo | Platinum	Illustrative demo-only service package.	1250000.00	Annual (INR)	Illustrative enhanced coordination; specialist fees separately agreed.	No approval guarantee; third-party fees excluded.	t
\.


--
-- Data for Name: parent_cases; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.parent_cases (id, school_id, title, description, priority, status, created_by, assigned_to, escalated, escalation_reason, resolution, created_at, closed_at) FROM stdin;
1	4	Communication follow-up	Synthetic parent concern for prototype demonstration.	MEDIUM	OPEN	6	\N	f	\N	\N	2026-11-30 19:01:30.6202+00	\N
2	4	Transport information concern	Synthetic parent concern for prototype demonstration.	HIGH	IN_PROGRESS	6	5	t	Requires additional coordination with school leadership.	\N	2026-11-30 19:01:30.637589+00	\N
3	4	Meeting feedback follow-up	Synthetic parent concern for prototype demonstration.	LOW	CLOSED	6	5	f	\N	Synthetic follow-up completed and next steps communicated.	2026-11-30 19:01:30.706027+00	2026-11-30 19:01:30.769789+00
4	4	Repeated school bus delays	Parents have reported recurring transport delays affecting morning attendance.	HIGH	CLOSED	6	5	t	Repeated delays require school leadership review	Transport timings reviewed and corrective measures agreed	2026-12-01 14:17:23.525525+00	2026-12-01 14:22:04.604249+00
5	4	Ragging issues	.	HIGH	CLOSED	6	5	f	\N	..	2026-12-02 09:38:38.834361+00	2026-12-02 09:40:11.250754+00
\.


--
-- Data for Name: pta_actions; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.pta_actions (id, meeting_id, title, assigned_to, due_date, completed, completed_at) FROM stdin;
1	1	Share meeting follow-up	6	2026-12-08	f	\N
3	2	Review transport coordination outcomes	4	2026-12-01	f	\N
2	2	Publish revised parent communication schedule	6	2026-12-01	t	2026-12-02 09:41:53.660451+00
\.


--
-- Data for Name: pta_meetings; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.pta_meetings (id, school_id, title, meeting_date, notes, created_by, created_at) FROM stdin;
1	4	Demo quarterly PTA review	2026-11-29	Synthetic meeting: discussed parent communication and follow-up responsibilities.	6	2026-11-30 19:01:30.785458+00
2	4	Quarterly Parent-Teacher Review	2026-12-01	Discussed school transport, parent communication and examination schedules.	6	2026-12-01 14:24:10.594579+00
\.


--
-- Data for Name: school_discoveries; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.school_discoveries (id, school_id, lead_source, initial_requirements, promoter_objectives, affiliation, infrastructure_readiness, funding_readiness, decision_authority, needs, constraints, scope_fit, capacity_assessment, expectations, decision, decision_reason, follow_up_date, owner_id, updated_by, version, created_at, updated_at) FROM stdin;
1	13	Referral from an existing school partner	Strategic guidance for establishing a new K-12 school in Kannur.	Establish a K-12 school with an initial capacity of 500 students by June 2028	Proposed CBSE affiliation.	Land acquired. Building design completed. Construction is yet to begin.	Initial capital secured. Additional funding planned for infrastructure and operational expenses.	Rajeev Nair, principal promoter and authorized decision maker.	Establishment guidance, launch planning, compliance coordination, documentation support and audit readiness.	Construction timeline, pending approvals and limited experience in school establishment	Requirements align with our Strategic Partnership offering.	Partnership management team available to coordinate the establishment project.	Promoter understands that our company provides advisory and coordination support without guaranteeing statutory approvals	QUALIFIED	Qualified	\N	5	5	2	2026-12-02 16:50:14.779138+00	2026-12-02 16:50:49.571724+00
\.


--
-- Data for Name: school_invitations; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.school_invitations (id, school_id, full_name, email, pending_email, token_hash, status, created_by, created_at, expires_at, accepted_user_id, closed_at) FROM stdin;
1	13	Shobhin Jose	shobhinjose9562@gmail.com	\N	39e1cab7f607756e56716686585191d0ad32a1fff63a000d065b21e225902c16	ACCEPTED	4	2026-12-02 17:44:22.745044+00	2026-12-04 17:44:22.7972+00	7	2026-12-02 17:45:25.019408+00
\.


--
-- Data for Name: school_memberships; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.school_memberships (id, school_id, user_id, created_at) FROM stdin;
1	4	5	2026-11-30 19:01:30.195904+00
2	4	6	2026-11-30 19:01:30.210724+00
3	5	5	2026-11-30 19:01:30.849159+00
4	9	5	2026-12-01 13:20:44.911248+00
5	10	5	2026-12-02 05:11:17.005526+00
6	11	5	2026-12-02 09:26:23.638386+00
7	12	5	2026-12-02 11:11:09.229381+00
8	13	5	2026-12-02 16:39:49.235819+00
9	13	7	2026-12-02 17:45:25.019408+00
\.


--
-- Data for Name: schools; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.schools (id, name, city, state, contact_name, contact_email, contact_phone, stage, status, created_at, updated_at) FROM stdin;
1	Greenfield International	Bengaluru	Karnataka	Demo Contact	contact@example.com	9000000000	ESTABLISHMENT	QUALIFIED	2026-11-30 18:22:57.01238+00	2026-11-30 18:32:28.306259+00
4	Demo | Greenfield International	Bengaluru	Karnataka	Synthetic school contact	meridian.demo.contact0@example.com	\N	OPERATIONAL	ACTIVE	2026-11-30 19:01:30.18267+00	2026-11-30 19:01:30.416945+00
5	Demo | Horizon Academy	Mysuru	Karnataka	Synthetic school contact	meridian.demo.contact1@example.com	\N	ESTABLISHMENT	ONBOARDING	2026-11-30 19:01:30.837252+00	2026-11-30 19:01:30.89615+00
6	Demo | Oakwood Public School	Kochi	Kerala	Synthetic school contact	meridian.demo.contact2@example.com	\N	OPERATIONAL	ACTIVE	2026-11-30 19:01:31.247626+00	2026-11-30 19:01:31.464568+00
8	Demo | Riverstone Academy	Kannur	Kerala	Synthetic school contact	meridian.demo.contact4@example.com	\N	ESTABLISHMENT	PROSPECT	2026-11-30 19:01:31.687293+00	2026-11-30 19:01:31.687293+00
7	Demo | Cedar Valley School	Bengaluru	Karnataka	Synthetic school contact	meridian.demo.contact3@example.com	\N	ESTABLISHMENT	ONBOARDING	2026-11-30 19:01:31.640905+00	2026-12-01 07:21:10.799228+00
9	WestBridge International School	Bengaluru	Karnataka	Thomas James	westbridge@example.com	9876543210	ESTABLISHMENT	ACTIVE	2026-12-01 13:20:44.911248+00	2026-12-01 13:36:24.612072+00
10	Saintgits School	Bangalore	Karnataka	Shobhin	shobhinjose9562@gmail.com	09605931355	OPERATIONAL	QUALIFIED	2026-12-02 05:11:17.005526+00	2026-12-02 05:12:47.047461+00
11	Little flower	Bangalore	Karnataka	Shobhin Jose	shobhinjose9562@gmail.com	09605931355	ESTABLISHMENT	ACTIVE	2026-12-02 09:26:23.638386+00	2026-12-02 09:31:03.682756+00
12	abc school	Chittarikkal	Kerala	Shobhin Jose	shobhinjose9562@gmail.com	09605931355	ESTABLISHMENT	PROSPECT	2026-12-02 11:11:09.229381+00	2026-12-02 11:11:09.229381+00
13	qwerty school	Bangalore	Karnataka	Shobhin Jose	shobhinjose9562@gmail.com	09605931355	ESTABLISHMENT	ONBOARDING	2026-12-02 16:39:49.235819+00	2026-12-02 17:01:46.4556+00
\.


--
-- Data for Name: service_requests; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.service_requests (id, agreement_service_id, title, description, priority, status, created_by, assigned_to, due_date, resolution, created_at, closed_at) FROM stdin;
1	2	Institutional records organization	We require assistance organizing institutional records for our upcoming review.	MEDIUM	CLOSED	6	5	2026-12-03	Conducted an on-site audit readiness review with Greenfield International's admin team, indexed statutory compliance registers (fire, building safety, affiliation, and staff files), and delivered a standardized audit checklist.	2026-12-02 07:00:20.150538+00	2026-12-02 07:03:49.775925+00
\.


--
-- Data for Name: services; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.services (id, name, description, category, provider_responsibility, school_responsibility, exclusions, is_active) FROM stdin;
2	Demo | Establishment Guidance	Coordinate agreed establishment milestones and readiness.	Establishment	Review readiness and coordinate guidance.	Provide institutional records and own statutory submissions.	No statutory approval guarantee or unqualified professional advice.	t
3	Demo | Compliance Coordination	Track agreed obligations and review supporting records.	Compliance	Maintain the calendar and flag missing evidence.	Supply valid records and complete applicable obligations.	No statutory approval guarantee or unqualified professional advice.	t
4	Demo | Audit Readiness	Organize supporting records and identify gaps.	Audit	Review evidence completeness and communicate gaps.	Maintain original records and correct gaps.	No statutory approval guarantee or unqualified professional advice.	t
5	Demo | Parent Engagement	Support concern intake and follow-up coordination.	Engagement	Coordinate assigned cases and escalations.	Lead school decisions and communicate with parents.	No statutory approval guarantee or unqualified professional advice.	t
6	Demo | PTA Support	Coordinate meeting records and action tracking.	Engagement	Maintain agreed action tracker.	Conduct meetings and deliver follow-up actions.	No statutory approval guarantee or unqualified professional advice.	t
7	Demo | Specialist Referral	Coordinate referral to appropriately qualified providers.	Professional	Facilitate referrals only.	Engage qualified advisors and approve advice separately.	No statutory approval guarantee or unqualified professional advice.	t
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: meridian
--

COPY public.users (id, full_name, email, hashed_password, role, is_active, created_at) FROM stdin;
1	Meridian Administrator	admin@meridian.example	$argon2id$v=19$m=65536,t=3,p=4$d0I8H0NBNY6dxLuKGZ2yKw$pxNbhhM6t7Qr8eRtNUfAMpVxvpiWF/v9SrCBDmirqCg	ADMIN	t	2026-11-30 17:14:23.440866+00
2	Partnership Manager	manager@example.com	$argon2id$v=19$m=65536,t=3,p=4$yV/bElxbQdU9guTPppTr1g$0aeXAEIQf45Z0NQPQ7CUw+XR/yeajF40LkZzuu8BQEo	MANAGER	t	2026-11-30 17:49:38.359318+00
3	School Administrator	school@example.com	$argon2id$v=19$m=65536,t=3,p=4$D60T27ToUrbzl2q3MsQChA$sErYSehX5LIvQEHn8RalwB+uqIW9vbDfeXn/KD7W+pw	SCHOOL_ADMIN	t	2026-11-30 17:50:07.728514+00
4	Meridian Demo Administrator	meridian.demo.admin@example.com	$argon2id$v=19$m=65536,t=3,p=4$GJqxOEJEhlSJ2SXDmwin9w$Fz3QpK/ji1ALGc9C6clvLjajVzuqUw4coIza9+OT+qE	ADMIN	t	2026-11-30 19:01:29.793221+00
5	Meridian Demo Manager	meridian.demo.manager@example.com	$argon2id$v=19$m=65536,t=3,p=4$hwRUDzhu6PL8g7ntKwE+jQ$qdXWMG2RRuQOfsxs41dAXyzDsAs4wVbk1qMZvAaNLY4	MANAGER	t	2026-11-30 19:01:29.895046+00
6	Meridian Demo School Admin	meridian.demo.school@example.com	$argon2id$v=19$m=65536,t=3,p=4$opYzUJh63BPSE1fr8GKF5g$UGiv2EWUoSJWu1a9XIFJsuJa1yMefBWQ1SiXBls8V/w	SCHOOL_ADMIN	t	2026-11-30 19:01:29.985148+00
7	Shobhin Jose	shobhinjose9562@gmail.com	$argon2id$v=19$m=65536,t=3,p=4$1ao+XFdlqFXJ/K6RT5+30Q$2ignslG1WRYWQExe41ZHU28ptoYSUosugqW4EfvZLUE	SCHOOL_ADMIN	t	2026-12-02 17:45:25.019408+00
\.


--
-- Name: agreement_services_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.agreement_services_id_seq', 41, true);


--
-- Name: agreements_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.agreements_id_seq', 8, true);


--
-- Name: audit_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.audit_logs_id_seq', 171, true);


--
-- Name: compliance_tasks_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.compliance_tasks_id_seq', 15, true);


--
-- Name: evidence_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.evidence_id_seq', 11, true);


--
-- Name: idempotency_keys_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.idempotency_keys_id_seq', 20, true);


--
-- Name: launch_dependencies_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.launch_dependencies_id_seq', 1, true);


--
-- Name: launch_milestones_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.launch_milestones_id_seq', 2, true);


--
-- Name: milestones_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.milestones_id_seq', 28, true);


--
-- Name: package_offerings_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.package_offerings_id_seq', 1, true);


--
-- Name: package_services_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.package_services_id_seq', 16, true);


--
-- Name: packages_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.packages_id_seq', 4, true);


--
-- Name: parent_cases_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.parent_cases_id_seq', 5, true);


--
-- Name: pta_actions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.pta_actions_id_seq', 3, true);


--
-- Name: pta_meetings_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.pta_meetings_id_seq', 2, true);


--
-- Name: school_discoveries_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.school_discoveries_id_seq', 1, true);


--
-- Name: school_invitations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.school_invitations_id_seq', 1, true);


--
-- Name: school_memberships_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.school_memberships_id_seq', 9, true);


--
-- Name: schools_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.schools_id_seq', 13, true);


--
-- Name: service_requests_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.service_requests_id_seq', 1, true);


--
-- Name: services_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.services_id_seq', 7, true);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: meridian
--

SELECT pg_catalog.setval('public.users_id_seq', 7, true);


--
-- Name: agreement_services agreement_services_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreement_services
    ADD CONSTRAINT agreement_services_pkey PRIMARY KEY (id);


--
-- Name: agreements agreements_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreements
    ADD CONSTRAINT agreements_pkey PRIMARY KEY (id);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);


--
-- Name: compliance_tasks compliance_tasks_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.compliance_tasks
    ADD CONSTRAINT compliance_tasks_pkey PRIMARY KEY (id);


--
-- Name: evidence evidence_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.evidence
    ADD CONSTRAINT evidence_pkey PRIMARY KEY (id);


--
-- Name: idempotency_keys idempotency_keys_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.idempotency_keys
    ADD CONSTRAINT idempotency_keys_pkey PRIMARY KEY (id);


--
-- Name: launch_dependencies launch_dependencies_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_dependencies
    ADD CONSTRAINT launch_dependencies_pkey PRIMARY KEY (id);


--
-- Name: launch_milestones launch_milestones_evidence_task_id_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones
    ADD CONSTRAINT launch_milestones_evidence_task_id_key UNIQUE (evidence_task_id);


--
-- Name: launch_milestones launch_milestones_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones
    ADD CONSTRAINT launch_milestones_pkey PRIMARY KEY (id);


--
-- Name: milestones milestones_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.milestones
    ADD CONSTRAINT milestones_pkey PRIMARY KEY (id);


--
-- Name: package_offerings package_offerings_package_id_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_offerings
    ADD CONSTRAINT package_offerings_package_id_key UNIQUE (package_id);


--
-- Name: package_offerings package_offerings_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_offerings
    ADD CONSTRAINT package_offerings_pkey PRIMARY KEY (id);


--
-- Name: package_services package_services_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_services
    ADD CONSTRAINT package_services_pkey PRIMARY KEY (id);


--
-- Name: packages packages_name_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.packages
    ADD CONSTRAINT packages_name_key UNIQUE (name);


--
-- Name: packages packages_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.packages
    ADD CONSTRAINT packages_pkey PRIMARY KEY (id);


--
-- Name: parent_cases parent_cases_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.parent_cases
    ADD CONSTRAINT parent_cases_pkey PRIMARY KEY (id);


--
-- Name: pta_actions pta_actions_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.pta_actions
    ADD CONSTRAINT pta_actions_pkey PRIMARY KEY (id);


--
-- Name: pta_meetings pta_meetings_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.pta_meetings
    ADD CONSTRAINT pta_meetings_pkey PRIMARY KEY (id);


--
-- Name: school_discoveries school_discoveries_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_discoveries
    ADD CONSTRAINT school_discoveries_pkey PRIMARY KEY (id);


--
-- Name: school_discoveries school_discoveries_school_id_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_discoveries
    ADD CONSTRAINT school_discoveries_school_id_key UNIQUE (school_id);


--
-- Name: school_invitations school_invitations_pending_email_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_invitations
    ADD CONSTRAINT school_invitations_pending_email_key UNIQUE (pending_email);


--
-- Name: school_invitations school_invitations_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_invitations
    ADD CONSTRAINT school_invitations_pkey PRIMARY KEY (id);


--
-- Name: school_invitations school_invitations_token_hash_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_invitations
    ADD CONSTRAINT school_invitations_token_hash_key UNIQUE (token_hash);


--
-- Name: school_memberships school_memberships_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_memberships
    ADD CONSTRAINT school_memberships_pkey PRIMARY KEY (id);


--
-- Name: schools schools_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.schools
    ADD CONSTRAINT schools_pkey PRIMARY KEY (id);


--
-- Name: service_requests service_requests_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.service_requests
    ADD CONSTRAINT service_requests_pkey PRIMARY KEY (id);


--
-- Name: services services_name_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.services
    ADD CONSTRAINT services_name_key UNIQUE (name);


--
-- Name: services services_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.services
    ADD CONSTRAINT services_pkey PRIMARY KEY (id);


--
-- Name: milestones uq_agreement_milestone; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.milestones
    ADD CONSTRAINT uq_agreement_milestone UNIQUE (agreement_id, code);


--
-- Name: agreement_services uq_agreement_service; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreement_services
    ADD CONSTRAINT uq_agreement_service UNIQUE (agreement_id, service_id);


--
-- Name: idempotency_keys uq_idempotency_actor_route_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.idempotency_keys
    ADD CONSTRAINT uq_idempotency_actor_route_key UNIQUE (actor_id, route, key);


--
-- Name: launch_dependencies uq_launch_dependency; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_dependencies
    ADD CONSTRAINT uq_launch_dependency UNIQUE (milestone_id, prerequisite_id);


--
-- Name: package_services uq_package_service; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_services
    ADD CONSTRAINT uq_package_service UNIQUE (package_id, service_id);


--
-- Name: school_memberships uq_school_membership; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_memberships
    ADD CONSTRAINT uq_school_membership UNIQUE (school_id, user_id);


--
-- Name: users users_email_key; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: ix_agreement_services_agreement_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_agreement_services_agreement_id ON public.agreement_services USING btree (agreement_id);


--
-- Name: ix_agreements_renewal_date; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_agreements_renewal_date ON public.agreements USING btree (renewal_date);


--
-- Name: ix_agreements_school_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_agreements_school_id ON public.agreements USING btree (school_id);


--
-- Name: ix_audit_logs_school_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_audit_logs_school_id ON public.audit_logs USING btree (school_id);


--
-- Name: ix_compliance_tasks_agreement_service_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_compliance_tasks_agreement_service_id ON public.compliance_tasks USING btree (agreement_service_id);


--
-- Name: ix_compliance_tasks_due_date; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_compliance_tasks_due_date ON public.compliance_tasks USING btree (due_date);


--
-- Name: ix_evidence_task_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_evidence_task_id ON public.evidence USING btree (task_id);


--
-- Name: ix_launch_dependencies_milestone_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_launch_dependencies_milestone_id ON public.launch_dependencies USING btree (milestone_id);


--
-- Name: ix_launch_milestones_agreement_service_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_launch_milestones_agreement_service_id ON public.launch_milestones USING btree (agreement_service_id);


--
-- Name: ix_milestones_agreement_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_milestones_agreement_id ON public.milestones USING btree (agreement_id);


--
-- Name: ix_package_services_service_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_package_services_service_id ON public.package_services USING btree (service_id);


--
-- Name: ix_parent_cases_school_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_parent_cases_school_id ON public.parent_cases USING btree (school_id);


--
-- Name: ix_pta_actions_meeting_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_pta_actions_meeting_id ON public.pta_actions USING btree (meeting_id);


--
-- Name: ix_pta_meetings_school_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_pta_meetings_school_id ON public.pta_meetings USING btree (school_id);


--
-- Name: ix_school_invitations_school_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_school_invitations_school_id ON public.school_invitations USING btree (school_id);


--
-- Name: ix_school_memberships_user_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_school_memberships_user_id ON public.school_memberships USING btree (user_id);


--
-- Name: ix_service_requests_agreement_service_id; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_service_requests_agreement_service_id ON public.service_requests USING btree (agreement_service_id);


--
-- Name: ix_service_requests_status; Type: INDEX; Schema: public; Owner: meridian
--

CREATE INDEX ix_service_requests_status ON public.service_requests USING btree (status);


--
-- Name: agreement_services agreement_services_agreement_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreement_services
    ADD CONSTRAINT agreement_services_agreement_id_fkey FOREIGN KEY (agreement_id) REFERENCES public.agreements(id);


--
-- Name: agreement_services agreement_services_service_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreement_services
    ADD CONSTRAINT agreement_services_service_id_fkey FOREIGN KEY (service_id) REFERENCES public.services(id);


--
-- Name: agreements agreements_approved_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreements
    ADD CONSTRAINT agreements_approved_by_fkey FOREIGN KEY (approved_by) REFERENCES public.users(id);


--
-- Name: agreements agreements_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreements
    ADD CONSTRAINT agreements_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: agreements agreements_package_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreements
    ADD CONSTRAINT agreements_package_id_fkey FOREIGN KEY (package_id) REFERENCES public.packages(id);


--
-- Name: agreements agreements_school_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.agreements
    ADD CONSTRAINT agreements_school_id_fkey FOREIGN KEY (school_id) REFERENCES public.schools(id);


--
-- Name: audit_logs audit_logs_actor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES public.users(id);


--
-- Name: audit_logs audit_logs_school_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_school_id_fkey FOREIGN KEY (school_id) REFERENCES public.schools(id);


--
-- Name: compliance_tasks compliance_tasks_agreement_service_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.compliance_tasks
    ADD CONSTRAINT compliance_tasks_agreement_service_id_fkey FOREIGN KEY (agreement_service_id) REFERENCES public.agreement_services(id);


--
-- Name: compliance_tasks compliance_tasks_assigned_to_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.compliance_tasks
    ADD CONSTRAINT compliance_tasks_assigned_to_fkey FOREIGN KEY (assigned_to) REFERENCES public.users(id);


--
-- Name: evidence evidence_reviewed_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.evidence
    ADD CONSTRAINT evidence_reviewed_by_fkey FOREIGN KEY (reviewed_by) REFERENCES public.users(id);


--
-- Name: evidence evidence_task_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.evidence
    ADD CONSTRAINT evidence_task_id_fkey FOREIGN KEY (task_id) REFERENCES public.compliance_tasks(id);


--
-- Name: evidence evidence_uploaded_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.evidence
    ADD CONSTRAINT evidence_uploaded_by_fkey FOREIGN KEY (uploaded_by) REFERENCES public.users(id);


--
-- Name: idempotency_keys idempotency_keys_actor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.idempotency_keys
    ADD CONSTRAINT idempotency_keys_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES public.users(id);


--
-- Name: idempotency_keys idempotency_keys_school_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.idempotency_keys
    ADD CONSTRAINT idempotency_keys_school_id_fkey FOREIGN KEY (school_id) REFERENCES public.schools(id);


--
-- Name: launch_dependencies launch_dependencies_milestone_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_dependencies
    ADD CONSTRAINT launch_dependencies_milestone_id_fkey FOREIGN KEY (milestone_id) REFERENCES public.launch_milestones(id);


--
-- Name: launch_dependencies launch_dependencies_prerequisite_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_dependencies
    ADD CONSTRAINT launch_dependencies_prerequisite_id_fkey FOREIGN KEY (prerequisite_id) REFERENCES public.launch_milestones(id);


--
-- Name: launch_milestones launch_milestones_agreement_service_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones
    ADD CONSTRAINT launch_milestones_agreement_service_id_fkey FOREIGN KEY (agreement_service_id) REFERENCES public.agreement_services(id);


--
-- Name: launch_milestones launch_milestones_completed_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones
    ADD CONSTRAINT launch_milestones_completed_by_fkey FOREIGN KEY (completed_by) REFERENCES public.users(id);


--
-- Name: launch_milestones launch_milestones_coordinator_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones
    ADD CONSTRAINT launch_milestones_coordinator_id_fkey FOREIGN KEY (coordinator_id) REFERENCES public.users(id);


--
-- Name: launch_milestones launch_milestones_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones
    ADD CONSTRAINT launch_milestones_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: launch_milestones launch_milestones_evidence_task_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones
    ADD CONSTRAINT launch_milestones_evidence_task_id_fkey FOREIGN KEY (evidence_task_id) REFERENCES public.compliance_tasks(id);


--
-- Name: launch_milestones launch_milestones_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.launch_milestones
    ADD CONSTRAINT launch_milestones_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id);


--
-- Name: milestones milestones_agreement_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.milestones
    ADD CONSTRAINT milestones_agreement_id_fkey FOREIGN KEY (agreement_id) REFERENCES public.agreements(id);


--
-- Name: milestones milestones_completed_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.milestones
    ADD CONSTRAINT milestones_completed_by_fkey FOREIGN KEY (completed_by) REFERENCES public.users(id);


--
-- Name: package_offerings package_offerings_package_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_offerings
    ADD CONSTRAINT package_offerings_package_id_fkey FOREIGN KEY (package_id) REFERENCES public.packages(id);


--
-- Name: package_offerings package_offerings_updated_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_offerings
    ADD CONSTRAINT package_offerings_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES public.users(id);


--
-- Name: package_services package_services_package_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_services
    ADD CONSTRAINT package_services_package_id_fkey FOREIGN KEY (package_id) REFERENCES public.packages(id);


--
-- Name: package_services package_services_service_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.package_services
    ADD CONSTRAINT package_services_service_id_fkey FOREIGN KEY (service_id) REFERENCES public.services(id);


--
-- Name: parent_cases parent_cases_assigned_to_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.parent_cases
    ADD CONSTRAINT parent_cases_assigned_to_fkey FOREIGN KEY (assigned_to) REFERENCES public.users(id);


--
-- Name: parent_cases parent_cases_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.parent_cases
    ADD CONSTRAINT parent_cases_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: parent_cases parent_cases_school_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.parent_cases
    ADD CONSTRAINT parent_cases_school_id_fkey FOREIGN KEY (school_id) REFERENCES public.schools(id);


--
-- Name: pta_actions pta_actions_assigned_to_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.pta_actions
    ADD CONSTRAINT pta_actions_assigned_to_fkey FOREIGN KEY (assigned_to) REFERENCES public.users(id);


--
-- Name: pta_actions pta_actions_meeting_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.pta_actions
    ADD CONSTRAINT pta_actions_meeting_id_fkey FOREIGN KEY (meeting_id) REFERENCES public.pta_meetings(id);


--
-- Name: pta_meetings pta_meetings_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.pta_meetings
    ADD CONSTRAINT pta_meetings_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: pta_meetings pta_meetings_school_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.pta_meetings
    ADD CONSTRAINT pta_meetings_school_id_fkey FOREIGN KEY (school_id) REFERENCES public.schools(id);


--
-- Name: school_discoveries school_discoveries_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_discoveries
    ADD CONSTRAINT school_discoveries_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id);


--
-- Name: school_discoveries school_discoveries_school_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_discoveries
    ADD CONSTRAINT school_discoveries_school_id_fkey FOREIGN KEY (school_id) REFERENCES public.schools(id);


--
-- Name: school_discoveries school_discoveries_updated_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_discoveries
    ADD CONSTRAINT school_discoveries_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES public.users(id);


--
-- Name: school_invitations school_invitations_accepted_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_invitations
    ADD CONSTRAINT school_invitations_accepted_user_id_fkey FOREIGN KEY (accepted_user_id) REFERENCES public.users(id);


--
-- Name: school_invitations school_invitations_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_invitations
    ADD CONSTRAINT school_invitations_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: school_invitations school_invitations_school_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_invitations
    ADD CONSTRAINT school_invitations_school_id_fkey FOREIGN KEY (school_id) REFERENCES public.schools(id);


--
-- Name: school_memberships school_memberships_school_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_memberships
    ADD CONSTRAINT school_memberships_school_id_fkey FOREIGN KEY (school_id) REFERENCES public.schools(id);


--
-- Name: school_memberships school_memberships_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.school_memberships
    ADD CONSTRAINT school_memberships_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: service_requests service_requests_agreement_service_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.service_requests
    ADD CONSTRAINT service_requests_agreement_service_id_fkey FOREIGN KEY (agreement_service_id) REFERENCES public.agreement_services(id);


--
-- Name: service_requests service_requests_assigned_to_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.service_requests
    ADD CONSTRAINT service_requests_assigned_to_fkey FOREIGN KEY (assigned_to) REFERENCES public.users(id);


--
-- Name: service_requests service_requests_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: meridian
--

ALTER TABLE ONLY public.service_requests
    ADD CONSTRAINT service_requests_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- PostgreSQL database dump complete
--

\unrestrict oVHYQyO7IulwlSzDLDzdGKhXczHr3FxRH9UoCnPBq3zRv5Jb43tGbERkuksCjYl

