import { documentRequest } from '../components/DocumentRequest';
import { evidenceUpload } from '../components/EvidenceUpload';
import { displayName } from '../components/display';
import { useState } from 'react';
import type { School, Agreement, Task, Evidence } from '../types';
import { type Context, useData, Load, Heading, Panel, Empty, Status, Field, Area, Select, SchoolFilter, opts, provider, dateLabel, today, str, num, useModal, AssigneeField, errorText, param, useReveal } from '../ui';
function TaskFields({ ctx, agreements, schools }: {
    ctx: Context;
    agreements: Agreement[];
    schools: School[];
}) {
    const [service, setService] = useState('');
    const a = agreements.find(a => a.services.some(s => s.id === Number(service)));
    return <>
        <Select
            name="agreement_service_id"
            title="Contracted service"
            options={agreements.flatMap(a => a.services.map(s => ({ value: s.id, label: `${displayName(schools.find(k => k.id === a.school_id)?.name || `School #${a.school_id}`)} · ${displayName(s.service_name)}` })))}
            value={service}
            onChange={setService}
        />
        <Field name="title" title="Task title" maxLength={150} />
        <Area name="description" title="Obligation / instructions" />
        <div key={service}>
            <Field
                name="due_date"
                title="Due date"
                type="date"
                min={a?.start_date}
                max={a?.end_date}
                initial={a && today() < a.start_date ? a.start_date : a && today() > a.end_date ? a.end_date : today()}
            />
            {a && <AssigneeField ctx={ctx} schoolId={a.school_id} />}
        </div>
        <label className="check"><input name="requires_evidence" type="checkbox" defaultChecked /> Evidence required for completion</label>
    </>;
}
function Calendar({ tasks, month, setMonth, onPick }: {
    tasks: Task[];
    month: string;
    setMonth: (s: string) => void;
    onPick: (id: number) => void;
}) {
    const [y, m] = month.split('-').map(Number);
    const first = new Date(y, m - 1, 1);
    const count = new Date(y, m, 0).getDate();
    const offset = (first.getDay() + 6) % 7;
    const move = (n: number) => {
        const d = new Date(y, m - 1 + n, 1);
        setMonth(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`);
    };
    return <Panel title="Compliance calendar" action={<div className="actions">
        <button className="secondary" aria-label="Previous month" onClick={() => move(-1)}>‹</button>
        <b>{first.toLocaleDateString('en-IN', { month: 'long', year: 'numeric' })}</b>
        <button className="secondary" aria-label="Next month" onClick={() => move(1)}>›</button>
    </div>}>
        <div className="calendar">
            {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map(d => <div className="day-head" key={d}>{d}</div>)}
            {Array.from({ length: Math.ceil((offset + count) / 7) * 7 }, (_, i) => {
                const d = i - offset + 1;
                const date = `${month}-${String(d).padStart(2, '0')}`;
                const items = tasks.filter(t => t.due_date === date);
                return <div className={`day ${d < 1 || d > count ? 'outside' : ''} ${date === today() ? 'current' : ''}`} key={i}>
                    {d >= 1 && d <= count && <>
                        <b>{d}</b>
                        {items.map(t => <button
                            key={t.id}
                            className={`calendar-task ${t.is_overdue ? 'overdue' : t.status === 'COMPLETED' ? 'complete' : ''}`}
                            title={t.title}
                            onClick={() => onPick(t.id)}
                        >
                            <span>{t.title}</span>
                            <span className="mobile-task">{t.status === 'COMPLETED' ? 'Done' : 'Task'}</span>
                        </button>)}
                    </>}
                </div>;
            })}
        </div>
        <p className="muted">Select a task to inspect its obligations and evidence. Deadlines come from the API.</p>
    </Panel>;
}
export function Compliance({ ctx }: {
    ctx: Context;
}) {
    const [school, setSchool] = useState('');
    const [status, setStatus] = useState('');
    const [overdue, setOverdue] = useState(false);
    const [selected, setSelected] = useState<number | null>(() => Number(param("task")) || null);
    const [month, setMonth] = useState(today().slice(0, 7));
    const [downloadError, setDownloadError] = useState('');
    const [downloading, setDownloading] = useState<number | null>(null);
    const modal = useModal(ctx);
    const r = useData(async (s) => {
        const [schools, agreements, tasks, evidence] = await Promise.all([ctx.api.paged<School>('/schools', s), ctx.api.get<Agreement[]>('/agreements', s), ctx.api.get<Task[]>('/compliance/tasks', s), ctx.api.get<Evidence[]>('/evidence', s)]);
        return { schools, agreements, tasks, evidence };
    }, [ctx.api, ctx.revision]);
    useReveal(selected, !r.loading && r.data !== null, "task-detail");
    async function download(e: Evidence) {
        setDownloading(e.id);
        setDownloadError('');
        try {
            await ctx.api.download(`/evidence/${e.id}/download`, e.original_filename);
            ctx.notify('Evidence download started.');
        }
        catch (e) {
            setDownloadError(errorText(e));
        }
        finally {
            setDownloading(null);
        }
    }
    return <>
        <Heading
            title="Compliance & evidence"
            description="Monitor agreed deadlines, submit supporting records and review evidence."
            action={provider(ctx.user) && <button disabled={r.loading || !r.data} onClick={() => {
                if (r.data)
                    modal.open(documentRequest(ctx, r.data.schools, r.data.agreements, task => {
                        setSchool('');
                        setStatus('');
                        setOverdue(false);
                        setSelected(task.id);
                        setMonth(task.due_date.slice(0, 7));
                    }));
            }}>+ Request document</button>}
        />
        <Load resource={r}>
            {({ schools, agreements, tasks, evidence }) => {
                const valid = agreements.filter(a => a.status === 'APPROVED' && a.services.length && schools.some(s => s.id === a.school_id && ['ACTIVE', 'ONBOARDING'].includes(s.status)));
                const filtered = tasks.filter(t => (!school || t.school_id === Number(school)) && (!status || t.status === status) && (!overdue || t.is_overdue));
                const t = tasks.find(t => t.id === selected);
                const schoolName = (id: number) => displayName(schools.find(s => s.id === id)?.name || `School #${id}`);
                const change = (t: Task, status: string) => modal.open({ title: status === 'IN_PROGRESS' ? 'Start task' : 'Complete task', description: t.title, run: () => ctx.api.write(`/compliance/tasks/${t.id}`, { status }, 'PATCH'), success: 'Compliance task updated.' });
                return <>
                    <Panel title="Filter obligations" action={provider(ctx.user) && <button disabled={!valid.length} onClick={() => modal.open({
                        title: 'Create compliance task', content: <TaskFields ctx={ctx} agreements={valid} schools={schools} />, run: async (f) => {
                            const t = await ctx.api.write<Task>('/compliance/tasks', { agreement_service_id: num(f, 'agreement_service_id'), title: str(f, 'title'), description: str(f, 'description'), assigned_to: num(f, 'assigned_to'), due_date: str(f, 'due_date'), requires_evidence: f.has('requires_evidence') });
                            setSelected(t.id);
                            setMonth(t.due_date.slice(0, 7));
                        }, success: 'Compliance task created.'
                    })}>+ Create task</button>}>
                        <div className="filters">
                            <SchoolFilter schools={schools} value={school} onChange={setSchool} />
                            <Select
                                name="status"
                                title="Task status"
                                options={opts(['PENDING', 'IN_PROGRESS', 'UNDER_REVIEW', 'COMPLETED'])}
                                required={false}
                                value={status}
                                onChange={setStatus}
                            />
                            <label className="check"><input type="checkbox" checked={overdue} onChange={e => setOverdue(e.target.checked)} /> Overdue only</label>
                        </div>
                    </Panel>
                    <Calendar tasks={filtered} month={month} setMonth={setMonth} onPick={setSelected} />
                    <Panel title="Compliance register">
                        {!filtered.length ? <Empty>No tasks match your filters.</Empty> : filtered.map(t => <div className={`record ${t.id === selected ? 'selected' : ''}`} key={t.id}>
                            <div className="grow">
                                <b>{t.title}</b>
                                <small>{schoolName(t.school_id)} · {t.requires_evidence ? 'Evidence required' : 'No evidence required'}</small>
                            </div>
                            <div>
                                <b>{dateLabel(t.due_date)}</b>
                                {t.is_overdue && <small className="danger-text">Overdue</small>}
                            </div>
                            <Status value={t.status} />
                            <button className="secondary" onClick={() => setSelected(t.id)}>View task</button>
                        </div>)}
                    </Panel>
                    {t && <>
                        <Panel id="task-detail" title={t.title} action={<Status value={t.status} />}>
                            <p>{t.description}</p>
                            <div className="detail-grid">
                                <div>
                                    <small>School</small>
                                    <b>{schoolName(t.school_id)}</b>
                                </div>
                                <div>
                                    <small>Assigned user</small>
                                    <b>{t.assigned_to === ctx.user.id ? 'You' : `User #${t.assigned_to}`}</b>
                                </div>
                                <div>
                                    <small>Due date</small>
                                    <b>{dateLabel(t.due_date)}</b>
                                </div>
                                <div>
                                    <small>Evidence</small>
                                    <b>{t.requires_evidence ? 'Required' : 'Not required'}</b>
                                </div>
                            </div>
                            <div className="actions">
                                {provider(ctx.user) && t.status === 'PENDING' && <button className="secondary" onClick={() => change(t, 'IN_PROGRESS')}>Start task</button>}
                                {provider(ctx.user) && !t.requires_evidence && ['PENDING', 'IN_PROGRESS'].includes(t.status) && <button onClick={() => change(t, 'COMPLETED')}>Complete task</button>}
                                {t.requires_evidence && ['PENDING', 'IN_PROGRESS'].includes(t.status) && <button onClick={() => modal.open(evidenceUpload(ctx, t))}>Submit evidence</button>}
                            </div>
                        </Panel>
                        <Panel title="Evidence history">
                            {downloadError && <div className="notice error" role="alert">{downloadError}</div>}
                            {!evidence.some(e => e.task_id === t.id) ? <Empty>No documents submitted for this task.</Empty> : evidence.filter(e => e.task_id === t.id).map(e => <article className="matrix" key={e.id}>
                                <div className="record">
                                    <div className="grow">
                                        <b>{e.original_filename}</b>
                                        <small>{Math.ceil(e.size_bytes / 1024)} KB · {dateLabel(e.created_at)} · Uploader #{e.uploaded_by}</small>
                                    </div>
                                    <Status value={e.status} />
                                    <button className="secondary" disabled={downloading !== null} onClick={() => download(e)}>{downloading === e.id ? 'Downloading…' : 'Download'}</button>
                                </div>
                                {e.review_reason && <p className="callout">Review: {e.review_reason}</p>}
                                {provider(ctx.user) && e.status === 'PENDING' && <div className="actions">
                                    <button onClick={() => modal.open({ title: 'Approve evidence', description: 'Confirm that the document satisfies the agreed obligation. Approval completes the associated task.', submit: 'Approve', run: () => ctx.api.write(`/evidence/${e.id}/review`, { status: 'APPROVED' }), success: 'Evidence approved. Task completed.' })}>Approve evidence</button>
                                    <button className="secondary" onClick={() => modal.open({ title: 'Reject evidence', description: 'The task returns to in progress and the school can resubmit a corrected document.', content: <Area name="review_reason" title="Rejection reason" />, submit: 'Reject', run: f => ctx.api.write(`/evidence/${e.id}/review`, { status: 'REJECTED', review_reason: str(f, 'review_reason') }), success: 'Evidence rejected. Correction requested.' })}>Reject evidence</button>
                                </div>}
                            </article>)}
                        </Panel>
                    </>}
                </>;
            }}
        </Load>
        {modal.element}
    </>;
}
