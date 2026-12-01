import { displayName } from '../components/display';
import type { School, Agreement, Task, Evidence, ParentCase, Meeting, PTAAction, Summary } from '../types';
import { type Context, Heading, Panel, Load, Status, useData, dateLabel, label } from '../ui';
import { type Navigate, type QueueItem, Queue } from './shared';

export function SchoolDashboard({ ctx, go }: { ctx: Context; go: Navigate }) {
    const resource = useData(async signal => {
        const [schools, agreements, tasks, evidence, cases, meetings, summary] = await Promise.all([
            ctx.api.paged<School>('/schools', signal),
            ctx.api.get<Agreement[]>('/agreements', signal),
            ctx.api.get<Task[]>('/compliance/tasks', signal),
            ctx.api.get<Evidence[]>('/evidence', signal),
            ctx.api.get<ParentCase[]>('/parent-cases', signal),
            ctx.api.get<Meeting[]>('/pta/meetings', signal),
            ctx.api.get<Summary>('/dashboard/summary?days=30', signal),
        ]);
        const actions = (await Promise.all(meetings.map(meeting =>
            ctx.api.get<PTAAction[]>(`/pta/meetings/${meeting.id}/actions`, signal)
        ))).flat();
        return { schools, agreements, tasks, evidence, cases, meetings, actions, summary };
    }, [ctx.api, ctx.revision]);

    return (
        <Load resource={resource}>
            {({ schools, agreements, tasks, evidence, cases, meetings, actions, summary }) => {
                const school = schools[0];
                if (!school) {
                    return <Heading title="Your school is not assigned" description="Contact your Meridian administrator to link your account to a school." action={<button className="secondary" onClick={resource.retry}>Refresh</button>} />;
                }
                const agreement = agreements.find(a => a.school_id === school.id && a.status === 'APPROVED' && a.start_date <= summary.as_of && a.end_date >= summary.as_of);
                const ownTasks = tasks.filter(t => t.school_id === school.id);
                const assigned = ownTasks.filter(t => t.assigned_to === ctx.user.id && t.status !== 'COMPLETED');
                const submissions = ownTasks.filter(t => t.requires_evidence && ['PENDING', 'IN_PROGRESS'].includes(t.status));
                const schoolMeetings = new Set(meetings.filter(m => m.school_id === school.id).map(m => m.id));
                const followups = actions.filter(a => schoolMeetings.has(a.meeting_id) && a.assigned_to === ctx.user.id && !a.completed);
                const queue: QueueItem[] = [
                    ...submissions.map(task => {
                        const rejection = evidence.filter(e => e.task_id === task.id && e.status === 'REJECTED').sort((a, b) => b.id - a.id)[0];
                        return {
                            key: `task-${task.id}`,
                            title: task.title,
                            detail: rejection?.review_reason ? `Correction requested: ${rejection.review_reason}` : `Due ${dateLabel(task.due_date)}${task.assigned_to === ctx.user.id ? ' · Assigned to you' : ''}`,
                            state: task.is_overdue ? 'Overdue' : rejection ? 'Resubmit' : 'Document needed',
                            route: `documents?task=${task.id}`,
                            action: rejection ? 'Resubmit document' : 'Submit document',
                            urgent: task.is_overdue || !!rejection,
                        };
                    }),
                    ...followups.map(action => ({
                        key: `pta-${action.id}`,
                        title: action.title,
                        detail: `PTA follow-up · Due ${dateLabel(action.due_date)}`,
                        state: action.due_date < summary.as_of ? 'Overdue' : 'Assigned to you',
                        urgent: action.due_date < summary.as_of,
                        route: `pta?school=${school.id}&meeting=${action.meeting_id}`,
                        action: 'View follow-up',
                    })),
                ].sort((a, b) => Number(!!b.urgent) - Number(!!a.urgent));
                const reviewing = ownTasks.filter(t => t.status === 'UNDER_REVIEW');
                const otherAssigned = assigned.filter(t => !submissions.some(s => s.id === t.id) && t.status !== 'UNDER_REVIEW');
                const schoolCases = cases.filter(c => c.school_id === school.id && c.status !== 'CLOSED');
                return (
                    <>
                        <div className="school-welcome">
                            <div>
                                <p className="report-date">Your school</p>
                                <h1>{displayName(school.name)}</h1>
                                <p>{school.city}, {school.state} · {displayName(agreement?.package_name || 'No current approved agreement')}</p>
                                <Status value={school.status} />
                            </div>
                            <button className="secondary" onClick={resource.retry}>Refresh</button>
                        </div>
                        <section className="portal-next">
                            <div>
                                <h2>{submissions.length ? `${submissions.length} document ${submissions.length === 1 ? 'submission' : 'submissions'} needed` : 'No documents awaiting submission'}</h2>
                                <p>{submissions.length ? 'Provide supporting records for your school’s agreed obligations.' : 'Check upcoming obligations and follow-ups below.'}</p>
                            </div>
                            <button onClick={() => go('documents')}>View documents</button>
                        </section>
                        <Panel title="Actions for your school">
                            <Queue items={queue} go={go} empty="No document submissions or PTA actions assigned to you are outstanding." />
                        </Panel>
                        <div className="school-home-grid">
                            <Panel title="Obligations & review status">
                                <p className="muted">Your school’s submitted documents and assigned activities.</p>
                                <Queue items={[
                                    ...reviewing.map(t => ({ key: `review-${t.id}`, title: t.title, detail: `Due ${dateLabel(t.due_date)}`, state: 'With provider for review', route: `documents?task=${t.id}`, action: 'View status' })),
                                    ...otherAssigned.map(t => ({ key: `assigned-${t.id}`, title: t.title, detail: `Due ${dateLabel(t.due_date)}`, state: label(t.status), route: `compliance?task=${t.id}`, action: 'View obligation' })),
                                ]} go={go} empty="No other assigned obligations or pending reviews." />
                                <button className="text-btn" onClick={() => go('compliance')}>All school obligations</button>
                            </Panel>
                            <Panel title="Parent support" action={<button className="secondary" onClick={() => go('parent-cases')}>View cases</button>}>
                                <Queue items={schoolCases.map(c => ({ key: `case-${c.id}`, title: c.title, detail: c.resolution || 'Recorded concern', state: label(c.status), route: `parent-cases?case=${c.id}`, action: 'View' }))} go={go} empty="No open or recently resolved parent cases." />
                            </Panel>
                        </div>
                        <section className="portal-partnership">
                            <div>
                                <h2>Partnership details</h2>
                                <p>{agreement ? `${displayName(agreement.package_name)} · Renewal review ${dateLabel(agreement.renewal_date)}` : 'Your contracted services and onboarding progress are available here.'}</p>
                            </div>
                            <div className="actions">
                                <button className="secondary" onClick={() => go(`schools?school=${school.id}`)}>School details</button>
                                <button className="secondary" onClick={() => go(agreement ? `agreements?agreement=${agreement.id}` : 'agreements')}>My agreement</button>
                            </div>
                        </section>
                    </>
                );
            }}
        </Load>
    );
}
