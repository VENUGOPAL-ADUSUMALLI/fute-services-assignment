import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, GitCompareArrows, Loader2 } from "lucide-react";
import Header from "../components/Header.jsx";
import DataTable from "../components/DataTable.jsx";
import LoadingIndicator from "../components/LoadingIndicator.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import DocumentUpload from "../components/DocumentUpload.jsx";
import StatusBadge, { Tag } from "../components/StatusBadge.jsx";
import Modal from "../components/Modal.jsx";
import useApi from "../hooks/useApi.js";
import useAuth from "../hooks/useAuth.js";
import { projectsApi } from "../api/endpoints.js";
import { errorMessage } from "../api/client.js";

const fmt = (iso) => new Date(iso).toLocaleString();

export default function ProjectDetailPage() {
  const { projectId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const isDesigner = user.role === "DESIGNER";

  const project = useApi(() => projectsApi.get(projectId), [projectId]);
  const docs = useApi(() => projectsApi.documents(projectId), [projectId]);
  const comparisons = useApi(() => projectsApi.comparisons(projectId), [projectId]);

  const [oldDoc, setOldDoc] = useState("");
  const [newDoc, setNewDoc] = useState("");
  const [running, setRunning] = useState(false);
  const [compareError, setCompareError] = useState("");
  const [preview, setPreview] = useState(null);

  if (project.loading) return <LoadingIndicator />;
  if (project.error) return <ErrorMessage message={project.error} onRetry={project.reload} />;

  const runComparison = async (e) => {
    e.preventDefault();
    setRunning(true); setCompareError("");
    try {
      const result = await projectsApi.compare(projectId, Number(oldDoc), Number(newDoc));
      comparisons.reload();
      navigate(`/comparisons/${result.id}`);
    } catch (err) { setCompareError(errorMessage(err)); }
    finally { setRunning(false); }
  };

  const docColumns = [
    { key: "version_number", header: "Version", render: (d) => <span className="font-semibold">v{d.version_number}</span> },
    { key: "original_filename", header: "File", render: (d) => <button className="text-blue-700 hover:underline" onClick={() => setPreview(d)}>{d.original_filename}</button> },
    { key: "uploaded_by_name", header: "Uploaded by" },
    { key: "created_at", header: "Uploaded at", render: (d) => fmt(d.created_at) },
    { key: "size_bytes", header: "Size", render: (d) => `${(d.size_bytes / 1024).toFixed(1)} KB` },
  ];
  const cmpColumns = [
    { key: "id", header: "#", render: (c) => <Link className="text-blue-700 hover:underline" to={`/comparisons/${c.id}`}>#{c.id}</Link> },
    { key: "versions", header: "Versions", render: (c) => `v${c.old_version} → v${c.new_version}` },
    { key: "status", header: "Status", render: (c) => <span className="flex items-center gap-2"><StatusBadge status={c.status} />{c.is_mock && <Tag tone="amber">MOCK MODE</Tag>}</span> },
    { key: "changes", header: "Changes", render: (c) => c.changes.length },
    { key: "model_name", header: "Model", className: "text-slate-500" },
    { key: "created_at", header: "Run at", render: (c) => fmt(c.created_at) },
  ];
  const sortedDocs = docs.data ? [...docs.data].sort((a, b) => a.version_number - b.version_number) : [];

  return (
    <>
      <Header title={project.data.name} subtitle={project.data.description}
              actions={<Link to={isDesigner ? "/designer" : "/review"} className="btn-secondary"><ArrowLeft className="h-4 w-4" /> Back</Link>} />

      <div className="grid gap-6 lg:grid-cols-2">
        {isDesigner && (
          <section className="card p-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-800">Upload a new version</h2>
            <DocumentUpload projectId={projectId} onUploaded={() => { docs.reload(); project.reload(); }} />
          </section>
        )}

        {isDesigner && (
          <section className="card p-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-800">Run AI comparison</h2>
            {sortedDocs.length < 2 ? (
              <p className="text-sm text-slate-500">Upload at least two versions to compare.</p>
            ) : (
              <form onSubmit={runComparison} className="space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="label">Old version</label>
                    <select className="input" value={oldDoc} onChange={(e) => setOldDoc(e.target.value)} required>
                      <option value="">Select…</option>
                      {sortedDocs.map((d) => <option key={d.id} value={d.id}>v{d.version_number} · {d.original_filename}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="label">New version</label>
                    <select className="input" value={newDoc} onChange={(e) => setNewDoc(e.target.value)} required>
                      <option value="">Select…</option>
                      {sortedDocs.map((d) => <option key={d.id} value={d.id}>v{d.version_number} · {d.original_filename}</option>)}
                    </select>
                  </div>
                </div>
                <button className="btn-primary" disabled={running || !oldDoc || !newDoc}>
                  {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitCompareArrows className="h-4 w-4" />}
                  {running ? "Comparing with OpenAI…" : "Compare versions"}
                </button>
                {running && <p className="text-xs text-slate-500">This usually takes a few seconds. The request is bounded by the server timeout.</p>}
                <ErrorMessage message={compareError} />
              </form>
            )}
          </section>
        )}
      </div>

      <section className="card mt-6">
        <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-800">Version history</div>
        {docs.loading && <LoadingIndicator />}
        {docs.error && <div className="p-4"><ErrorMessage message={docs.error} onRetry={docs.reload} /></div>}
        {docs.data && <DataTable columns={docColumns} rows={docs.data} emptyTitle="No versions uploaded" emptyDescription="Upload the original brief as version 1." />}
      </section>

      <section className="card mt-6">
        <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-800">Comparison history</div>
        {comparisons.loading && <LoadingIndicator />}
        {comparisons.error && <div className="p-4"><ErrorMessage message={comparisons.error} onRetry={comparisons.reload} /></div>}
        {comparisons.data && <DataTable columns={cmpColumns} rows={comparisons.data} emptyTitle="No comparisons yet" />}
      </section>

      <Modal open={!!preview} title={preview ? `v${preview.version_number} · ${preview.original_filename}` : ""} onClose={() => setPreview(null)} wide>
        {preview && <pre className="whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm text-slate-700">{preview.extracted_content}</pre>}
      </Modal>
    </>
  );
}
