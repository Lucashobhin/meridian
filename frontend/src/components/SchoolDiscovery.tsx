import type { School } from '../types';
import { type Context, useData, Load, Panel, Status, Area, Field, fields, str, useModal, today, dateLabel } from '../ui';

const sections = [
    { title: 'Lead information', fields: [['lead_source', 'Lead source / referral'], ['initial_requirements', 'Initial requirements']] },
    { title: 'School and promoter assessment', fields: [['promoter_objectives', 'Promoter objectives'], ['affiliation', 'Current or proposed board / affiliation'], ['infrastructure_readiness', 'Land, building and infrastructure readiness'], ['funding_readiness', 'Funding readiness'], ['decision_authority', 'Promoter authority / decision maker']] },
    { title: 'Partnership suitability', fields: [['needs', 'Requested services and needs'], ['constraints', 'Constraints (or none identified)'], ['scope_fit', 'Assessment of fit with our service scope'], ['capacity_assessment', 'Provider capacity assessment'], ['expectations', 'Expectations and boundaries']] },
] as const;
const fieldNames = sections.flatMap(s => s.fields.map(f => f[0]));
type DiscoveryField = typeof fieldNames[number];
type Discovery = Record<DiscoveryField, string> & { id: number; version: number; owner_id: number; decision: 'PENDING' | 'NURTURE' | 'DECLINED' | 'QUALIFIED'; decision_reason: string; follow_up_date: string | null; updated_at: string };
type DiscoveryView = { school: School; discovery: Discovery | null };

export function SchoolDiscovery({ ctx, school, go }: { ctx: Context; school: School; go: (page: string) => void }) {
    const modal = useModal(ctx);
    const path = `/school-discoveries/${school.id}`;
    const resource = useData(signal => ctx.api.get<DiscoveryView>(path, signal), [ctx.api, ctx.revision, school.id]);
    return <>
        <Panel title="Discovery & qualification">
            <Load resource={resource}>{({ school: current, discovery: d }) => {
                const editable = current.status === 'PROSPECT';
                const complete = d && (['promoter_objectives','needs','constraints','scope_fit'] as const).every(f => d[f].trim());
                return <>
                    <p className="muted">Record the discovery conversation before preparing a proposal. School stage and partnership status are separate.</p>
                    {d ? <>
                        <div className="record"><div className="grow"><b>Assessment decision</b><small>Responsible provider: {d.owner_id === ctx.user.id ? ctx.user.full_name : `User #${d.owner_id}`}</small>{d.decision_reason && <p>{d.decision_reason}</p>}{d.follow_up_date && <small>Follow up: {dateLabel(d.follow_up_date)}</small>}</div><Status value={d.decision}/></div>
                        {sections.map(section => <section key={section.title}><h3>{section.title}</h3><div className="detail-grid">{section.fields.map(([name, label]) => <div key={name}><small>{label}</small><span style={{whiteSpace:'pre-wrap', overflowWrap:'anywhere'}}>{d[name] || 'Not recorded'}</span></div>)}</div></section>)}
                    </> : <p>{editable ? 'No discovery assessment yet. Start by recording the lead source and initial requirements.' : 'Legacy partnership — no discovery record was required when this school qualified.'}</p>}
                    {editable && <>
                        <p className="muted">To qualify, record promoter objectives, needs, constraints and scope fit. Record “none identified” when appropriate. No automated eligibility judgment is made.</p>
                        <div className="actions">
                            <button onClick={() => modal.open({title: d ? 'Edit discovery assessment' : 'Start discovery assessment', description: 'Save information progressively. Editing an assessment resets its non-final decision to pending.', content: <>{sections.map(section => <div key={section.title}><h3>{section.title}</h3>{section.fields.map(([name,label]) => <Area key={name} name={name} title={label} required={false} initial={d?.[name] || ''}/>)}</div>)}</>, run: f => ctx.api.write(path, {...fields(f, fieldNames), expected_version:d?.version || 0}), success:'Discovery assessment saved.'})}>{d ? 'Edit assessment' : 'Start discovery'}</button>
                            {d && ([['QUALIFIED','Qualify school'],['NURTURE','Follow up later'],['DECLINED','Decline'],['PENDING','Return to assessment']] as const).filter(([decision]) => decision !== d.decision).map(([decision,label]) => <button key={decision} className="secondary" disabled={decision === 'QUALIFIED' && !complete} onClick={() => modal.open({title:label, description: decision === 'QUALIFIED' ? 'Confirm the school fits our scope and proceed to proposal preparation.' : 'Record the business decision and reason. The school remains a prospect.', content:<><Area name="reason" title="Decision reason"/>{decision === 'NURTURE' && <Field name="follow_up_date" title="Follow-up date" type="date" min={today()}/>}</>, submit:label, run:f=>ctx.api.write(`${path}/decision`,{expected_version:d.version,decision,reason:str(f,'reason'),follow_up_date:decision === 'NURTURE' ? str(f,'follow_up_date') : null}),success:decision === 'QUALIFIED' ? 'School qualified. Prepare the agreement next.' : 'Discovery decision recorded.'})}>{label}</button>)}
                        </div>
                    </>}
                    {current.status === 'QUALIFIED' && <div className="actions"><button onClick={()=>go(`agreements?school=${school.id}`)}>Prepare proposal / agreement</button></div>}
                </>;
            }}</Load>
        </Panel>
        {modal.element}
    </>;
}
