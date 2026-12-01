import { displayName } from '../components/display';
import { useState } from 'react';
import type { School, ParentCase, Meeting, PTAAction } from '../types';
import {
    type Context, useData, Load, Heading, Panel, Empty, Status, Field, Area,
    Select, SchoolFilter, schoolOpts, opts, provider, dateLabel, today, str,
    num, fields, useModal, AssigneeField, param, useReveal,
} from '../ui';

export function ParentCases({ ctx }: { ctx: Context }) {
    const [school, setSchool] = useState('');
    const [status, setStatus] = useState('');
    const [selected, setSelected] = useState<number | null>(() => Number(param('case')) || null);
    const modal = useModal(ctx);
    const resource = useData(async signal => {
        const [schools, cases] = await Promise.all([
            ctx.api.paged<School>('/schools', signal),
            ctx.api.get<ParentCase[]>('/parent-cases', signal),
        ]);
        return { schools, cases };
    }, [ctx.api, ctx.revision]);
    useReveal(selected, !resource.loading && resource.data !== null, 'case-detail');

    function advance(item: ParentCase, next: string) {
        modal.open({
            title: next === 'IN_PROGRESS' ? 'Start intervention' : next === 'RESOLVED' ? 'Record resolution' : 'Close case',
            description: item.title,
            content: next === 'RESOLVED' ? <Area name="resolution" title="Resolution summary" /> : undefined,
            run: form => ctx.api.write(`/parent-cases/${item.id}`, {
                status: next,
                ...(next === 'RESOLVED' ? { resolution: str(form, 'resolution') } : {}),
            }, 'PATCH'),
            success: 'Case updated.',
        });
    }

    return (
        <>
            <Heading title={provider(ctx.user) ? 'Parent intervention' : 'Parent support'} description="Register concerns, coordinate intervention and record resolutions." />
            <Load resource={resource}>
                {({ schools, cases }) => {
                    const visible = cases.filter(c => (!school || c.school_id === Number(school)) && (!status || c.status === status));
                    const item = cases.find(c => c.id === selected);
                    const name = (id: number) => displayName(schools.find(s => s.id === id)?.name || `School #${id}`);

                    function create() {
                        modal.open({
                            title: 'Log parent concern',
                            description: 'Record the concern without unnecessary student or parent personal information.',
                            content: (
                                <>
                                    <Select name="school_id" title="School" options={schoolOpts(schools)} initial={schools.length === 1 ? schools[0].id : undefined} />
                                    <Field name="title" title="Concern title" maxLength={150} />
                                    <Area name="description" title="Concern description" />
                                    <Select name="priority" title="Priority" options={opts(['LOW', 'MEDIUM', 'HIGH'])} initial="MEDIUM" />
                                </>
                            ),
                            run: async form => {
                                const result = await ctx.api.write<ParentCase>('/parent-cases', {
                                    school_id: num(form, 'school_id'),
                                    ...fields(form, ['title', 'description', 'priority']),
                                });
                                setSelected(result.id);
                            },
                            success: 'Parent concern logged.',
                        });
                    }

                    return (
                        <>
                            <Panel title={provider(ctx.user) ? 'Case register' : 'School concerns'} action={<button disabled={!schools.length} onClick={create}>+ Log concern</button>}>
                                <div className="filters">
                                    {provider(ctx.user) && <SchoolFilter schools={schools} value={school} onChange={setSchool} />}
                                    <Select name="status" title="Case status" options={opts(['OPEN', 'ASSIGNED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'])} required={false} value={status} onChange={setStatus} />
                                </div>
                                {!visible.length ? <Empty>No concerns match your filters.</Empty> : visible.map(c => (
                                    <div className="record" key={c.id}>
                                        <div className="grow"><b>{c.title}</b><small>{name(c.school_id)} · CASE-{c.id}</small></div>
                                        <Status value={c.priority} />
                                        <Status value={c.status} />
                                        {c.escalated && <Status value="ESCALATED" />}
                                        <button className="secondary" onClick={() => setSelected(c.id)}>View case</button>
                                    </div>
                                ))}
                            </Panel>
                            {item && (
                                <Panel id="case-detail" title={item.title} action={<Status value={item.status} />}>
                                    <p>{item.description}</p>
                                    <div className="detail-grid">
                                        <div><small>School</small><b>{name(item.school_id)}</b></div>
                                        <div><small>Assigned provider</small><b>{item.assigned_to === ctx.user.id ? 'You' : item.assigned_to ? `User #${item.assigned_to}` : 'Unassigned'}</b></div>
                                        <div><small>Priority</small><Status value={item.priority} /></div>
                                    </div>
                                    {item.escalation_reason && <div className="callout"><b>Escalation</b><p>{item.escalation_reason}</p></div>}
                                    {item.resolution && <div className="callout"><b>Resolution</b><p>{item.resolution}</p></div>}
                                    {provider(ctx.user) && (
                                        <div className="actions">
                                            {['OPEN', 'ASSIGNED'].includes(item.status) && (
                                                <button onClick={() => modal.open({
                                                    title: 'Assign case',
                                                    content: <AssigneeField ctx={ctx} schoolId={item.school_id} providerOnly />,
                                                    run: form => ctx.api.write(`/parent-cases/${item.id}/assign`, { assigned_to: num(form, 'assigned_to') }),
                                                    success: 'Case assigned.',
                                                })}>{item.status === 'OPEN' ? 'Assign' : 'Reassign'}</button>
                                            )}
                                            {item.status === 'ASSIGNED' && <button onClick={() => advance(item, 'IN_PROGRESS')}>Start intervention</button>}
                                            {item.status === 'IN_PROGRESS' && <button onClick={() => advance(item, 'RESOLVED')}>Resolve</button>}
                                            {item.status === 'RESOLVED' && <button onClick={() => advance(item, 'CLOSED')}>Close case</button>}
                                            {!item.escalated && ['OPEN', 'ASSIGNED', 'IN_PROGRESS'].includes(item.status) && (
                                                <button className="secondary" onClick={() => modal.open({
                                                    title: 'Escalate concern',
                                                    content: <Area name="reason" title="Escalation reason" />,
                                                    submit: 'Escalate',
                                                    run: form => ctx.api.write(`/parent-cases/${item.id}/escalate`, { reason: str(form, 'reason') }),
                                                    success: 'Concern escalated.',
                                                })}>Escalate</button>
                                            )}
                                        </div>
                                    )}
                                </Panel>
                            )}
                        </>
                    );
                }}
            </Load>
            {modal.element}
        </>
    );
}

function Followups({ ctx, meeting }: { ctx: Context; meeting: Meeting }) {
    const modal = useModal(ctx);
    const resource = useData(signal => ctx.api.get<PTAAction[]>(`/pta/meetings/${meeting.id}/actions`, signal), [ctx.api, ctx.revision, meeting.id]);

    function create() {
        modal.open({
            title: 'Add follow-up',
            content: (
                <>
                    <Field name="title" title="Action title" maxLength={150} />
                    <AssigneeField ctx={ctx} schoolId={meeting.school_id} />
                    <Field name="due_date" title="Due date" type="date" min={meeting.meeting_date} initial={meeting.meeting_date > today() ? meeting.meeting_date : today()} />
                </>
            ),
            run: form => ctx.api.write(`/pta/meetings/${meeting.id}/actions`, {
                title: str(form, 'title'),
                assigned_to: num(form, 'assigned_to'),
                due_date: str(form, 'due_date'),
            }),
            success: 'Follow-up added.',
        });
    }

    return (
        <>
            <Panel title="Meeting follow-ups" action={<button onClick={create}>+ Add action</button>}>
                <Load resource={resource}>
                    {actions => !actions.length ? <Empty>No follow-ups recorded.</Empty> : (
                        <>
                            <div className="split"><span>{actions.filter(a => a.completed).length} of {actions.length} completed</span></div>
                            <div className="track"><div style={{ width: `${actions.filter(a => a.completed).length / actions.length * 100}%` }} /></div>
                            {actions.map(action => (
                                <div className="record" key={action.id}>
                                    <div className="grow">
                                        <b>{action.title}</b>
                                        <small>Due {dateLabel(action.due_date)} · {action.assigned_to === ctx.user.id ? 'Assigned to you' : `User #${action.assigned_to}`}</small>
                                    </div>
                                    <Status value={action.completed ? 'COMPLETED' : 'PENDING'} />
                                    {!action.completed && (provider(ctx.user) || action.assigned_to === ctx.user.id) && (
                                        <button className="secondary" onClick={() => modal.open({
                                            title: 'Complete follow-up',
                                            description: action.title,
                                            submit: 'Complete',
                                            run: () => ctx.api.write(`/pta/actions/${action.id}/complete`),
                                            success: 'Follow-up completed.',
                                        })}>Complete</button>
                                    )}
                                </div>
                            ))}
                        </>
                    )}
                </Load>
            </Panel>
            {modal.element}
        </>
    );
}

export function PTA({ ctx }: { ctx: Context }) {
    const [school, setSchool] = useState(() => param('school'));
    const [selected, setSelected] = useState<number | null>(() => Number(param('meeting')) || null);
    const modal = useModal(ctx);
    const resource = useData(async signal => {
        const [schools, meetings] = await Promise.all([
            ctx.api.paged<School>('/schools', signal),
            ctx.api.get<Meeting[]>('/pta/meetings', signal),
        ]);
        return { schools, meetings };
    }, [ctx.api, ctx.revision]);
    useReveal(selected, !resource.loading && resource.data !== null, 'meeting-detail');

    return (
        <>
            <Heading title={provider(ctx.user) ? 'PTA tracker' : 'PTA meetings'} description="Maintain meeting records, assigned follow-ups and their completion." />
            <Load resource={resource}>
                {({ schools, meetings }) => {
                    const visible = meetings.filter(m => !school || m.school_id === Number(school));
                    const meeting = meetings.find(m => m.id === selected);

                    function create() {
                        modal.open({
                            title: 'Record PTA meeting',
                            content: (
                                <>
                                    <Select name="school_id" title="School" options={schoolOpts(schools)} initial={schools.length === 1 ? schools[0].id : undefined} />
                                    <Field name="title" title="Meeting title" maxLength={150} />
                                    <Field name="meeting_date" title="Meeting date" type="date" initial={today()} />
                                    <Area name="notes" title="Meeting notes" />
                                </>
                            ),
                            run: async form => {
                                const result = await ctx.api.write<Meeting>('/pta/meetings', {
                                    school_id: num(form, 'school_id'),
                                    ...fields(form, ['title', 'meeting_date', 'notes']),
                                });
                                setSelected(result.id);
                            },
                            success: 'PTA meeting recorded.',
                        });
                    }

                    return (
                        <>
                            <Panel title="Meeting register" action={<button disabled={!schools.length} onClick={create}>+ Record meeting</button>}>
                                {provider(ctx.user) && <div className="filters"><SchoolFilter schools={schools} value={school} onChange={setSchool} /></div>}
                                {!visible.length ? <Empty>No meetings in this scope.</Empty> : visible.map(m => (
                                    <div className="record" key={m.id}>
                                        <div className="grow">
                                            <b>{m.title}</b>
                                            <small>{displayName(schools.find(s => s.id === m.school_id)?.name || `School #${m.school_id}`)} · {dateLabel(m.meeting_date)}</small>
                                        </div>
                                        <button className="secondary" onClick={() => setSelected(m.id)}>View meeting</button>
                                    </div>
                                ))}
                            </Panel>
                            {meeting && (
                                <>
                                    <Panel id="meeting-detail" title={meeting.title}>
                                        <p className="muted">{dateLabel(meeting.meeting_date)}</p>
                                        <p className="preserve">{meeting.notes}</p>
                                    </Panel>
                                    <Followups key={meeting.id} ctx={ctx} meeting={meeting} />
                                </>
                            )}
                        </>
                    );
                }}
            </Load>
            {modal.element}
        </>
    );
}
