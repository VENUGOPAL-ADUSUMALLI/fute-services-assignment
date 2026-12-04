import { useNavigate } from "react-router-dom";
import { FolderKanban } from "lucide-react";
import Header from "../components/Header.jsx";
import DataTable from "../components/DataTable.jsx";
import LoadingIndicator from "../components/LoadingIndicator.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import useApi from "../hooks/useApi.js";
import useAuth from "../hooks/useAuth.js";
import { projectsApi } from "../api/endpoints.js";

export default function DesignerDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { data: projects, loading, error, reload } = useApi(() => projectsApi.list(), []);

  const columns = [
    { key: "name", header: "Project", render: (p) => <span className="font-medium text-slate-800">{p.name}</span> },
    { key: "description", header: "Description", className: "text-slate-500" },
    { key: "document_count", header: "Versions", className: "text-center" },
    { key: "pending_change_count", header: "Pending changes", className: "text-center" },
  ];

  return (
    <>
      <Header title="Projects" subtitle={`Projects belonging to ${user.organisation.name}. Select one to upload briefs and run AI comparisons.`} />
      <div className="card">
        {loading && <LoadingIndicator />}
        {error && <div className="p-4"><ErrorMessage message={error} onRetry={reload} /></div>}
        {projects && <DataTable columns={columns} rows={projects} onRowClick={(p) => navigate(`/projects/${p.id}`)}
                                emptyTitle="No projects yet" emptyDescription="Projects are created by an administrator." />}
      </div>
      <p className="mt-3 flex items-center gap-1 text-xs text-slate-400"><FolderKanban className="h-3 w-3" /> Only your organisation's projects are listed; the server enforces this on every request.</p>
    </>
  );
}
