import { displayName } from '../components/display';
import { EstablishmentRoadmap } from '../components/EstablishmentRoadmap';
import type { School, Agreement, Milestone } from '../types';
import { type Context, useData, Load, Heading, Panel, Empty, Status, dateLabel } from '../ui';
import type { Navigate } from './shared';

export function SchoolDetails({ ctx, go }: { ctx: Context; go: Navigate }) {
    const resource = useData(async signal => {
        const schools = await ctx.api.paged<School>('/schools', signal);
        const school = schools[0];
        if (!school) return { school: undefined, agreements: [], milestones: [] };
        const [agreements, milestones] = await Promise.all([
            ctx.api.get<Agreement[]>(`/agreements?school_id=${school.id}`, signal),
            ctx.api.get<Milestone[]>(`/milestones?school_id=${school.id}`, signal),
        ]);
        return { school, agreements, milestones };
    }, [ctx.api, ctx.revision]);

    return (
        <Load resource={resource}>
            {({ school, agreements, milestones }) => {
                if (!school) return <Heading title="Your school is not assigned" description="Contact your Meridian administrator to link your account." />;
                const required = milestones.filter(milestone => milestone.is_required);
                const completed = required.filter(milestone => milestone.status === 'COMPLETED').length;
                const approved = agreements.find(agreement => agreement.status === 'APPROVED');

                return (
                    <>
                        <Heading title={displayName(school.name)} description="School profile and partnership readiness." action={<button className="secondary" onClick={resource.retry}>Refresh</button>} />
                        <Panel title="School profile" action={<Status value={school.status} />}>
                            <div className="detail-grid">
                                <div><small>Location</small><b>{school.city}, {school.state}</b></div>
                                <div><small>School stage</small><Status value={school.stage} /></div>
                                <div><small>Contact person</small><b>{school.contact_name}</b><span>{school.contact_email}</span><span>{school.contact_phone}</span></div>
                                <div><small>Partnership</small><b>{displayName(approved?.package_name || 'No approved agreement')}</b></div>
                            </div>
                            <button className="secondary" onClick={() => go(`agreements?school=${school.id}${approved ? `&agreement=${approved.id}` : ''}`)}>View my agreement</button>
                        </Panel>
                        {school.stage === 'ESTABLISHMENT' && <EstablishmentRoadmap ctx={ctx} school={school} go={go} key={school.id} />}
                        <Panel title="Onboarding milestones">
                            {required.length > 0 && (
                                <>
                                    <div className="split"><b>{completed} of {required.length} required milestones completed</b><b>{Math.round(completed / required.length * 100)}%</b></div>
                                    <div className="track large"><div style={{ width: `${completed / required.length * 100}%` }} /></div>
                                </>
                            )}
                            {milestones.length === 0 ? <Empty>Milestones will appear after agreement approval.</Empty> : milestones.map(milestone => (
                                <div className="record" key={milestone.id}>
                                    <div className="grow">
                                        <b>{milestone.title}</b>
                                        <small>{milestone.description}</small>
                                        <small>Due {dateLabel(milestone.due_date)} · {milestone.is_required ? 'Required' : 'Optional'}</small>
                                        {milestone.completion_note && <small>Completion: {milestone.completion_note}</small>}
                                    </div>
                                    <Status value={milestone.status} />
                                </div>
                            ))}
                            <p className="muted">Your partnership manager coordinates milestone completion.</p>
                        </Panel>
                    </>
                );
            }}
        </Load>
    );
}
