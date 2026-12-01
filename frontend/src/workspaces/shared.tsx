import { useState } from 'react';
import { displayName } from '../components/display';
import type { Alert, School } from '../types';
import { dateLabel, Empty, label } from '../ui';
export type Navigate = (path: string) => void;
export type QueueItem = {
    key: string;
    title: string;
    detail: string;
    state: string;
    route: string;
    action: string;
    urgent?: boolean;
    dueDate?: string;
    priority?: number;
};
export function schoolName(schools: School[], id: number) {
    return displayName(schools.find(school => school.id === id)?.name || `School #${id}`);
}
export function alertRoute(alert: Alert) {
    switch (alert.type) {
        case 'RENEWAL': return `agreements?agreement=${alert.id}`;
        case 'MILESTONE': return `schools?school=${alert.school_id}`;
        case 'PTA_ACTION': return `pta?school=${alert.school_id}`;
        default: return `compliance?task=${alert.id}`;
    }
}
export function deadlineText(alert: Alert) {
    if (alert.days_remaining < 0)
        return `${-alert.days_remaining} days overdue`;
    if (alert.days_remaining === 0)
        return 'Due today';
    return `${alert.days_remaining} days remaining`;
}
export function deadlineItem(alert: Alert): QueueItem {
    return {
        key: `${alert.type}-${alert.id}`,
        title: alert.type === 'RENEWAL' ? displayName(alert.title) : alert.title,
        detail: `${displayName(alert.school_name)} · ${label(alert.type)} · ${dateLabel(alert.due_date)}`,
        state: deadlineText(alert),
        urgent: alert.days_remaining <= 0,
        dueDate: alert.due_date,
        priority: alert.days_remaining < 0 ? 0 : alert.days_remaining === 0 ? 1 : 4,
        route: alertRoute(alert),
        action: 'View',
    };
}
export function Queue({ items, go, empty, limit }: {
    items: QueueItem[];
    go: Navigate;
    empty: string;
    limit?: number;
}) {
    const [expanded, setExpanded] = useState(false);
    const visible = limit && !expanded ? items.slice(0, limit) : items;
    if (!items.length)
        return <Empty>{empty}</Empty>;
    return (<>
        <ul className="work-list">
            {visible.map(item => (<li className="work-row" key={item.key}>
                <div className="work-title">
                    <b>{item.title}</b>
                    <small>{item.detail}</small>
                </div>
                <span className={`work-state ${item.urgent ? 'danger-text' : ''}`}>{item.state}</span>
                <button className="secondary" onClick={() => go(item.route)}>{item.action}</button>
            </li>))}
        </ul>
        {limit !== undefined && items.length > limit && (<div className="queue-footer">
            <small>Showing {visible.length} of {items.length}</small>
            <button className="text-btn" aria-expanded={expanded} onClick={() => setExpanded(v => !v)}>
                {expanded ? 'Show less' : `Show all (${items.length})`}
            </button>
        </div>)}
    </>);
}
export function WindowSelect({ days, onChange }: {
    days: string;
    onChange: (days: string) => void;
}) {
    return (<label className="inline-field">
        Deadline window
        <select value={days} onChange={e => onChange(e.target.value)}>
            {[7, 30, 60, 90].map(n => <option value={n} key={n}>{n} days</option>)}
        </select>
    </label>);
}
