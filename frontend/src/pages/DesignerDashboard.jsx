import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FolderKanban, Loader2, Plus } from "lucide-react";
import Header from "../components/Header.jsx";
import DataTable from "../components/DataTable.jsx";
import LoadingIndicator from "../components/LoadingIndicator.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Modal from "../components/Modal.jsx";
import useApi from "../hooks/useApi.js";
import useAuth from "../hooks/useAuth.js";
import { projectsApi } from "../api/endpoints.js";
import { errorMessage } from "../api/client.js";

export default function DesignerDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { data: projects, loading, error, reload } = useApi(() => projectsApi.list(), []);

  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [createError, setCreateError] = useState("");

  const closeCreate = () => { setCreating(false); setName(""); setDescription(""); setCreateError(""); };

  const createProject = async (e) => {
    e.preventDefault();
    setSaving(true); setCreateError("");
    try {
      const project = await projectsApi.create(name.trim(), description.trim());
      closeCreate();
      navigate(`/projects/${project.id}`);
    } catch (err) {
      setCreateError(errorMessage(err));
    } finally { setSaving(false); }
  };

  const columns = [
    { key: "name", header: "Project", render: (p) => <span className="font-medium text-slate-800">{p.name}</span> },
    { key: "description", header: "Description", className: "text-slate-500" },
    { key: "document_count", header: "Versions", className: "text-center" },
    { key: "pending_change_count", header: "Pending changes", className: "text-center" },
  ];

  return (
    <>
      <Header title="Projects" subtitle={`Projects belonging to ${user.organisation.name}. Select one to upload briefs and run AI comparisons.`}
              actions={<button onClick={() => setCreating(true)} className="btn-primary"><Plus className="h-4 w-4" /> New project</button>} />
      <div className="card">
        {loading && <LoadingIndicator />}
        {error && <div className="p-4"><ErrorMessage message={error} onRetry={reload} /></div>}
        {projects && <DataTable columns={columns} rows={projects} onRowClick={(p) => navigate(`/projects/${p.id}`)}
                                emptyTitle="No projects yet" emptyDescription="Create one with the New project button." />}
      </div>
      <p className="mt-3 flex items-center gap-1 text-xs text-slate-400"><FolderKanban className="h-3 w-3" /> Only your organisation's projects are listed; the server enforces this on every request.</p>

      <Modal open={creating} title="New project" onClose={closeCreate}>
        <form onSubmit={createProject} className="space-y-4">
          <div>
            <label className="label" htmlFor="project-name">Name</label>
            <input id="project-name" autoFocus required maxLength={150} value={name} onChange={(e) => setName(e.target.value)} className="input" placeholder="Project C: Oak Lane" />
          </div>
          <div>
            <label className="label" htmlFor="project-description">Description (optional)</label>
            <textarea id="project-description" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} className="input" placeholder="What is being built and where." />
          </div>
          <ErrorMessage message={createError} />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={closeCreate} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving || !name.trim()} className="btn-primary">
              {saving && <Loader2 className="h-4 w-4 animate-spin" />} {saving ? "Creating…" : "Create project"}
            </button>
          </div>
        </form>
      </Modal>
    </>
  );
}
