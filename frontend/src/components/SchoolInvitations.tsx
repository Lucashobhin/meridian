import { useState, useRef, type FormEvent } from 'react';
import type { School } from '../types';
import { type Context, Panel, Load, useData, errorText } from '../ui';

type Invitation = { id: number; full_name: string; email: string; status: string; expires_at: string; accepted_user_id: number | null };
type Created = { invitation: Invitation; token: string };
function expiry(value: string) { return new Date(/(?:Z|[+-]\d\d:\d\d)$/.test(value) ? value : value + 'Z'); }

export function SchoolInvitations({ ctx, school }: { ctx: Context; school: School }) {
    const path = `/school-invitations/schools/${school.id}`;
    const resource = useData(signal => ctx.api.get<Invitation[]>(path, signal), [ctx.api, school.id]);
    const [link, setLink] = useState('');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [copied, setCopied] = useState(false);
    const pending = useRef(false);
    const allowed = school.status === 'ONBOARDING' || school.status === 'ACTIVE';
    async function issue(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (pending.current) return;
        const form = new FormData(event.currentTarget);
        pending.current = true; setBusy(true); setError(''); setLink(''); setCopied(false);
        try {
            const result = await ctx.api.write<Created>(path, { full_name: String(form.get('full_name')).trim(), email: String(form.get('email')).trim() });
            setLink(`${location.origin}${location.pathname}#accept-invitation?token=${encodeURIComponent(result.token)}`);
            resource.retry();
        } catch (e) { setError(errorText(e)); }
        finally { pending.current = false; setBusy(false); }
    }
    async function revoke(id: number) {
        if (pending.current || !window.confirm('Revoke this pending invitation? The link will stop working.')) return;
        pending.current = true; setBusy(true); setError('');
        try { await ctx.api.write(`${path}/${id}/revoke`); setLink(''); resource.retry(); }
        catch (e) { setError(errorText(e)); }
        finally { pending.current = false; setBusy(false); }
    }
    return <Panel title="School portal access" action={<button className="secondary" disabled={busy} onClick={resource.retry}>Refresh</button>}>
        <p className="muted">Invite an authorized school representative. They choose their own password and are linked to this school when they accept.</p>
        {!allowed && <p className="muted">Invitations become available after agreement approval.</p>}
        {error && <div className="notice error" role="alert">{error}</div>}
        {allowed && <form onSubmit={issue}><fieldset disabled={busy}>
            <div className="form-grid">
                <label className="field"><span>Representative name</span><input name="full_name" maxLength={100} defaultValue={school.contact_name} required /></label>
                <label className="field"><span>Representative email</span><input name="email" type="email" maxLength={255} defaultValue={school.contact_email} required /></label>
            </div><button>{busy ? 'Working…' : 'Create invitation link'}</button>
        </fieldset></form>}
        {link && <div className="notice" role="status">
            <b>Invitation created — expires in 48 hours</b>
            <p>Share this private link securely with the intended representative. It is shown only now; Meridian does not send email in this slice.</p>
            <label className="field"><span>One-time setup link</span><input readOnly value={link} onFocus={e => e.target.select()} /></label>
            <button className="secondary" type="button" onClick={async () => { try { await navigator.clipboard.writeText(link); setCopied(true); } catch { setError('Select the link and copy it manually.'); } }}>{copied ? 'Copied' : 'Copy link'}</button>
            <button className="secondary" type="button" onClick={() => setLink('')}>Hide link</button>
        </div>}
        <Load resource={resource}>{items => <>
            {items.length === 0 && <p className="muted">No invitations issued yet. Existing assigned school accounts continue to work.</p>}
            {items.map(item => <div className="record" key={item.id}>
                <div className="grow"><b>{item.full_name}</b><small>{item.email}</small><small>{item.status === 'PENDING' && expiry(item.expires_at).getTime() <= Date.now() ? 'Expired — revoke before issuing again' : item.status} · Expires {expiry(item.expires_at).toLocaleString()}</small>{item.accepted_user_id && <small>Assigned user ID {item.accepted_user_id}</small>}</div>
                {item.status === 'PENDING' && <button className="secondary" disabled={busy} onClick={() => revoke(item.id)}>Revoke</button>}
            </div>)}
        </>}</Load>
    </Panel>;
}
