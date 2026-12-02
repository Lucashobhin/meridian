import { displayName } from '../components/display';
import { OfferingActions } from '../components/PackageOffering';
import type { Service, Package } from '../types';
import { type Context, useData, Load, Heading, Panel, Empty, Status, Field, Area, fields, str, money, useModal } from '../ui';
export function Catalog({ ctx }: {
    ctx: Context;
}) {
    const modal = useModal(ctx);
    const r = useData(async (s) => {
        const [services, packages] = await Promise.all([ctx.api.paged<Service>('/catalog/services', s), ctx.api.paged<Package>('/catalog/packages', s)]);
        return { services, packages };
    }, [ctx.api, ctx.revision]);
    return <>
        <Heading title="Services & packages" description="Standard offerings and commercial bundles used to prepare agreements." />
        <Load resource={r}>
            {({ services, packages }) => <>
                <Panel title="Service packages" action={ctx.user.role === 'ADMIN' && <button disabled={!services.some(s => s.is_active)} onClick={() => modal.open({
                    title: 'Create package', content: <>
                        <Field name="name" title="Package name" maxLength={120} />
                        <Area name="description" title="Description" />
                        <Field name="annual_fee" title="Annual fee (INR)" type="number" min={0} step="0.01" />
                        <Field name="pricing_basis" title="Pricing basis" initial="Annual (INR)" maxLength={120} />
                        <Area name="support_limits" title="Support limits" />
                        <Area name="exclusions" title="Exclusions" />
                        <b>Included services</b>
                        <div className="check-list">
                            {services.filter(s => s.is_active).map(s => <label className="check" key={s.id}>
                                <input type="checkbox" name="service_ids" value={s.id} />
                                {displayName(s.name)}
                            </label>)}
                        </div>
                    </>, run: f => {
                        const ids = f.getAll('service_ids').map(Number);
                        if (!ids.length)
                            throw new Error('Select at least one included service.');
                        return ctx.api.write('/catalog/packages', { ...fields(f, ['name', 'description', 'annual_fee', 'pricing_basis', 'support_limits', 'exclusions']), service_ids: ids });
                    }, success: 'Package created.'
                })}>+ Create package</button>}>
                    <div className="package-grid">
                        {packages.map(p => <article className="package" key={p.id}>
                            <div className="split">
                                <h3>{displayName(p.name)}</h3>
                                <Status value={p.is_active ? 'ACTIVE' : 'INACTIVE'} />
                            </div>
                            <strong>{money(p.annual_fee)}</strong>
                            <small>{p.pricing_basis}</small>
                            <p>{p.description}</p>
                            <h4>Included services</h4>
                            <ul>
                                {p.service_ids.map(id => <li key={id}>{displayName(services.find(s => s.id === id)?.name || `Service #${id}`)}</li>)}
                            </ul>
                            <small>Support limits</small>
                            <p>{p.support_limits}</p>
                            <small>Exclusions</small>
                            <p>{p.exclusions}</p>
                            <OfferingActions ctx={ctx} packageId={p.id} />
                        </article>)}
                    </div>
                    {!packages.length && <Empty>No packages configured.</Empty>}
                </Panel>
                <Panel title="Service catalog" action={ctx.user.role === 'ADMIN' && <button onClick={() => modal.open({
                    title: 'Create service', content: <>
                        <Field name="name" title="Service name" maxLength={120} />
                        <Field name="category" title="Category" maxLength={80} />
                        <Area name="description" title="Scope" />
                        <Area name="provider_responsibility" title="Provider obligations" />
                        <Area name="school_responsibility" title="School obligations" />
                        <Area name="exclusions" title="Exclusions" />
                    </>, run: f => ctx.api.write('/catalog/services', fields(f, ['name', 'category', 'description', 'provider_responsibility', 'school_responsibility', 'exclusions'])), success: 'Service created.'
                })}>+ Create service</button>}>
                    {!services.length ? <Empty>No services configured.</Empty> : services.map(s => <article className="matrix" key={s.id}>
                        <div className="split">
                            <h3>{displayName(s.name)}</h3>
                            <Status value={s.is_active ? 'ACTIVE' : 'INACTIVE'} />
                        </div>
                        <small>{s.category}</small>
                        <p>{s.description}</p>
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
        </Load>
        {modal.element}
    </>;
}
