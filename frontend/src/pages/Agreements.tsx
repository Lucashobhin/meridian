import { displayName } from '../components/display';
import { useState } from 'react';
import type { School, Agreement, Package } from '../types';
import { type Context, useData, Load, Heading, Panel, Empty, Status, Field, Area, Select, schoolOpts, SchoolFilter, provider, dateLabel, money, today, str, num, optional, useModal, param, useReveal } from '../ui';
function AgreementFields({ schools, packages }: {
    schools: School[];
    packages: Package[];
}) {
    const [pkg, setPkg] = useState('');
    const p = packages.find(p => p.id === Number(pkg));
    const end = new Date();
    end.setFullYear(end.getFullYear() + 1);
    const endDate = `${end.getFullYear()}-${String(end.getMonth() + 1).padStart(2, '0')}-${String(end.getDate()).padStart(2, '0')}`;
    return <>
        <Select name="school_id" title="Qualified school" options={schoolOpts(schools)} />
        <Select
            name="package_id"
            title="Service package"
            options={packages.map(p => ({ value: p.id, label: `${displayName(p.name)} · ${money(p.annual_fee)}` }))}
            value={pkg}
            onChange={setPkg}
        />
        {p && <div className="callout">
            <b>{displayName(p.name)}</b>
            <p>{p.description}</p>
            <small>{p.pricing_basis} · {p.service_ids.length} services</small>
        </div>}
        <div className="form-grid">
            <Field name="start_date" title="Start date" type="date" initial={today()} />
            <Field name="end_date" title="End date" type="date" initial={endDate} />
        </div>
        <Field name="renewal_date" title="Renewal review date" type="date" required={false} />
        <div key={pkg}>
            <Field
                name="annual_fee"
                title="Annual fee (INR)"
                type="number"
                min={0}
                step="0.01"
                initial={p?.annual_fee}
                required={false}
            />
            <Area name="support_limits" title="Support limits" initial={p?.support_limits} required={false} />
            <Area name="exclusions" title="Exclusions" initial={p?.exclusions} required={false} />
        </div>
    </>;
}
export function Agreements({ ctx }: {
    ctx: Context;
}) {
    const [school, setSchool] = useState(() => param('school'));
    const [selected, setSelected] = useState<number | null>(() => Number(param("agreement")) || null);
    const modal = useModal(ctx);
    const r = useData(async (s) => {
        const [schools, agreements, packages] = await Promise.all([ctx.api.paged<School>('/schools', s), ctx.api.get<Agreement[]>('/agreements', s), ctx.api.paged<Package>('/catalog/packages', s)]);
        return { schools, agreements, packages };
    }, [ctx.api, ctx.revision]);
    useReveal(selected, !r.loading && r.data !== null, "agreement-detail");
    return <>
        <Heading title="Service agreements" description="Commercial terms, contracted scope and responsibility matrices." />
        <Load resource={r}>
            {({ schools, agreements, packages }) => {
                const qualified = schools.filter(s => s.status === 'QUALIFIED');
                const active = packages.filter(p => p.is_active);
                const a = agreements.find(a => a.id === selected);
                const name = (id: number) => displayName(schools.find(s => s.id === id)?.name || `School #${id}`);
                return <>
                    <Panel title="Agreement register" action={provider(ctx.user) && <button disabled={!qualified.length || !active.length} onClick={() => modal.open({
                        title: 'Create draft agreement', description: 'Terms are captured from the package at creation. Confirm all details before saving.', content: <AgreementFields schools={qualified} packages={active} />, run: async (f, key) => {
                            const a = await ctx.api.write<Agreement>('/agreements', { school_id: num(f, 'school_id'), package_id: num(f, 'package_id'), start_date: str(f, 'start_date'), end_date: str(f, 'end_date'), renewal_date: optional(f, 'renewal_date'), annual_fee: optional(f, 'annual_fee'), support_limits: optional(f, 'support_limits'), exclusions: optional(f, 'exclusions') }, 'POST', key);
                            setSelected(a.id);
                        }, success: 'Agreement draft created.'
                    })}>+ Create agreement</button>}>
                        <div className="filters">
                            <SchoolFilter schools={schools} value={school} onChange={setSchool} />
                        </div>
                        {provider(ctx.user) && !qualified.length && <p className="muted">Qualify a school before creating an agreement.</p>}
                        {!agreements.filter(a => !school || a.school_id === Number(school)).length ? <Empty>No agreements in this scope.</Empty> : agreements.filter(a => !school || a.school_id === Number(school)).map(a => <div className="record" key={a.id}>
                            <div className="grow">
                                <b>{name(a.school_id)}</b>
                                <small>AGR-{a.id} · {displayName(a.package_name)}</small>
                            </div>
                            <div>
                                <b>{money(a.annual_fee)}</b>
                                <small>Renewal {dateLabel(a.renewal_date)}</small>
                            </div>
                            <Status value={a.status} />
                            <button className="secondary" onClick={() => setSelected(a.id)}>View terms</button>
                        </div>)}
                    </Panel>
                    {a && <>
                        <Panel id="agreement-detail" title={`${name(a.school_id)} · AGR-${a.id}`} action={<Status value={a.status} />}>
                            <div className="detail-grid">
                                <div>
                                    <small>Package snapshot</small>
                                    <b>{displayName(a.package_name)}</b>
                                </div>
                                <div>
                                    <small>Annual fee</small>
                                    <b>{money(a.annual_fee)}</b>
                                    <span>{a.pricing_basis}</span>
                                </div>
                                <div>
                                    <small>Agreement term</small>
                                    <b>{dateLabel(a.start_date)} – {dateLabel(a.end_date)}</b>
                                </div>
                                <div>
                                    <small>Renewal review</small>
                                    <b>{dateLabel(a.renewal_date)}</b>
                                </div>
                                <div>
                                    <small>Support limits</small>
                                    <span>{a.support_limits}</span>
                                </div>
                                <div>
                                    <small>Exclusions</small>
                                    <span>{a.exclusions}</span>
                                </div>
                            </div>
                            {ctx.user.role === 'ADMIN' && a.status === 'DRAFT' && <div className="actions">
                                <button disabled={schools.find(s => s.id === a.school_id)?.status !== 'QUALIFIED'} onClick={() => modal.open({ title: 'Approve agreement', description: 'Approval locks the agreed terms, moves the school into onboarding and generates required milestones. This action cannot be undone in the prototype.', submit: 'Approve agreement', run: (_, key) => ctx.api.write(`/agreements/${a.id}/approve`, undefined, 'POST', key), success: 'Agreement approved. Onboarding milestones generated.' })}>Approve agreement</button>
                            </div>}
                        </Panel>
                        <Panel title="Responsibility matrix">
                            <p className="muted">Contracted service snapshots are independent of the current catalog.</p>
                            {a.services.map(s => <article className="matrix" key={s.id}>
                                <div className="split">
                                    <h3>{displayName(s.service_name)}</h3>
                                    <span className="muted">{s.category}</span>
                                </div>
                                <p>{s.scope}</p>
                                <div className="two-col">
                                    <div className="callout">
                                        <b>Provider obligations</b>
                                        <p>{s.provider_responsibility}</p>
                                    </div>
                                    <div className="callout">
                                        <b>School obligations</b>
                                        <p>{s.school_responsibility}</p>
                                    </div>
                                </div>
                                <small>Exclusions: {s.exclusions}</small>
                            </article>)}
                        </Panel>
                    </>}
                </>;
            }}
        </Load>
        {modal.element}
    </>;
}
