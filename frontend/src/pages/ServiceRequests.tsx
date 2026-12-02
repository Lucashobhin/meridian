import { useState } from 'react';
import type { Agreement, School } from '../types';
import { displayName } from '../components/display';
import {
    type Context, Area, AssigneeField, Empty, Field, Heading, Load, Panel,
    SchoolFilter, Select, Status, dateLabel, num, opts, provider, str, today,
    useData, useModal,
} from '../ui';

type RequestStatus = 'OPEN' | 'ASSIGNED' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED';
interface ServiceRequest {
    id: number;
    school_id: number;
    agreement_id: number;
    agreement_service_id: number;
    service_name: string;
    title: string;
    description: string;
    priority: 'LOW' | 'MEDIUM' | 'HIGH';
    status: RequestStatus;
    assigned_to: number | null;
    due_date: string | null;
    resolution: string | null;
    created_at: string;
    closed_at: string | null;
    is_overdue: boolean;
}

function RequestFields({ schools, agreements }: { schools: School[]; agreements: Agreement[] }) {
    const eligible = agreements.filter(a => a.status === 'APPROVED' && a.start_date <= today()
        && a.end_date >= today() && a.services.length > 0);
    const available = schools.filter(s => ['ONBOARDING', 'ACTIVE'].includes(s.status)
        && eligible.some(a => a.school_id === s.id));
    const [school, setSchool] = useState(available.length === 1 ? String(available[0].id) : '');
    const [service, setService] = useState('');
    return (
        <>
            <Select name="school" title="School" value={school}
                options={available.map(s => ({ value: s.id, label: displayName(s.name) }))}
                onChange={value => { setSchool(value); setService(''); }} />
            <Select name="agreement_service_id" title="Contracted service" value={service}
                options={eligible.filter(a => a.school_id === Number(school)).flatMap(a => a.services.map(s => ({
                    value: s.id, label: `${displayName(s.service_name)} · AGR-${a.id}`,
                })))} onChange={setService} />
            <Field name="title" title="Subject" maxLength={150} />
            <Area name="description" title="Request details" />
            <Select name="priority" title="Priority" options={opts(['LOW', 'MEDIUM', 'HIGH'])} initial="MEDIUM" />
        </>
    );
}

export function ServiceRequests({ ctx }: { ctx: Context }) {
    const [school, setSchool] = useState('');
    const [status, setStatus] = useState('');
    const [selected, setSelected] = useState<number | null>(null);
    const modal = useModal(ctx);
    const staff = provider(ctx.user);
    const resource = useData(async signal => {
        const [schools, agreements, requests] = await Promise.all([
            ctx.api.paged<School>('/schools', signal),
            ctx.api.get<Agreement[]>('/agreements', signal),
            ctx.api.paged<ServiceRequest>('/service-requests', signal),
        ]);
        return { schools, agreements, requests };
    }, [ctx.api, ctx.revision]);

    function assign(item: ServiceRequest) {
        modal.open({
            title: item.status === 'OPEN' ? 'Assign service request' : 'Update assignment',
            description: item.title,
            content: <>
                <AssigneeField ctx={ctx} schoolId={item.school_id} providerOnly />
                <Field name="due_date" title="Due date" type="date" min={item.created_at.slice(0, 10)}
                    initial={item.due_date || today()} />
            </>,
            run: form => ctx.api.write(`/service-requests/${item.id}/assign`, {
                assigned_to: num(form, 'assigned_to'), due_date: str(form, 'due_date'),
            }),
            success: 'Request assignment saved.',
        });
    }

    function advance(item: ServiceRequest, next: 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED') {
        modal.open({
            title: next === 'IN_PROGRESS' ? 'Start work' : next === 'RESOLVED' ? 'Record resolution' : 'Close request',
            description: item.title,
            content: next === 'RESOLVED' ? <Area name="resolution" title="Outcome and follow-up" /> : undefined,
            run: form => ctx.api.write(`/service-requests/${item.id}`, {
                status: next,
                ...(next === 'RESOLVED' ? { resolution: str(form, 'resolution') } : {}),
            }, 'PATCH'),
            success: 'Service request updated.',
        });
    }

    return (
        <>
            <Heading title="Service requests" description={staff
                ? 'Coordinate assistance requested under contracted school services.'
                : 'Request assistance from your partnership provider and track the outcome.'} />
            <Load resource={resource}>{({ schools, agreements, requests }) => {
                const visible = requests.filter(r => (!school || r.school_id === Number(school))
                    && (!status || r.status === status));
                const item = requests.find(r => r.id === selected);
                const name = (id: number) => displayName(schools.find(s => s.id === id)?.name || `School #${id}`);
                const canCreate = agreements.some(a => a.status === 'APPROVED' && a.start_date <= today()
                    && a.end_date >= today() && a.services.length && schools.some(s => s.id === a.school_id
                        && ['ONBOARDING', 'ACTIVE'].includes(s.status)));
                function create() {
                    modal.open({
                        title: 'New service request',
                        description: 'Choose an agreed service. Avoid including unnecessary personal information.',
                        content: <RequestFields schools={schools} agreements={agreements} />,
                        submit: 'Submit request',
                        run: async form => {
                            const r = await ctx.api.write<ServiceRequest>('/service-requests', {
                                agreement_service_id: num(form, 'agreement_service_id'),
                                title: str(form, 'title'), description: str(form, 'description'), priority: str(form, 'priority'),
                            });
                            setSelected(r.id);
                            setSchool('');
                            setStatus('');
                        },
                        success: 'Service request submitted.',
                    });
                }
                return <>
                    <Panel title={staff ? 'Request register' : 'Your requests'}
                        action={<button disabled={!canCreate} onClick={create}>+ New request</button>}>
                        {!canCreate && <p className="muted">New requests require an approved, in-term agreement for a school in delivery.</p>}
                        <div className="filters">
                            {staff && <SchoolFilter schools={schools} value={school} onChange={setSchool} />}
                            <Select name="status" title="Status" value={status} onChange={setStatus} required={false}
                                options={opts(['OPEN', 'ASSIGNED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'])} />
                        </div>
                        {!visible.length ? <Empty>No service requests match your filters.</Empty> : visible.map(r => (
                            <div className="record" key={r.id}>
                                <div className="grow"><b>{r.title}</b><small>{name(r.school_id)} · {displayName(r.service_name)} · SR-{r.id}</small></div>
                                {r.due_date && <small>Due {dateLabel(r.due_date)}</small>}
                                <Status value={r.priority} /><Status value={r.status} />
                                {r.is_overdue && <Status value="OVERDUE" />}
                                <button className="secondary" onClick={() => setSelected(r.id)}>View request</button>
                            </div>
                        ))}
                    </Panel>
                    {item && <Panel title={`SR-${item.id} · ${item.title}`} action={<button className="secondary" onClick={() => setSelected(null)}>Close details</button>}>
                        <p className="muted">{name(item.school_id)} · {displayName(item.service_name)} · AGR-{item.agreement_id}</p>
                        <div className="record"><div className="grow"><b>Request status</b><small>Created {dateLabel(item.created_at)}</small></div><Status value={item.status} /></div>
                        <p>{item.description}</p>
                        <div className="record"><div className="grow"><b>Owner</b><small>{item.assigned_to === ctx.user.id ? 'You' : item.assigned_to ? `Provider #${item.assigned_to}` : 'Awaiting assignment'}</small></div><div><b>Due date</b><small>{item.due_date ? dateLabel(item.due_date) : 'Not set'}</small></div></div>
                        {item.resolution && <><h3>Resolution</h3><p>{item.resolution}</p></>}
                        {item.closed_at && <p className="muted">Closed {dateLabel(item.closed_at)}</p>}
                        {staff && <div className="filters">
                            {['OPEN', 'ASSIGNED'].includes(item.status) && <button onClick={() => assign(item)}>{item.status === 'OPEN' ? 'Assign owner & deadline' : 'Update assignment'}</button>}
                            {item.status === 'ASSIGNED' && <button onClick={() => advance(item, 'IN_PROGRESS')}>Start work</button>}
                            {item.status === 'IN_PROGRESS' && <button onClick={() => advance(item, 'RESOLVED')}>Resolve request</button>}
                            {item.status === 'RESOLVED' && <button onClick={() => advance(item, 'CLOSED')}>Close request</button>}
                        </div>}
                    </Panel>}
                </>;
            }}</Load>
            {modal.element}
        </>
    );
}
