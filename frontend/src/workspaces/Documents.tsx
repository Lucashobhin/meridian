import { useState } from 'react';
import type { Task, Evidence } from '../types';
import { type Context, Heading, Panel, Load, Empty, Status, useData, useModal, dateLabel, errorText, param } from '../ui';
import { evidenceUpload } from '../components/EvidenceUpload';

export function Documents({ ctx }: { ctx: Context }) {
    const modal = useModal(ctx);
    const [downloadError, setDownloadError] = useState('');
    const [downloading, setDownloading] = useState<number | null>(null);
    const selected = Number(param('task'));
    const resource = useData(async signal => {
        const [tasks, evidence] = await Promise.all([
            ctx.api.get<Task[]>('/compliance/tasks', signal),
            ctx.api.get<Evidence[]>('/evidence', signal),
        ]);
        return { tasks: tasks.filter(t => t.requires_evidence), evidence };
    }, [ctx.api, ctx.revision]);

    async function download(document: Evidence) {
        setDownloading(document.id);
        setDownloadError('');
        try {
            await ctx.api.download(`/evidence/${document.id}/download`, document.original_filename);
            ctx.notify('Evidence download started.');
        } catch (error) {
            setDownloadError(errorText(error));
        } finally {
            setDownloading(null);
        }
    }

    return (
        <>
            <Heading title="Documents" description="Respond to document requests and track provider review."
                action={<button className="secondary" onClick={resource.retry}>Refresh</button>} />
            {downloadError && <div className="notice error" role="alert">{downloadError}</div>}
            <Load resource={resource}>{({ tasks, evidence }) => {
                const ordered = [...tasks].sort((a, b) => Number(b.id === selected) - Number(a.id === selected)
                    || a.due_date.localeCompare(b.due_date) || a.id - b.id);
                const groups = [
                    { title: 'Action required', tasks: ordered.filter(t => ['PENDING', 'IN_PROGRESS'].includes(t.status)), empty: 'No documents awaiting submission.' },
                    { title: 'Under review', tasks: ordered.filter(t => t.status === 'UNDER_REVIEW'), empty: 'No documents awaiting provider review.' },
                    { title: 'Approved', tasks: ordered.filter(t => t.status === 'COMPLETED'), empty: 'No approved document requests yet.' },
                ];
                return groups.map((group, index) => (
                    <Panel key={group.title} title={`${group.title} (${group.tasks.length})`}>
                        {!group.tasks.length ? <Empty>{group.empty}</Empty> : group.tasks.map(task => {
                            const history = evidence.filter(e => e.task_id === task.id).sort((a, b) => b.id - a.id);
                            const latest = history[0];
                            return (
                                <article key={task.id} className={`document-row ${task.id === selected ? 'document-selected' : ''}`}>
                                    <div className="document-main">
                                        <b>{task.title}</b>
                                        <p>{task.description}</p>
                                        <small>Due {dateLabel(task.due_date)} · {task.assigned_to === ctx.user.id ? 'Assigned to you' : 'School obligation'}</small>
                                        {task.is_overdue && <small className="danger-text">Overdue</small>}
                                        {index === 0 && latest?.status === 'REJECTED' && (
                                            <p className="document-correction">Correction requested: {latest.review_reason}</p>
                                        )}
                                        {latest && <small>Latest submission: {latest.original_filename} · {dateLabel(latest.created_at)}</small>}
                                    </div>
                                    <div className="document-actions">
                                        {index === 0 ? <button onClick={() => modal.open(evidenceUpload(ctx, task))}>{latest?.status === 'REJECTED' ? 'Upload correction' : 'Upload'}</button>
                                            : <Status value={index === 1 ? 'UNDER_REVIEW' : 'APPROVED'} />}
                                        {latest && <button className="secondary" disabled={downloading !== null} onClick={() => download(latest)}>{downloading === latest.id ? 'Downloading…' : 'Download'}</button>}
                                    </div>
                                    {history.length > 1 && <details className="document-history"><summary>Submission history ({history.length})</summary>
                                        {history.map(item => <div className="record" key={item.id}>
                                            <div className="grow"><b>{item.original_filename}</b><small>{dateLabel(item.created_at)}{item.review_reason ? ` · ${item.review_reason}` : ''}</small></div>
                                            <Status value={item.status} />
                                            <button className="secondary" disabled={downloading !== null} onClick={() => download(item)}>Download</button>
                                        </div>)}
                                    </details>}
                                </article>
                            );
                        })}
                    </Panel>
                ));
            }}</Load>
            {modal.element}
        </>
    );
}
