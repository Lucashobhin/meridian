import { useState, useRef, useEffect, type FormEvent } from 'react';
import { Api } from '../api';
import { Brand } from '../layouts/WorkspaceLayout';
import { errorText } from '../ui';

export function AcceptInvitation() {
    const [token] = useState(() => new URLSearchParams(location.hash.split('?')[1] || '').get('token') || '');
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    const [accepted, setAccepted] = useState(false);
    const pending = useRef(false);
    // Remove the secret from the address bar and history, keeping it only in component memory.
    useEffect(() => { history.replaceState(null, '', location.pathname + location.search + '#accept-invitation'); }, []);
    async function submit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (pending.current) return;
        const form = new FormData(event.currentTarget);
        const password = String(form.get('password'));
        if (password !== String(form.get('confirm'))) { setError('Passwords do not match.'); return; }
        pending.current = true; setBusy(true); setError('');
        try { await new Api('').write('/school-invitations/accept', { token, password }); setAccepted(true); }
        catch (e) { setError(errorText(e)); }
        finally { pending.current = false; setBusy(false); }
    }
    return <main className="signin-page"><div className="signin-content"><Brand subtitle="School partnership management" /><div className="signin-form">
        <h1>{accepted ? 'School account created' : 'Set up your school account'}</h1>
        {accepted ? <><p>Your account is now assigned to the invited school. Sign in using the email your partnership provider invited and your new password.</p><button onClick={() => { sessionStorage.removeItem('meridian_token'); location.replace(location.pathname + location.search); }}>Go to sign in</button></> : <>
            <p className="muted">Choose a private password. Your partnership provider will never see it.</p>
            {error && <div className="notice error" role="alert">{error}</div>}
            {!token ? <p>This link is missing its invitation secret. Reopen the original invitation or contact your partnership provider.</p> : <form onSubmit={submit}><fieldset disabled={busy}>
                <label className="field"><span>New password (12–128 characters)</span><input name="password" type="password" autoComplete="new-password" minLength={12} maxLength={128} required /></label>
                <label className="field"><span>Confirm password</span><input name="confirm" type="password" autoComplete="new-password" minLength={12} maxLength={128} required /></label>
                <button className="wide">{busy ? 'Creating account…' : 'Accept invitation'}</button>
            </fieldset></form>}
        </>}
    </div></div></main>;
}
