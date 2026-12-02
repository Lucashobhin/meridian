import type { School, Task } from '../types';
import { displayName } from './display';
import { type Context, useData, Load, Panel, Empty, Status, Field, Area, Select, str, num, useModal, provider, dateLabel, roleName } from '../ui';

type Contract = {id:number; agreement_id:number; service_name:string; start_date:string; end_date:string; writable:boolean};
type Member = {id:number; full_name:string; role:string};
type Milestone = {id:number; agreement_service_id:number; title:string; phase:string; guidance:string; owner_id:number; coordinator_id:number; due_date:string; is_required:boolean; requires_evidence:boolean; evidence_requirement:string; evidence_task_id:number|null; dependencies:number[]; status:string; blocker:string; progress_note:string; version:number; evidence_ready:boolean};
type Roadmap = {contracts:Contract[]; milestones:Milestone[]; members:Member[]; required_count:number; completed_required:number; blocked_count:number; readiness:string};

export function EstablishmentRoadmap({ctx,school,go}:{ctx:Context;school:School;go:(page:string)=>void}) {
    const modal = useModal(ctx);
    const path = `/establishment/${school.id}`;
    const resource = useData(async signal => {
        const [roadmap,tasks] = await Promise.all([ctx.api.get<Roadmap>(path,signal),ctx.api.get<Task[]>(`/compliance/tasks?school_id=${school.id}`,signal)]);
        return {roadmap,tasks};
    },[ctx.api,ctx.revision,school.id]);
    return <><Panel title="School establishment roadmap">
        <Load resource={resource}>{({roadmap:r,tasks})=>{
            const canWrite=provider(ctx.user);
            const name=(id:number)=>displayName(r.members.find(u=>u.id===id)?.full_name || `User #${id}`);
            const title=(id:number)=>r.milestones.find(m=>m.id===id)?.title || `Checkpoint #${id}`;
            const users=r.members.map(u=>({value:u.id,label:`${displayName(u.full_name)} · ${roleName(u.role)}`}));
            const coordinators=r.members.filter(u=>u.role!=='SCHOOL_ADMIN').map(u=>({value:u.id,label:`${displayName(u.full_name)} · ${roleName(u.role)}`}));
            function plan(c:Contract,m?:Milestone) {
                const choices=tasks.filter(t=>t.agreement_service_id===c.id && t.requires_evidence && !r.milestones.some(other=>other.id!==m?.id && other.evidence_task_id===t.id));
                const dependencies=r.milestones.filter(x=>x.agreement_service_id===c.id);
                modal.open({title:m?'Edit launch checkpoint':'Add launch checkpoint',description:'Define a school-specific checkpoint agreed with the promoter. These are planning records, not statutory approvals.',content:<>
                    <Field name="phase" title="Phase / workstream" maxLength={100} initial={m?.phase}/>
                    <Field name="title" title="Checkpoint" maxLength={150} initial={m?.title}/>
                    <Area name="guidance" title="Agreed guidance and actions" initial={m?.guidance}/>
                    <Select name="owner_id" title="Responsible owner" options={users} initial={m?.owner_id||ctx.user.id}/>
                    <Select name="coordinator_id" title="Provider coordinator" options={coordinators} initial={m?.coordinator_id||ctx.user.id}/>
                    <Field name="due_date" title="Due date" type="date" min={c.start_date} max={c.end_date} initial={m?.due_date}/>
                    <label className="field"><span><input type="checkbox" name="is_required" defaultChecked={m?.is_required??true}/> Required for launch readiness</span></label>
                    <label className="field"><span><input type="checkbox" name="requires_evidence" defaultChecked={m?.requires_evidence??false}/> Requires approved evidence</span></label>
                    <Area name="evidence_requirement" title="Expected evidence (required if evidence is checked)" required={false} initial={m?.evidence_requirement}/>
                    <Select name="evidence_task_id" title="Link existing evidence request (optional until completion)" required={false} initial={m?.evidence_task_id??''} options={choices.map(t=>({value:t.id,label:`${t.title} · ${t.status.replaceAll('_',' ')}`}))}/>
                    <p className="muted">Create evidence requests under the same Establishment Guidance service using Compliance. Link the task here before completing an evidence-required checkpoint.</p>
                    {!m&&<><h3>Prerequisites (optional)</h3>{dependencies.length?dependencies.map(d=><label className="field" key={d.id}><span><input type="checkbox" name="dependency" value={d.id}/> {d.title}</span></label>):<p className="muted">No earlier checkpoints. Create prerequisites first.</p>}</>}
                    {m&&<p className="muted">Prerequisites are fixed after creation to prevent cycles.</p>}
                </>,run:f=>{
                    const body={phase:str(f,'phase'),title:str(f,'title'),guidance:str(f,'guidance'),owner_id:num(f,'owner_id'),coordinator_id:num(f,'coordinator_id'),due_date:str(f,'due_date'),is_required:f.has('is_required'),requires_evidence:f.has('requires_evidence'),evidence_requirement:str(f,'evidence_requirement'),evidence_task_id:num(f,'evidence_task_id')||null};
                    return m?ctx.api.write(`${path}/milestones/${m.id}`,{...body,expected_version:m.version},'PUT'):ctx.api.write(`${path}/milestones`,{...body,agreement_service_id:c.id,dependencies:f.getAll('dependency').map(Number)});
                },success:m?'Checkpoint updated.':'Checkpoint added.'});
            }
            function transition(m:Milestone,status:string,label:string){
                modal.open({title:label,description:m.title,content:<Area name="note" title={status==='BLOCKED'?'Blocker and follow-up action':status==='COMPLETED'?'Completion review and outcome':'Progress / follow-up note'}/>,submit:label,run:f=>ctx.api.write(`${path}/milestones/${m.id}/transition`,{expected_version:m.version,status,note:str(f,'note')}),success:'Checkpoint updated.'});
            }
            if(!r.contracts.length) return <Empty>No approved Establishment Guidance service is contracted for this school. Partnership onboarding is tracked separately.</Empty>;
            return <>
                <p className="muted">Tracks agreed school launch checkpoints separately from partnership onboarding. Completing the roadmap does not change the school stage or certify legal readiness.</p>
                <div className="split"><b>{r.completed_required} of {r.required_count} required checkpoints complete</b><Status value={r.readiness}/></div>
                <div className="track large"><div style={{width:`${r.required_count?100*r.completed_required/r.required_count:0}%`}}/></div>
                <p className="muted">{r.blocked_count} blocked checkpoint(s). Agree required milestones and final readiness review with the school; no statutory checklist is generated automatically.</p>
                {r.contracts.map(c=><section key={c.id} style={{marginTop:16}}>
                    <div className="split"><h3>{displayName(c.service_name)} · Agreement #{c.agreement_id}</h3>{canWrite&&c.writable&&<button className="secondary" onClick={()=>plan(c)}>+ Add checkpoint</button>}</div>
                    {!c.writable&&<p className="muted">Read-only: a current approved establishment agreement and school establishment stage are required for changes.</p>}
                    {!r.milestones.some(m=>m.agreement_service_id===c.id)&&<Empty>No launch checkpoints defined. Agree the roadmap with the promoter first.</Empty>}
                    {r.milestones.filter(m=>m.agreement_service_id===c.id).map(m=>{
                        const prereqs=m.dependencies.every(id=>r.milestones.find(x=>x.id===id)?.status==='COMPLETED');
                        const task=tasks.find(t=>t.id===m.evidence_task_id);
                        return <div className="record" key={m.id} style={{flexWrap:'wrap',alignItems:'flex-start'}}>
                            <div className="grow" style={{minWidth:220}}>
                                <small>{m.phase} · {m.is_required?'Required':'Optional'} · Due {dateLabel(m.due_date)}</small><b>{m.title}</b>
                                <p style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{m.guidance}</p>
                                <small>Owner: {name(m.owner_id)} · Coordinator: {name(m.coordinator_id)}</small>
                                {m.dependencies.length>0&&<small>Prerequisites: {m.dependencies.map(title).join('; ')} · {prereqs?'Complete':'Pending'}</small>}
                                {m.requires_evidence&&<><small>Evidence: {m.evidence_requirement} · {m.evidence_ready?'Approved':'Not yet approved'}</small><small>{task?`Linked request: ${task.title}`:'No evidence request linked'}</small>{canWrite?<button className="secondary" onClick={()=>go(task?`compliance?task=${task.id}`:'compliance')}>{task?'Open evidence request':'Go to compliance to request evidence'}</button>:task&&<button className="secondary" onClick={()=>go('documents')}>Open my documents</button>}</>}
                                {m.blocker&&<p className="notice error">Blocked: {m.blocker}</p>}
                                {m.progress_note&&<small>Latest update: {m.progress_note}</small>}
                            </div>
                            <Status value={m.status}/>
                            {canWrite&&c.writable&&m.status!=='COMPLETED'&&<div className="actions" style={{flexWrap:'wrap'}}>
                                <button className="secondary" onClick={()=>plan(c,m)}>Edit / link evidence</button>
                                <button className="secondary" disabled={!prereqs} onClick={()=>transition(m,'IN_PROGRESS',m.status==='IN_PROGRESS'?'Update progress':'Start / resume')}>{m.status==='IN_PROGRESS'?'Update progress':'Start / resume'}</button>
                                <button className="secondary" onClick={()=>transition(m,'BLOCKED','Record blocker')}>Record blocker</button>
                                <button disabled={m.status!=='IN_PROGRESS'||!prereqs||!m.evidence_ready} onClick={()=>transition(m,'COMPLETED','Complete checkpoint')}>Complete</button>
                            </div>}
                        </div>;
                    })}
                </section>)}
            </>;
        }}</Load>
    </Panel>{modal.element}</>;
}
