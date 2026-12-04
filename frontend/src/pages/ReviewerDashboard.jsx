import { useState } from "react";
import { CheckCircle2, Clock, XCircle } from "lucide-react";
import Header from "../components/Header.jsx";
import DataTable from "../components/DataTable.jsx";
import LoadingIndicator from "../components/LoadingIndicator.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import StatusBadge, { Tag } from "../components/StatusBadge.jsx";
import Modal from "../components/Modal.jsx";
import ChangeDetails from "../components/ChangeDetails.jsx";
import useApi from "../hooks/useApi.js";
import { changesApi, projectsApi } from "../api/endpoints.js";
import { errorMessage } from "../api/client.js";

function StatCard({ icon: Icon, label, value, tone }) {
  return (
    <div className="card flex items-center gap-3 p-4">
      <div className={`rounded-md p-2 ${tone}`}><Icon className="h-5 w-5" /></div>
      <div><div className="text-2xl font-semibold text-slate-900">{value}</div><div className="text-xs text-slate-500">{label}</div></div>
    </div>
  );
}

export default function ReviewerDashboard() {
  const [status, setStatus] = useState("PENDING");
  const [project, setProject] = useState("");
  const [selected, setSelected] = useState(null);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState("");
  const [actionError, setActionError] = useState("");

  const projects = useApi(() => projectsApi.list(), []);
  const changes = useApi(() => changesApi.list({ status: status || undefined, project: project || undefined }), [status, project]);

  const decide = async (action) => {
    if (!comment.trim()) { setActionError("A review comment is required."); return; }
    setBusy(action); setActionError("");
    try {
      await (action === "approve" ? changesApi.approve(selected.id, comment.trim()) : changesApi.reject(selected.id, comment.trim()));
      setSelected(null); setComment("");
      changes.reload();
    } catch (err) { setActionError(errorMessage(err)); }
    finally { setBusy(""); }
  };

  const columns = [
    { key: "id", header: "#", className: "text-slate-400" },
    { key: "project_name", header: "Project" },
    { key: "field_name", header: "Field", render: (c) => <span className="font-medium text-slate-800">{c.field_name}</span> },
    { key: "old_value", header: "Old", render: (c) => c.old_value || <span className="italic text-slate-400">—</span> },
    { key: "new_value", header: "New", render: (c) => c.new_value || <span className="italic text-slate-400">—</span> },
    { key: "impacts", header: "Departments", render: (c) => c.impacts.map((i) => <Tag key={i.id}>{i.department}</Tag>) },
    { key: "status", header: "Status", render: (c) => <span className="flex gap-1"><StatusBadge status={c.status} />{!c.evidence_verified && <Tag tone="red">unverified</Tag>}</span> },
  ];
  const counts = changes.data?.counts || { pending: "–", approved: "–", rejected: "–" };

  return (
    <>
      <Header title="Review queue" subtitle="Approve or reject AI-detected changes. Every decision requires a comment and is recorded permanently." badgeCount={counts.pending === "–" ? 0 : counts.pending} badgeLabel="pending changes" />
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <StatCard icon={Clock} label="Pending" value={counts.pending} tone="bg-amber-50 text-amber-600" />
        <StatCard icon={CheckCircle2} label="Approved" value={counts.approved} tone="bg-green-50 text-green-600" />
        <StatCard icon={XCircle} label="Rejected" value={counts.rejected} tone="bg-red-50 text-red-600" />
      </div>

      <div className="card">
        <div className="flex flex-wrap items-end gap-3 border-b border-slate-200 px-5 py-3">
          <div>
            <label className="label">Status</label>
            <select className="input" value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">All</option><option value="PENDING">Pending</option><option value="APPROVED">Approved</option><option value="REJECTED">Rejected</option>
            </select>
          </div>
          <div>
            <label className="label">Project</label>
            <select className="input" value={project} onChange={(e) => setProject(e.target.value)}>
              <option value="">All projects</option>
              {(projects.data || []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </div>
        </div>
        {changes.loading && <LoadingIndicator />}
        {changes.error && <div className="p-4"><ErrorMessage message={changes.error} onRetry={changes.reload} /></div>}
        {changes.data && <DataTable columns={columns} rows={changes.data.results} onRowClick={(c) => { setSelected(c); setComment(""); setActionError(""); }}
                                    emptyTitle="No changes match these filters" emptyDescription="Designers create changes by running an AI comparison." />}
      </div>

      <Modal open={!!selected} title="Change details" onClose={() => setSelected(null)} wide>
        {selected && (
          <div className="space-y-4">
            <ChangeDetails change={selected} />
            {selected.status === "PENDING" && (
              <div className="rounded-md border border-slate-200 p-4">
                <label className="label" htmlFor="comment">Review comment (required)</label>
                <textarea id="comment" rows={3} className="input" value={comment} onChange={(e) => setComment(e.target.value)} placeholder="Why are you approving or rejecting this change?" />
                <ErrorMessage message={actionError} />
                <div className="mt-3 flex gap-2">
                  <button className="btn-success" disabled={!!busy || !selected.evidence_verified} onClick={() => decide("approve")}
                          title={selected.evidence_verified ? "" : "Unverified evidence cannot be approved"}>
                    <CheckCircle2 className="h-4 w-4" /> {busy === "approve" ? "Approving…" : "Approve"}
                  </button>
                  <button className="btn-danger" disabled={!!busy} onClick={() => decide("reject")}><XCircle className="h-4 w-4" /> {busy === "reject" ? "Rejecting…" : "Reject"}</button>
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </>
  );
}
