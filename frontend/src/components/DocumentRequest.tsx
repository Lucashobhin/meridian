import { useState } from 'react';
import type { Agreement, School, Task, Assignee, Member } from '../types';
import { type Context, type ActionSpec, Area, Field, Select, Load, useData, str, num, today } from '../ui';
import { displayName } from './display';

function RequestFields({ ctx, schools, agreements }: {
    ctx: Context;
    schools: School[];
    agreements: Agreement[];
}) {
    const [schoolId, setSchoolId] = useState('');
    const [serviceId, setServiceId] = useState('');
    const eligible = agreements.filter(a => a.status === 'APPROVED' && a.services.length > 0);
    const schoolOptions = schools.filter(s => ['ACTIVE', 'ONBOARDING'].includes(s.status)
        && eligible.some(a => a.school_id === s.id));
    const contracts = eligible.filter(a => a.school_id === Number(schoolId));
    const agreement = contracts.find(a => a.services.some(s => s.id === Number(serviceId)));
    const members = useData(async signal => {
        if (ctx.user.role !== 'ADMIN' || !schoolId) return [];
        const [users, links] = await Promise.all([
            ctx.api.get<Assignee[]>('/schools/assignees', signal),
            ctx.api.get<Member[]>(`/schools/${schoolId}/memberships`, signal),
        ]);
        return users.filter(u => u.role === 'SCHOOL_ADMIN' && links.some(m => m.user_id === u.id));
    }, [ctx.api, ctx.user.role, schoolId]);

    return (
        <>
            <Select name="school_id" title="School" value={schoolId}
                options={schoolOptions.map(s => ({ value: s.id, label: displayName(s.name) }))}
                onChange={value => { setSchoolId(value); setServiceId(''); }} />
            {!schoolOptions.length && <p className="muted">No assigned schools have an approved delivery agreement.</p>}
            <Select name="agreement_service_id" title="Contracted service" value={serviceId}
                options={contracts.flatMap(a => a.services.map(s => ({
                    value: s.id,
                    label: `${displayName(s.service_name)} · ${displayName(a.package_name)} (AGR-${a.id})`,
                })))} onChange={setServiceId} />
            <Field name="title" title="Document requested" maxLength={150} />
            <Area name="description" title="Instructions for the school" />
            <div key={serviceId}>
                <Field name="due_date" title="Due date" type="date" min={agreement?.start_date}
                    max={agreement?.end_date} initial={agreement && today() < agreement.start_date
                        ? agreement.start_date : agreement && today() > agreement.end_date
                            ? agreement.end_date : today()} />
            </div>
            {schoolId && (ctx.user.role === 'ADMIN' ? (
                <Load resource={members}>{users => (
                    <>
                        <Select key={schoolId} name="assigned_to" title="School administrator"
                            options={users.map(u => ({ value: u.id, label: `${displayName(u.full_name)} (#${u.id})` }))} />
                        {!users.length && <p className="muted">Assign a school administrator in the school team first.</p>}
                    </>
                )}</Load>
            ) : (
                <div key={schoolId}>
                    <Field name="assigned_to" title="School administrator user ID" type="number" min={1} step="1" />
                    <small className="muted">Ask your company administrator for this school's administrator ID. The API checks account activity and school access, not the school-admin role specifically. Confirm the ID with your administrator.</small>
                </div>
            ))}
            <div className="document-rule">Supporting evidence is required. The task can be completed only after provider approval.</div>
        </>
    );
}

export function documentRequest(ctx: Context, schools: School[], agreements: Agreement[], onCreated?: (task: Task) => void): ActionSpec {
    return {
        title: 'Request document',
        description: 'Create a document obligation under an approved service agreement.',
        submit: 'Send request',
        content: <RequestFields ctx={ctx} schools={schools} agreements={agreements} />,
        run: async form => {
            const schoolId = num(form, 'school_id');
            const serviceId = num(form, 'agreement_service_id');
            const assignedTo = num(form, 'assigned_to');
            const school = schools.find(s => s.id === schoolId && ['ACTIVE', 'ONBOARDING'].includes(s.status));
            const agreement = agreements.find(a => a.school_id === schoolId && a.status === 'APPROVED'
                && a.services.some(s => s.id === serviceId));
            if (!school || !agreement) throw new Error('Choose a school and its approved contracted service.');
            if (!Number.isSafeInteger(assignedTo) || assignedTo <= 0) throw new Error('Choose a valid school administrator ID.');
            const task = await ctx.api.write<Task>('/compliance/tasks', {
                agreement_service_id: serviceId,
                title: str(form, 'title'),
                description: str(form, 'description'),
                assigned_to: assignedTo,
                due_date: str(form, 'due_date'),
                requires_evidence: true,
            });
            onCreated?.(task);
        },
        success: 'Document requested. It is now available in the school portal.',
    };
}
