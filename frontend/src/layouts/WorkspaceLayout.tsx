import { useState, type ReactNode } from 'react';
import type { Role, User } from '../types';
import { roleName } from '../ui';

export type NavigationItem = {
    id: string;
    name: string;
};

type NavigationGroup = {
    title: string;
    items: NavigationItem[];
};

const navigation: Record<Role, NavigationGroup[]> = {
    ADMIN: [
        { title: 'Operations', items: [
            { id: 'dashboard', name: 'Business overview' },
            { id: 'schools', name: 'School portfolio' },
        ] },
        { title: 'Commercial', items: [
            { id: 'agreements', name: 'Agreements' },
            { id: 'catalog', name: 'Services & packages' },
        ] },
        { title: 'Service delivery', items: [
            { id: 'compliance', name: 'Compliance & evidence' },
            { id: 'parent-cases', name: 'Parent intervention' },
            { id: 'pta', name: 'PTA tracker' },
            { id: 'service-requests', name: 'Service requests' },
        ] },
    ],
    MANAGER: [
        { title: 'My work', items: [
            { id: 'dashboard', name: 'Work queue' },
            { id: 'schools', name: 'My schools & onboarding' },
            { id: 'compliance', name: 'Compliance & evidence' },
            { id: 'parent-cases', name: 'Parent cases' },
            { id: 'pta', name: 'PTA follow-ups' },
            { id: 'service-requests', name: 'Service requests' },
        ] },
        { title: 'Reference & planning', items: [
            { id: 'agreements', name: 'Agreements' },
            { id: 'catalog', name: 'Service catalog' },
        ] },
    ],
    SCHOOL_ADMIN: [
        { title: 'My school', items: [
            { id: 'dashboard', name: 'Home' },
            { id: 'compliance', name: 'Obligations' },
            { id: 'documents', name: 'Documents' },
            { id: 'schools', name: 'School details' },
            { id: 'agreements', name: 'My agreement' },
            { id: 'parent-cases', name: 'Parent support' },
            { id: 'pta', name: 'PTA' },
            { id: 'service-requests', name: 'Service requests' },
        ] },
    ],
};

export function allowedPage(role: Role, page: string): string {
    return navigation[role].some(group => group.items.some(item => item.id === page))
        ? page
        : 'dashboard';
}

export function Brand({ subtitle }: { subtitle?: string }) {
    return (
        <div className="wordmark">
            <span className="wordmark-symbol" aria-hidden="true">M</span>
            <div>
                <strong>Meridian</strong>
                {subtitle && <small>{subtitle}</small>}
            </div>
        </div>
    );
}

function NavLinks({ items, page, close }: {
    items: NavigationItem[];
    page: string;
    close?: () => void;
}) {
    return (
        <>
            {items.map(item => (
                <a
                    key={item.id}
                    href={`#${item.id}`}
                    className={page === item.id ? 'active' : ''}
                    aria-current={page === item.id ? 'page' : undefined}
                    onClick={close}
                >
                    {item.name}
                </a>
            ))}
        </>
    );
}

type LayoutProps = {
    user: User;
    page: string;
    logout: () => void;
    children: ReactNode;
};

function StaffLayout({ user, page, logout, children }: LayoutProps) {
    const [mobile, setMobile] = useState(false);
    const isAdmin = user.role === 'ADMIN';
    const groups = navigation[user.role];
    const title = isAdmin ? 'Operations console' : 'Partnership workbench';
    const pageName = groups.flatMap(group => group.items).find(item => item.id === page)?.name;

    return (
        <div className={`app-shell ${isAdmin ? 'admin-shell' : 'manager-shell'}`}>
            <aside className={`sidebar ${mobile ? 'open' : ''}`}>
                <Brand subtitle={title} />
                <nav aria-label="Main navigation" className="staff-nav">
                    {groups.map(group => (
                        <div className="nav-group" key={group.title}>
                            <div className="nav-label">{group.title}</div>
                            <NavLinks items={group.items} page={page} close={() => setMobile(false)} />
                        </div>
                    ))}
                </nav>
                <div className="sidebar-bottom">
                    <div className="profile">
                        <div>
                            <b>{user.full_name}</b>
                            <small>{roleName(user.role)}</small>
                        </div>
                    </div>
                    <button className="signout" onClick={logout}>Sign out</button>
                </div>
            </aside>
            {mobile && <button className="scrim" aria-label="Close navigation" onClick={() => setMobile(false)} />}
            <div className="workspace">
                <header className="topbar">
                    <button className="menu-btn secondary" aria-label="Toggle navigation" aria-expanded={mobile} onClick={() => setMobile(v => !v)}>Menu</button>
                    <div className="breadcrumb">{title} <span>/</span> {pageName}</div>
                    <span className="top-role">{roleName(user.role)}</span>
                </header>
                <main className="main-content" key={page}>{children}</main>
            </div>
        </div>
    );
}

function SchoolLayout({ user, page, logout, children }: LayoutProps) {
    return (
        <div className="school-shell">
            <header className="portal-header">
                <div className="portal-top">
                    <Brand subtitle="School partner portal" />
                    <div className="portal-account">
                        <span>{user.full_name} · ID {user.id}</span>
                        <button className="secondary" onClick={logout}>Sign out</button>
                    </div>
                </div>
                <nav className="portal-nav" aria-label="School navigation">
                    <NavLinks items={navigation.SCHOOL_ADMIN[0].items} page={page} />
                </nav>
            </header>
            <main className="portal-content main-content" key={page}>{children}</main>
        </div>
    );
}

export function WorkspaceLayout(props: LayoutProps) {
    return props.user.role === 'SCHOOL_ADMIN'
        ? <SchoolLayout {...props} />
        : <StaffLayout {...props} />;
}
