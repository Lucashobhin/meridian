import { displayName } from '../components/display';
import { OnboardingCompletion } from '../components/OnboardingCompletion';
import { SchoolInvitations } from '../components/SchoolInvitations';
import { EstablishmentRoadmap } from '../components/EstablishmentRoadmap';
import { SchoolDiscovery } from '../components/SchoolDiscovery';
import { useState } from 'react';
import type { School, Agreement, Milestone, Assignee, Member } from '../types';
import { type Context, useData, Load, Heading, Panel, Empty, Status, Field, Area, Select, opts, fields, str, num, provider, dateLabel, roleName, useModal, optional, param, useReveal } from '../ui';
function Memberships({ ctx, school }: {
    ctx: Context;
    school: School;
}) {
    const modal = useModal(ctx);
    const r = useData(async (s) => {
        const [users, members] = await Promise.all([ctx.api.get<Assignee[]>('/schools/assignees', s), ctx.api.get<Member[]>(`/schools/${school.id}/memberships`, s)]);
        return { users, members };
    }, [ctx.api, ctx.revision, school.id]);
    return <>
        <Panel title="School team">
            <Load resource={r}>
                {({ users, members }) => <>
                    {members.length ? members.map(m => {
                        const u = users.find(u => u.id === m.user_id);
                        return <div className="record" key={m.id}>
                            <div className="grow">
                                <b>{displayName(u?.full_name || `User #${m.user_id}`)}</b>
                                <small>{u ? roleName(u.role) : 'Assigned member'} · User ID {m.user_id}</small>
                            </div>
                        </div>;
                    }) : <Empty>No team members assigned.</Empty>}
                    <button className="secondary" onClick={() => modal.open({
                        title: 'Assign school member', content: <Select
                            name="user_id"
                            title="Team member"
                            options={users.filter(u => !members.some(m => m.user_id === u.id)).map(u => ({ value: u.id, label: `${displayName(u.full_name)} · ${roleName(u.role)}` }))}
                        />, run: f => ctx.api.write(`/schools/${school.id}/memberships`, { user_id: num(f, 'user_id') }), success: 'School member assigned.'
                    })}>Assign member</button>
                </>}
            </Load>
        </Panel>
        {modal.element}
    </>;
}
export function Schools({ ctx, go }: {
    ctx: Context;
    go: (page: string) => void;
}) {
    const [search, setSearch] = useState('');
    const [status, setStatus] = useState('');
    const [selected, setSelected] = useState<number | null>(() => Number(param("school")) || null);
    const modal = useModal(ctx);
    const r = useData(async (s) => {
        const [schools, agreements, milestones] = await Promise.all([ctx.api.paged<School>('/schools', s), ctx.api.get<Agreement[]>('/agreements', s), ctx.api.get<Milestone[]>('/milestones', s)]);
        return { schools, agreements, milestones };
    }, [ctx.api, ctx.revision]);
    useReveal(selected, !r.loading && r.data !== null, "school-detail");
    function create() {
        modal.open({
            title: 'Register school', description: 'Create a prospect in the partnership portfolio.', content: <>
                <Field name="name" title="School name" maxLength={150} />
                <div className="form-grid">
                    <Field name="city" title="City" maxLength={100} />
                    <Field name="state" title="State" maxLength={100} />
                </div>
                <Field name="contact_name" title="Contact person" maxLength={100} />
                <Field name="contact_email" title="Contact email" type="email" maxLength={255} />
                <Field name="contact_phone" title="Phone" required={false} maxLength={30} />
                <Select
                    name="stage"
                    title="School stage"
                    options={opts(['ESTABLISHMENT', 'OPERATIONAL'])}
                    initial="ESTABLISHMENT"
                />
            </>, run: async (f, key) => {
                const school = await ctx.api.write<School>('/schools', { ...fields(f, ['name', 'city', 'state', 'contact_name', 'contact_email', 'stage']), contact_phone: optional(f, 'contact_phone') }, 'POST', key);
                setSelected(school.id);
            }, success: 'School registered.'
        });
    }
    return <>
        <Heading
            title="Schools & onboarding"
            description="Track prospects, assigned schools and partnership readiness."
            action={provider(ctx.user) && <button onClick={create}>+ Register school</button>}
        />
        <Load resource={r}>
            {({ schools, agreements, milestones }) => {
                const school = schools.find(s => s.id === selected);
                const filtered = schools.filter(s => (!status || s.status === status) && `${s.name} ${s.city} ${s.state}`.toLowerCase().includes(search.toLowerCase()));
                const forSchool = (id: number) => milestones.filter(m => agreements.some(a => a.id === m.agreement_id && a.school_id === id));
                return <>
                    <Panel title="School portfolio">
                        <div className="filters">
                            <label className="field">
                                <span>Search schools</span>
                                <input type="search" value={search} onChange={e => setSearch(e.target.value)} />
                            </label>
                            <Select
                                name="status"
                                title="Partnership status"
                                value={status}
                                onChange={setStatus}
                                required={false}
                                options={opts(['PROSPECT', 'QUALIFIED', 'ONBOARDING', 'ACTIVE'])}
                            />
                        </div>
                        {!filtered.length ? <Empty>No schools match your filters.</Empty> : <div className="records">
                            {filtered.map(s => {
                                const ms = forSchool(s.id);
                                return <div className={`record ${selected === s.id ? 'selected' : ''}`} key={s.id}>
                                    <div className="grow">
                                        <b>{displayName(s.name)}</b>
                                        <small>{s.city}, {s.state} · {s.stage === 'ESTABLISHMENT' ? 'Establishment' : 'Operational'}</small>
                                    </div>
                                    <Status value={s.status} />
                                    <div className="readiness">
                                        <small>{ms.length ? `${ms.filter(m => m.status === 'COMPLETED').length}/${ms.length} milestones` : 'No milestones'}</small>
                                        <div className="track">
                                            <div style={{ width: `${ms.length ? ms.filter(m => m.status === 'COMPLETED').length / ms.length * 100 : 0}%` }} />
                                        </div>
                                    </div>
                                    <button className="secondary" onClick={() => setSelected(s.id)}>View school</button>
                                </div>;
                            })}
                        </div>}
                    </Panel>
                    {school && <>
                        <Panel id="school-detail" title={displayName(school.name)} action={<Status value={school.status} />}>
                            <div className="detail-grid">
                                <div>
                                    <small>Location</small>
                                    <b>{school.city}, {school.state}</b>
                                </div>
                                <div>
                                    <small>Contact</small>
                                    <b>{school.contact_name}</b>
                                    <span>{school.contact_email}</span>
                                    <span>{school.contact_phone}</span>
                                </div>
                            </div>
                            <div className="actions">
                                
                                <button className="secondary" onClick={() => go(`agreements?school=${school.id}`)}>View agreements</button>
                            </div>
                        </Panel>
                        {provider(ctx.user) && <SchoolDiscovery ctx={ctx} school={school} go={go} key={school.id} />}
                        <SchoolInvitations ctx={ctx} school={school} key={school.id} />
                        {ctx.user.role === 'ADMIN' && <Memberships ctx={ctx} school={school} />}
                        {school.stage === 'ESTABLISHMENT' && <EstablishmentRoadmap ctx={ctx} school={school} go={go} key={school.id} />}
                        <Panel title="Onboarding milestones">
                            {!forSchool(school.id).length ? <Empty>Milestones appear when an agreement is approved.</Empty> : forSchool(school.id).map(m => <div className="record" key={m.id}>
                                <div className="grow">
                                    <b>{m.title}</b>
                                    <small>{m.description}</small>
                                    <small>Due {dateLabel(m.due_date)} · {m.is_required ? 'Required' : 'Optional'}</small>
                                    {m.completion_note && <small>Completion: {m.completion_note}</small>}
                                    {m.code === 'V2_OP_PORTAL' && <small>Active assigned School Admin required</small>}
                                    {m.code === 'V2_OP_BASELINE' && <small>{m.evidence_task_id ? `Linked approved evidence request #${m.evidence_task_id}` : 'Approved baseline evidence required'}</small>}
                                </div>
                                <Status value={m.status} />
                                {provider(ctx.user) && m.status === 'PENDING' && (m.code.startsWith('V2_') ? <OnboardingCompletion ctx={ctx} milestone={m} schoolId={school.id} /> : <button className="secondary" onClick={() => modal.open({ title: 'Complete milestone', description: m.title, content: <Area name="completion_note" title="Completion note" />, run: f => ctx.api.write(`/milestones/${m.id}/complete`, { completion_note: str(f, 'completion_note') }), success: 'Milestone completed. Partnership readiness updated.' })}>Complete</button>)}
                            </div>)}
                        </Panel>
                    </>}
                </>;
            }}
        </Load>
        {modal.element}
    </>;
}
