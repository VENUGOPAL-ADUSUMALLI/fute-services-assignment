import { useState } from "react";
import { Bell, BellOff, Rss } from "lucide-react";
import Header from "../components/Header.jsx";
import LoadingIndicator from "../components/LoadingIndicator.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ChangeDetails from "../components/ChangeDetails.jsx";
import useApi from "../hooks/useApi.js";
import useAuth from "../hooks/useAuth.js";
import { alertsApi, changesApi, projectsApi } from "../api/endpoints.js";

export default function DepartmentDashboard() {
  const { user } = useAuth();
  const [project, setProject] = useState("");
  const projects = useApi(() => projectsApi.list(), []);
  const feed = useApi(() => changesApi.approved({ project: project || undefined }), [project]);
  const alerts = useApi(() => alertsApi.list(), []);

  const markRead = async (alert) => {
    if (alert.is_read) return;
    try {
      const updated = await alertsApi.markRead(alert.id);
      alerts.setData((prev) => ({ unread_count: Math.max(0, prev.unread_count - 1), results: prev.results.map((a) => (a.id === updated.id ? updated : a)) }));
    } catch { /* keep UI state; the next reload will show the truth */ }
  };

  const department = user.role; // MARKETING or SALES
  return (
    <>
      <Header title={`${department.charAt(0)}${department.slice(1).toLowerCase()} desk`} subtitle="Approved project changes and the alerts relevant to your department. Read-only." badgeCount={alerts.data?.unread_count || 0} />
      <div className="grid gap-6 lg:grid-cols-3">
        <section className="lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800"><Rss className="h-4 w-4" /> Approved-change feed</h2>
            <select className="input w-56" value={project} onChange={(e) => setProject(e.target.value)}>
              <option value="">All projects</option>
              {(projects.data || []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </div>
          {feed.loading && <LoadingIndicator />}
          {feed.error && <ErrorMessage message={feed.error} onRetry={feed.reload} />}
          {feed.data && feed.data.length === 0 && <div className="card"><EmptyState title="No approved changes yet" description="Changes appear here once a reviewer approves them." /></div>}
          <div className="space-y-4">
            {(feed.data || []).map((change) => <div key={change.id} className="card p-5"><ChangeDetails change={change} /></div>)}
          </div>
        </section>

        <aside>
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-800"><Bell className="h-4 w-4" /> {department} alerts
            {alerts.data?.unread_count > 0 && <span className="rounded-full bg-red-500 px-2 text-[11px] font-semibold text-white">{alerts.data.unread_count} unread</span>}
          </h2>
          <div className="card divide-y divide-slate-100">
            {alerts.loading && <LoadingIndicator />}
            {alerts.error && <div className="p-4"><ErrorMessage message={alerts.error} onRetry={alerts.reload} /></div>}
            {alerts.data && alerts.data.results.length === 0 && <EmptyState icon={BellOff} title="No alerts" description="You will be alerted when an approved change affects your department." />}
            {(alerts.data?.results || []).map((alert) => (
              <button key={alert.id} onClick={() => markRead(alert)} className={`block w-full px-4 py-3 text-left hover:bg-slate-50 ${alert.is_read ? "" : "bg-blue-50/50"}`}>
                <div className="flex items-start gap-2">
                  <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${alert.is_read ? "bg-slate-300" : "bg-blue-600"}`} />
                  <div>
                    <div className="text-xs font-medium text-slate-500">{alert.project_name} · {alert.field_name}</div>
                    <p className="text-sm text-slate-700">{alert.message}</p>
                    <div className="mt-1 text-[11px] text-slate-400">{new Date(alert.created_at).toLocaleString()} · {alert.is_read ? "read" : "unread – click to mark read"}</div>
                  </div>
                </div>
              </button>
            ))}
          </div>
        </aside>
      </div>
    </>
  );
}
