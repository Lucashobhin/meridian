import { documentRequest } from '../components/DocumentRequest';
import { displayName } from '../components/display';
import { useState } from 'react';
import type { School, Summary, Task, Evidence, ParentCase, Agreement, Milestone } from '../types';
import { type Context, Heading, Load, Panel, Status, useData, useModal, dateLabel, label } from '../ui';
import { type Navigate, type QueueItem, Queue, schoolName, deadlineItem, WindowSelect } from './shared';

export function ManagerDashboard({ ctx, go }: { ctx: Context; go: Navigate }) {
    const modal = useModal(ctx);
    const [days, setDays] = useState('30');
    const [filter, setFilter] = useState<'ALL' | 'REVIEWS' | 'CASES' | 'DEADLINES'>('ALL');
    const resource = useData(async signal => {
        const [summary, schools, tasks, evidence, cases, agreements, milestones] = await Promise.all([
            ctx.api.get<Summary>(`/dashboard/summary?days=${days}`, signal),
            ctx.api.paged<School>('/schools', signal),
            ctx.api.get<Task[]>('/compliance/tasks', signal),
            ctx.api.get<Evidence[]>('/evidence?status=PENDING', signal),
            ctx.api.get<ParentCase[]>('/parent-cases', signal),
            ctx.api.get<Agreement[]>('/agreements', signal),
            ctx.api.get<Milestone[]>('/milestones', signal),
        ]);
        return { summary, schools, tasks, evidence, cases, agreements, milestones };
    }, [ctx.api, ctx.revision, days]);

    return (
        <>
            <Heading title="My work" description="Coordinate service delivery across your assigned schools." action={<div className="actions">
                <button disabled={resource.loading || !resource.data} onClick={() => {
                    if (resource.data) modal.open(documentRequest(ctx, resource.data.schools, resource.data.agreements));
                }}>+ Request document</button>
                <button className="secondary" onClick={resource.retry}>Refresh</button>
            </div>} />
            <Load resource={resource}>
                {({ summary, schools, tasks, evidence, cases, agreements, milestones }) => {
                    const reviews: QueueItem[] = evidence.flatMap(document => {
                        const task = tasks.find(t => t.id === document.task_id);
                        if (!task || task.status !== 'UNDER_REVIEW') return [];
                        return [{
                            key: `evidence-${document.id}`,
                            title: `Review: ${task.title}`,
                            detail: `${schoolName(schools, task.school_id)} · ${document.original_filename}`,
                            state: 'Awaiting review',
                            priority: task.is_overdue ? 0 : 2,
                            urgent: task.is_overdue,
                            dueDate: task.due_date,
                            route: `compliance?task=${task.id}`,
                            action: 'Review evidence',
                        }];
                    });
                    const openCases: QueueItem[] = cases.filter(c => c.status !== 'CLOSED').map(c => ({
                        key: `case-${c.id}`,
                        title: c.title,
                        detail: `${schoolName(schools, c.school_id)} · ${c.assigned_to === ctx.user.id ? 'Assigned to you' : c.assigned_to === null ? 'Unassigned' : 'Assigned case'}`,
                        state: c.escalated && c.status !== 'RESOLVED' ? 'Escalated' : label(c.status),
                        urgent: c.escalated && c.status !== 'RESOLVED',
                        priority: c.escalated && c.status !== 'RESOLVED' ? 0 : c.priority === 'HIGH' && c.status !== 'RESOLVED' ? 2 : 5,
                        route: `parent-cases?case=${c.id}`,
                        action: 'View case',
                    }));
                    const reviewTasks = new Set(evidence.map(e => e.task_id));
                    const deadlines = summary.alerts.filter(a => a.type !== 'RENEWAL' && !(a.type === 'COMPLIANCE' && reviewTasks.has(a.id))).map(deadlineItem);
                    const queue = (filter === 'REVIEWS' ? reviews : filter === 'CASES' ? openCases : filter === 'DEADLINES' ? deadlines : [...reviews, ...openCases, ...deadlines])
                        .sort((a, b) => (a.priority ?? 5) - (b.priority ?? 5)
                            || (a.dueDate || '9999-12-31').localeCompare(b.dueDate || '9999-12-31'));
                    return (
                        <>
                            <div className="workbench-summary">
                                <b>{schools.length} assigned schools</b>
                                <span>{summary.overdue_compliance} overdue compliance</span>
                                <span>{summary.pending_evidence} evidence reviews</span>
                                <span>{summary.pending_milestones} pending milestones</span>
                            </div>
                            <div className="workbench-grid">
                                <Panel title="Priority queue" action={<WindowSelect days={days} onChange={setDays} />}>
                                    <p className="muted">Work across assigned schools, not only tasks assigned directly to you. Overdue and escalated items appear first.</p>
                                    <div className="queue-filters" aria-label="Queue filters">
                                        {([['ALL', 'All work'], ['REVIEWS', 'Reviews'], ['CASES', 'Cases'], ['DEADLINES', 'Deadlines']] as const).map(([value, name]) => (
                                            <button key={value} className={filter === value ? 'selected' : 'secondary'} aria-pressed={filter === value} onClick={() => setFilter(value)}>{name}</button>
                                        ))}
                                    </div>
                                    <Queue key={`${filter}:${days}`} limit={6} items={queue} go={go} empty="No work in this queue and deadline window." />
                                    <small>Deadline queue uses the API’s capped alert list; full registers remain available in navigation.</small>
                                </Panel>
                                <div>
                                    <Panel title="My schools">
                                        {schools.length === 0 && <p className="muted">No schools assigned. Contact your administrator.</p>}
                                        {schools.map(school => {
                                            const ids = new Set(agreements.filter(a => a.school_id === school.id).map(a => a.id));
                                            const pending = milestones.filter(m => ids.has(m.agreement_id) && m.status === 'PENDING').length;
                                            const overdue = tasks.filter(t => t.school_id === school.id && t.is_overdue).length;
                                            return (
                                                <div className="school-work-row" key={school.id}>
                                                    <a className="table-link" href={`#schools?school=${school.id}`}>{displayName(school.name)}</a>
                                                    <Status value={school.status} />
                                                    <small>{pending} pending milestones · {overdue} overdue tasks</small>
                                                </div>
                                            );
                                        })}
                                    </Panel>
                                    <Panel title="Renewal reviews">
                                        <Queue items={summary.alerts.filter(a => a.type === 'RENEWAL').map(deadlineItem)} go={go} empty="No upcoming renewals in this window." />
                                    </Panel>
                                </div>
                            </div>
                        </>
                    );
                }}
            </Load>
            {modal.element}
        </>
    );
}
