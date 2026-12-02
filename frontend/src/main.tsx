import { useState, useEffect, useMemo, useRef, type FormEvent, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import { Api, login } from './api';
import { AcceptInvitation } from './components/AcceptInvitation';
import type { User } from './types';
import { type Context, errorText } from './ui';
import { Brand, WorkspaceLayout, allowedPage } from './layouts/WorkspaceLayout';
import { Dashboard } from './pages/Dashboard';
import { Documents } from './workspaces/Documents';
import { SchoolDetails } from './workspaces/SchoolDetails';
import { Schools } from './pages/Schools';
import { Agreements } from './pages/Agreements';
import { Compliance } from './pages/Compliance';
import { ParentCases, PTA } from './pages/Engagement';
import { Catalog } from './pages/Catalog';
import { ServiceRequests } from './pages/ServiceRequests';
import './styles.css';

function Login({ onLogin, sessionMessage }: {
    onLogin: (token: string, user: User) => void;
    sessionMessage: string;
}) {
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const pending = useRef(false);

    async function submit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (pending.current) return;
        pending.current = true;
        setBusy(true);
        setError('');
        const form = new FormData(event.currentTarget);
        try {
            const result = await login(String(form.get('email')).trim(), String(form.get('password')));
            onLogin(result.token, result.user);
        } catch (error) {
            setError(errorText(error));
        } finally {
            pending.current = false;
            setBusy(false);
        }
    }

    return (
        <main className="signin-page">
            <div className="signin-content">
                <Brand subtitle="School partnership management" />
                <div className="signin-form">
                    <h1>Sign in</h1>
                    <p className="muted">Use your assigned Meridian account.</p>
                    {(error || sessionMessage) && <div className="notice error" role="alert">{error || sessionMessage}</div>}
                    <form onSubmit={submit}>
                        <fieldset disabled={busy}>
                            <label className="field">
                                <span>Email address</span>
                                <input name="email" type="email" autoComplete="username" required />
                            </label>
                            <label className="field">
                                <span>Password</span>
                                <input name="password" type="password" autoComplete="current-password" required />
                            </label>
                            <button className="wide">{busy ? 'Signing in…' : 'Sign in'}</button>
                        </fieldset>
                    </form>
                    <small>Access is managed by your organization’s administrator.</small>
                </div>
            </div>
        </main>
    );
}

function readRoute() {
    return location.hash.slice(1) || 'dashboard';
}

function App() {
    const [token, setToken] = useState(() => sessionStorage.getItem('meridian_token') || '');
    const [user, setUser] = useState<User | null>(null);
    const [checking, setChecking] = useState(!!token);
    const [sessionMessage, setSessionMessage] = useState('');
    const [route, setRoute] = useState(readRoute);
    const [revision, setRevision] = useState(0);
    const [notice, setNotice] = useState('');
    const live = useRef(token);
    live.current = token;

    function go(path: string) {
        location.hash = path;
        setRoute(path);
        window.scrollTo(0, 0);
    }

    function logout(message = '') {
        sessionStorage.removeItem('meridian_token');
        live.current = '';
        setToken('');
        setUser(null);
        setChecking(false);
        setNotice('');
        setSessionMessage(message);
        go('dashboard');
    }

    const api = useMemo(() => new Api(token, () => {
        if (live.current === token) logout('Your session is no longer valid. Please sign in again.');
    }), [token]);

    useEffect(() => {
        if (!token || user) return;
        const controller = new AbortController();
        setChecking(true);
        api.get<User>('/auth/me', controller.signal)
            .then(current => {
                if (!controller.signal.aborted) setUser(current);
            })
            .catch(error => {
                if (!controller.signal.aborted) logout(errorText(error));
            })
            .finally(() => {
                if (!controller.signal.aborted) setChecking(false);
            });
        return () => controller.abort();
    }, [token, api, user]);

    useEffect(() => {
        function changed() {
            setRoute(readRoute());
            window.scrollTo(0, 0);
        }
        window.addEventListener('hashchange', changed);
        return () => window.removeEventListener('hashchange', changed);
    }, []);

    useEffect(() => {
        if (!notice) return;
        const timer = setTimeout(() => setNotice(''), 7000);
        return () => clearTimeout(timer);
    }, [notice]);

    function signedIn(nextToken: string, nextUser: User) {
        sessionStorage.setItem('meridian_token', nextToken);
        setToken(nextToken);
        setUser(nextUser);
        setChecking(false);
        setSessionMessage('');
        setRevision(0);
        go('dashboard');
    }

    if (checking) return <main className="session-loading">Checking session…</main>;
    if (!user) return <Login onLogin={signedIn} sessionMessage={sessionMessage} />;

    const ctx: Context = {
        api,
        user,
        revision,
        changed: () => setRevision(n => n + 1),
        notify: setNotice,
    };
    const page = allowedPage(user.role, route.split('?')[0]);
    const screens: Record<string, ReactNode> = {
        dashboard: <Dashboard ctx={ctx} go={go} />,
        schools: user.role === 'SCHOOL_ADMIN' ? <SchoolDetails ctx={ctx} go={go} /> : <Schools ctx={ctx} go={go} />,
        catalog: <Catalog ctx={ctx} />,
        agreements: <Agreements ctx={ctx} />,
        compliance: <Compliance ctx={ctx} />,
        documents: user.role === 'SCHOOL_ADMIN' ? <Documents ctx={ctx} /> : null,
        'parent-cases': <ParentCases ctx={ctx} />,
        pta: <PTA ctx={ctx} />,
        'service-requests': <ServiceRequests ctx={ctx} />,
    };

    return (
        <>
            <WorkspaceLayout user={user} page={page} logout={() => logout()}>
                <div className="page-content" key={`${user.id}:${route}`}>
                    {screens[page]}
                </div>
            </WorkspaceLayout>
            {notice && (
                <div className="toast" role="status">
                    {notice}
                    <button aria-label="Dismiss message" onClick={() => setNotice('')}>×</button>
                </div>
            )}
        </>
    );
}

createRoot(document.getElementById('root')!).render(location.hash.startsWith('#accept-invitation') ? <AcceptInvitation /> : <App />);
