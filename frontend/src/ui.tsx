import { displayName } from './components/display';
import { useEffect, useState, useRef, type ReactNode, type FormEvent } from 'react';
import { Api, ApiError } from './api';
import type { School, User, Assignee, Member } from './types';
export type Context = {
    api: Api;
    user: User;
    revision: number;
    changed: () => void;
    notify: (s: string) => void;
};
export const label = (s: string) => s.toLowerCase().replaceAll('_', ' ').replace(/^./, c => c.toUpperCase());
export const roleName = (r: string) => (({ ADMIN: 'Administrator', MANAGER: 'Partnership manager', SCHOOL_ADMIN: 'School administrator' } as Record<string, string>)[r] || label(r));
export const money = (n: string | number) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 }).format(Number(n));
export const dateLabel = (d: string) => new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(d.slice(0, 10) + 'T00:00:00'));
export const today = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
export const provider = (u: User) => u.role !== 'SCHOOL_ADMIN';
export const errorText = (e: unknown) => e instanceof Error ? (e instanceof TypeError ? 'Could not reach the Meridian API. Check the backend and try again.' : e.message) : 'Request failed.';
export function useData<T>(load: (signal: AbortSignal) => Promise<T>, deps: readonly unknown[]) {
    const [data, setData] = useState<T | null>(null);
    const [error, setError] = useState('');
    const [retry, setRetry] = useState(0);
    const [loading, setLoading] = useState(true);
    useEffect(() => {
        const ac = new AbortController();
        setLoading(true);
        setError('');
        setData(null);
        load(ac.signal).then(d => {
            if (!ac.signal.aborted)
                setData(d);
        }).catch(e => {
            if (!ac.signal.aborted)
                setError(errorText(e));
        }).finally(() => {
            if (!ac.signal.aborted)
                setLoading(false);
        });
        return () => ac.abort();
    }, [...deps, retry]);
    return { data, error, loading, retry: () => setRetry(n => n + 1) };
}
export function Load<T>({ resource, children }: {
    resource: ReturnType<typeof useData<T>>;
    children: (data: T) => ReactNode;
}) {
    if (resource.error)
        return <div className="notice error" role="alert">{resource.error} <button className="secondary" onClick={resource.retry}>Retry</button></div>;
    if (resource.loading || resource.data === null)
        return <div className="empty" role="status">Loading records…</div>;
    return <>{children(resource.data)}</>;
}
export function Heading({ title, description, action }: {
    title: string;
    description: string;
    action?: ReactNode;
}) {
    return <div className="heading">
        <div>
            <h1>{title}</h1>
            <p>{description}</p>
        </div>
        {action}
    </div>;
}
export function Panel({ title, children, action, id }: {
    title?: string;
    children: ReactNode;
    action?: ReactNode;
    id?: string;
}) {
    return <section id={id} className="panel">
        {(title || action) && <div className="panel-head">
            <h2>{title}</h2>
            {action}
        </div>}
        {children}
    </section>;
}
export function Status({ value }: {
    value: string;
}) {
    return <span className={`status ${['APPROVED', 'ACTIVE', 'COMPLETED', 'RESOLVED', 'CLOSED'].includes(value) ? 'good' : ['OVERDUE', 'REJECTED', 'HIGH', 'ESCALATED'].includes(value) ? 'bad' : ['ONBOARDING', 'UNDER_REVIEW', 'IN_PROGRESS', 'ASSIGNED', 'QUALIFIED'].includes(value) ? 'progress' : ''}`}>{label(value)}</span>;
}
export function Empty({ children }: {
    children: ReactNode;
}) {
    return <div className="empty">{children}</div>;
}
export function Field({ name, title, type = 'text', initial, required = true, maxLength, min, max, step }: {
    name: string;
    title: string;
    type?: string;
    initial?: string | number;
    required?: boolean;
    maxLength?: number;
    min?: string | number;
    max?: string | number;
    step?: string;
}) {
    return <label className="field">
        <span>
            {title}
            {!required && <small> · optional</small>}
        </span>
        <input
            name={name}
            type={type}
            defaultValue={initial}
            required={required}
            maxLength={maxLength}
            min={min}
            max={max}
            step={step}
        />
    </label>;
}
export function Area({ name, title, initial, required = true }: {
    name: string;
    title: string;
    initial?: string;
    required?: boolean;
}) {
    return <label className="field">
        <span>
            {title}
            {!required && <small> · optional</small>}
        </span>
        <textarea name={name} defaultValue={initial} required={required} maxLength={4000} rows={3} />
    </label>;
}
export type Option = {
    value: string | number;
    label: string;
};
export function Select({ name, title, options, initial, onChange, required = true, value }: {
    name: string;
    title: string;
    options: Option[];
    initial?: string | number;
    onChange?: (value: string) => void;
    required?: boolean;
    value?: string | number;
}) {
    return <label className="field">
        <span>{title}</span>
        <select
            name={name}
            {...(value !== undefined ? { value } : { defaultValue: initial ?? '' })}
            onChange={e => onChange?.(e.target.value)}
            required={required}
        >
            <option value="" disabled={required}>{required ? 'Select ' + title.toLowerCase() : 'All'}</option>
            {options.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
    </label>;
}
export const opts = (a: string[]) => a.map(value => ({ value, label: label(value) }));
export const schoolOpts = (a: School[]) => a.map(s => ({ value: s.id, label: displayName(s.name) }));
export const str = (f: FormData, k: string) => String(f.get(k) || '').trim();
export const num = (f: FormData, k: string) => Number(str(f, k));
export const optional = (f: FormData, k: string) => str(f, k) || undefined;
export const fields = (f: FormData, keys: string[]) => Object.fromEntries(keys.map(k => [k, str(f, k)]));
export type ActionSpec = {
    title: string;
    description?: string;
    submit?: string;
    content?: ReactNode;
    run: (f: FormData, key: string) => Promise<unknown>;
    success: string;
};
export function Modal({ spec, close, ctx }: {
    spec: ActionSpec;
    close: () => void;
    ctx: Context;
}) {
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const pending = useRef(false);
    const key = useRef(crypto.randomUUID());
    const dialog = useRef<HTMLDialogElement>(null);
    useEffect(() => {
        dialog.current?.showModal();
    }, []);
    async function submit(e: FormEvent<HTMLFormElement>) {
        e.preventDefault();
        if (pending.current)
            return;
        pending.current = true;
        setBusy(true);
        setError('');
        try {
            await spec.run(new FormData(e.currentTarget), key.current);
            ctx.changed();
            ctx.notify(spec.success);
            close();
        }
        catch (e) {
            setError(errorText(e));
            if (e instanceof ApiError && e.status < 500)
                key.current = crypto.randomUUID();
        }
        finally {
            pending.current = false;
            setBusy(false);
        }
    }
    return <dialog
        ref={dialog}
        className="modal"
        onCancel={e => {
            e.preventDefault();
            if (!busy)
                close();
        }}
    >
        <form onSubmit={submit}>
            <div className="modal-head">
                <h2>{spec.title}</h2>
                <button type="button" className="icon-btn" aria-label="Close dialog" disabled={busy} onClick={close}>×</button>
            </div>
            {spec.description && <p>{spec.description}</p>}
            {error && <div className="notice error" role="alert">{error}</div>}
            <fieldset disabled={busy}>{spec.content}</fieldset>
            <footer className="actions">
                <button type="button" className="secondary" disabled={busy} onClick={close}>Cancel</button>
                <button disabled={busy}>{busy ? 'Saving…' : spec.submit || 'Save'}</button>
            </footer>
        </form>
    </dialog>;
}
export function useModal(ctx: Context) {
    const [spec, setSpec] = useState<ActionSpec | null>(null);
    return { open: setSpec, element: spec ? <Modal spec={spec} close={() => setSpec(null)} ctx={ctx} /> : null };
}
export function SchoolFilter({ schools, value, onChange }: {
    schools: School[];
    value: string;
    onChange: (s: string) => void;
}) {
    return <Select
        name="school_filter"
        title="School"
        options={schoolOpts(schools)}
        required={false}
        value={value}
        onChange={onChange}
    />;
}
export function AssigneeField({ ctx, schoolId, providerOnly = false }: {
    ctx: Context;
    schoolId: number;
    providerOnly?: boolean;
}) {
    const r = useData(async (signal) => {
        if (ctx.user.role !== 'ADMIN')
            return [ctx.user];
        if (!schoolId)
            return [ctx.user];
        const [users, members] = await Promise.all([ctx.api.get<Assignee[]>('/schools/assignees', signal), ctx.api.get<Member[]>(`/schools/${schoolId}/memberships`, signal)]);
        return [ctx.user, ...users.filter(u => members.some(m => m.user_id === u.id) && (!providerOnly || u.role === 'MANAGER'))];
    }, [ctx.api, schoolId, ctx.revision, providerOnly]);
    return <Load resource={r}>
        {users => <>
            <Select
                name="assigned_to"
                title="Assignee"
                options={users.map(u => ({ value: u.id, label: `${u.full_name} · ${roleName(u.role)}` }))}
                initial={ctx.user.id}
            />
            {ctx.user.role !== 'ADMIN' && <small className="muted">Your account is available for self-assignment. Administrators can select other school members.</small>}
        </>}
    </Load>;
}
export function SchoolPickerAssignee({ ctx, schools, providerOnly = false }: {
    ctx: Context;
    schools: School[];
    providerOnly?: boolean;
}) {
    const [school, setSchool] = useState('');
    return <>
        <Select name="school_id" title="School" options={schoolOpts(schools)} value={school} onChange={setSchool} />
        {school && <AssigneeField ctx={ctx} schoolId={Number(school)} providerOnly={providerOnly} />}
    </>;
}
export function param(name: string): string {
    return new URLSearchParams(location.hash.split("?")[1] || "").get(name) || "";
}
export function useReveal(selected: number | null, ready: boolean, id: string) {
    useEffect(() => {
        if (selected !== null && ready) {
            const frame = requestAnimationFrame(() => document.getElementById(id)?.scrollIntoView({ block: "start", behavior: "auto" }));
            return () => cancelAnimationFrame(frame);
        }
    }, [selected, ready, id]);
}
