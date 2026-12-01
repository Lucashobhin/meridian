import type { Context } from '../ui';
import type { Navigate } from '../workspaces/shared';
import { AdminDashboard } from '../workspaces/AdminDashboard';
import { ManagerDashboard } from '../workspaces/ManagerDashboard';
import { SchoolDashboard } from '../workspaces/SchoolDashboard';

export function Dashboard({ ctx, go }: { ctx: Context; go: Navigate }) {
    switch (ctx.user.role) {
        case 'ADMIN': return <AdminDashboard ctx={ctx} go={go} />;
        case 'MANAGER': return <ManagerDashboard ctx={ctx} go={go} />;
        case 'SCHOOL_ADMIN': return <SchoolDashboard ctx={ctx} go={go} />;
    }
}
