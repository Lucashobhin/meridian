import type { Milestone, Task } from '../types';
import { type Context, useData, Load, Empty, Area, Select, str, num, useModal } from '../ui';

function BaselineEvidence({ctx, milestone, schoolId}: {ctx: Context; milestone: Milestone; schoolId: number}) {
    const resource = useData(async signal => {
        const tasks = await ctx.api.get<Task[]>(`/compliance/tasks?school_id=${schoolId}&status=COMPLETED`, signal);
        return tasks.filter(t => t.agreement_id === milestone.agreement_id && t.requires_evidence);
    }, [ctx.api, ctx.revision, milestone.agreement_id, schoolId]);
    return <Load resource={resource}>{tasks => tasks.length ? <Select name="evidence_task_id" title="Approved baseline evidence request" options={tasks.map(t => ({value:t.id, label:`${t.title} · Request #${t.id}`}))}/> : <Empty>No completed evidence requests for this agreement. Request the baseline records in Compliance and approve the submission first.</Empty>}</Load>;
}

export function OnboardingCompletion({ctx, milestone: m, schoolId}: {ctx:Context; milestone:Milestone; schoolId:number}) {
    const modal=useModal(ctx);
    const manual=m.code.startsWith('V2_NEW_');
    const baseline=m.code==='V2_OP_BASELINE';
    const portal=m.code==='V2_OP_PORTAL';
    return <>
        <button className="secondary" onClick={()=>modal.open({title:'Complete milestone',description:m.title,content:<>
            {baseline && <BaselineEvidence ctx={ctx} milestone={m} schoolId={schoolId}/>}
            {portal && <p className="muted">An active school administrator must be assigned to this school. Use School portal access to invite the representative or ask an administrator to assign an existing account.</p>}
            <Area name="completion_note" title="Completion note" required={!manual}/>
        </>,run:f=>{
            const note=str(f,'completion_note');
            const task=baseline?num(f,'evidence_task_id'):undefined;
            if(baseline && !task) throw new Error('Select a completed baseline evidence request first.');
            return ctx.api.write(`/milestones/${m.id}/complete`,{completion_note:note||undefined,evidence_task_id:task});
        },success:'Milestone completed. Partnership readiness updated.',submit:'Complete milestone'})}>Complete</button>
        {modal.element}
    </>;
}
