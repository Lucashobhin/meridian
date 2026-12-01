import { displayName } from '../components/display';
import { useState } from 'react';
import type { Agreement, School, Summary, ParentCase } from '../types';
import { type Context, Heading, Panel, Load, Empty, Status, useData, money, dateLabel, label } from '../ui';
import { type Navigate, type QueueItem, Queue, WindowSelect, schoolName, deadlineItem } from './shared';

export function AdminDashboard({ ctx, go }: { ctx: Context; go: Navigate }) {
    const [days, setDays] = useState('30');
    const resource = useData(async signal => {
        const [summary, schools, agreements, cases] = await Promise.all([
            ctx.api.get<Summary>(`/dashboard/summary?days=${days}`, signal),
            ctx.api.paged<School>('/schools', signal),
            ctx.api.get<Agreement[]>('/agreements', signal),
            ctx.api.get<ParentCase[]>('/parent-cases', signal),
        ]);
        return { summary, schools, agreements, cases };
    }, [ctx.api, ctx.revision, days]);

    return (
        <>
            <Heading title="Business overview" description="Commercial decisions, partnership portfolio and service delivery risks." action={<button className="secondary" onClick={resource.retry}>Refresh</button>} />
            <Load resource={resource}>
                {({ summary, schools, agreements, cases }) => {
                    const drafts = agreements.filter(a => a.status === 'DRAFT');
                    const decisions: QueueItem[] = [
                        ...drafts.map(a => ({
                            key: `agreement-${a.id}`,
                            title: schoolName(schools, a.school_id),
                            detail: `${displayName(a.package_name)} · ${money(a.annual_fee)} / year`,
                            state: 'Awaiting approval',
                            route: `agreements?agreement=${a.id}`,
                            action: 'Review agreement',
                        })),
                        ...cases.filter(c => c.escalated && !['RESOLVED', 'CLOSED'].includes(c.status)).map(c => ({
                            key: `case-${c.id}`,
                            title: c.title,
                            detail: schoolName(schools, c.school_id),
                            state: 'Escalated concern',
                            urgent: true,
                            route: `parent-cases?case=${c.id}`,
                            action: 'Review case',
                        })),
                    ];
                    return (
                        <>
                            <p className="report-date">As of {dateLabel(summary.as_of)}</p>
                            <section className="metric-band" aria-label="Business metrics">
                                <div><span>Annual contract value</span><strong>{money(summary.annual_contract_value)}</strong><small>{summary.active_agreements} approved in-term agreements</small></div>
                                <div><span>Active partnerships</span><strong>{summary.schools_by_status.ACTIVE || 0}</strong><small>Of {summary.total_schools} schools</small></div>
                                <div><span>Awaiting approval</span><strong>{drafts.length}</strong><small>Draft agreements</small></div>
                            </section>
                            <Panel title="Needs your decision">
                                <Queue items={decisions} go={go} empty="No pending agreement approvals or escalated open concerns." />
                            </Panel>
                            <div className="admin-overview-grid">
                                <Panel title="School portfolio" action={<button className="secondary" onClick={() => go('schools')}>All schools</button>}>
                                    {schools.length ? (
                                        <table className="portfolio-table">
                                            <thead><tr><th>School</th><th>Status</th><th>Agreement</th></tr></thead>
                                            <tbody>
                                                {schools.slice(0, 8).map(school => {
                                                    const agreement = agreements.find(a => a.school_id === school.id && a.status === 'APPROVED') || drafts.find(a => a.school_id === school.id);
                                                    return (
                                                        <tr key={school.id}>
                                                            <td><a href={`#schools?school=${school.id}`} className="table-link">{displayName(school.name)}</a><small>{school.city}, {school.state}</small></td>
                                                            <td><Status value={school.status} /></td>
                                                            <td>{displayName(agreement?.package_name || 'Not contracted')}</td>
                                                        </tr>
                                                    );
                                                })}
                                            </tbody>
                                        </table>
                                    ) : <Empty>No school partnerships registered.</Empty>}
                                    {schools.length > 8 && <p className="muted">Showing 8 of {schools.length} schools.</p>}
                                </Panel>
                                <Panel title="Service delivery risks">
                                    <dl className="risk-list">
                                        <div><dt>Overdue compliance</dt><dd><button className="text-btn danger-text" onClick={() => go('compliance')}>{summary.overdue_compliance}</button></dd></div>
                                        <div><dt>Evidence awaiting review</dt><dd><button className="text-btn" onClick={() => go('compliance')}>{summary.pending_evidence}</button></dd></div>
                                        <div><dt>Open parent concerns</dt><dd><button className="text-btn" onClick={() => go('parent-cases')}>{summary.open_parent_cases}</button></dd></div>
                                        <div><dt>Upcoming renewals</dt><dd><button className="text-btn" onClick={() => go('agreements')}>{summary.upcoming_renewals}</button></dd></div>
                                    </dl>
                                    <div className="divider">
                                        <div className="split"><b>Compliance completion</b><b>{summary.compliance_completion_rate === null ? '—' : `${summary.compliance_completion_rate}%`}</b></div>
                                        <div className="track large"><div style={{ width: `${summary.compliance_completion_rate ?? 0}%` }} /></div>
                                        <small>{summary.compliance_completed} of {summary.compliance_total} completed</small>
                                    </div>
                                    <div className="pipeline-strip">
                                        {Object.entries(summary.schools_by_status).map(([status, count]) => <span key={status}>{label(status)} <b>{count}</b></span>)}
                                    </div>
                                </Panel>
                            </div>
                            <Panel title="Deadlines & renewals" action={<WindowSelect days={days} onChange={setDays} />}>
                                <Queue key={days} limit={6} items={[...summary.alerts].sort((a, b) => a.days_remaining - b.days_remaining || a.id - b.id).map(deadlineItem)} go={go} empty="No outstanding deadlines in this window." />
                                <small className="muted">Up to 50 alerts returned by the API.</small>
                            </Panel>
                        </>
                    );
                }}
            </Load>
        </>
    );
}
